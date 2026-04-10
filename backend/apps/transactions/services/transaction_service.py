from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from apps.wallets.models import Wallet
from apps.fraud.models import FraudLog, FraudReason
from apps.users.models import Device
from ml.rule_engine import RuleEngine
from ..repositories.transaction_repository import TransactionRepository

class TransactionService:
    def __init__(self):
        self.repo = TransactionRepository()
        self.engine = RuleEngine()

    def process_transfer(self, sender_user, receiver_account, amount_str, device_fp, ip_address, description):
        """
        Xử lý logic chuyển tiền từ A sang B bao gồm kiểm tra gian lận và quản lý số dư.
        """
        try:
            amount = Decimal(str(amount_str))
        except (ValueError, TypeError):
            raise Exception("Số tiền không hợp lệ.")

        # Sử dụng transaction.atomic để đảm bảo tính nhất quán
        with transaction.atomic():
            # 1. Kiểm tra sự tồn tại và Khóa hàng để tránh Race Condition
            try:
                sender_wallet = Wallet.objects.select_for_update().get(user=sender_user)
                receiver_wallet = Wallet.objects.select_for_update().get(account_number=receiver_account)
            except Wallet.DoesNotExist:
                raise Exception("Tài khoản thụ hưởng không tồn tại trên hệ thống.")

            # 2. Kiểm tra các điều kiện nghiệp vụ cơ bản
            if sender_wallet.account_number == receiver_account:
                raise Exception("Bạn không thể tự chuyển tiền cho chính mình.")
            
            if sender_wallet.balance < amount:
                raise Exception(f"Số dư không đủ. Hiện có: {sender_wallet.balance:,.0f} VND")

            # 3. CHẠY HỆ THỐNG PHÁT HIỆN GIAN LẬN (RULE ENGINE)
            fraud_context = {
                'user_id': sender_user.id,
                'sender_wallet_id': sender_wallet.id,
                'receiver_wallet_id': receiver_wallet.id,
                'amount': amount,
                'device_fingerprint': device_fp or 'unknown',
                'ip_address': ip_address
            }
            
            rule_score, reasons = self.engine.run_all_rules(fraud_context)
            
            # Logic tính Final Score (Hiện tại 100% dựa vào Rule, Stage 3 sẽ cộng thêm AI)
            final_score = rule_score 
            is_fraud = final_score >= 0.75 # Ngưỡng chặn giao dịch

            # 4. KHỞI TẠO BẢN GHI GIAO DỊCH
            # Trạng thái sẽ là 'blocked' nếu điểm rủi ro quá cao
            status_tx = 'blocked' if is_fraud else 'success'
            new_tx = self.repo.create_transaction(
                sender_wallet=sender_wallet,
                receiver_wallet=receiver_wallet,
                amount=amount,
                description=description,
                status=status_tx,
                fraud_label='fraud' if is_fraud else 'normal',
                risk_level='high' if final_score > 0.5 else 'low',
                ip_address=ip_address
            )

            # 5. LƯU LOG GIAN LẬN CHI TIẾT (Để Admin xem và Model AI học sau này)
            fraud_log = FraudLog.objects.create(
                transaction=new_tx,
                ml_score=0, # Sẽ cập nhật ở Stage 3
                rule_score=rule_score,
                final_score=final_score,
                fraud_label=new_tx.fraud_label
            )
            
            # Lưu từng lý do vi phạm cụ thể
            for r in reasons:
                FraudReason.objects.create(
                    fraud_log=fraud_log,
                    reason_code=r['code'],
                    reason_text=r['text'],
                    weight=r['weight']
                )

            # 6. XỬ LÝ KẾT QUẢ SAU KHI CHECK GIAN LẬN
            if is_fraud:
                # Nếu bị chặn, dừng tại đây và trả về False (Transaction vẫn được lưu trong DB nhưng trạng thái là blocked)
                return False, new_tx

            # 7. CẬP NHẬT SỐ DƯ (Nếu giao dịch an toàn)
            sender_wallet.balance -= amount
            receiver_wallet.balance += amount
            sender_wallet.save()
            receiver_wallet.save()

            # 8. CẬP NHẬT THIẾT BỊ TIN CẬY (Để Rule 5 nhận diện cho lần sau)
            if device_fp and device_fp != 'unknown':
                Device.objects.update_or_create(
                    user=sender_user,
                    device_fingerprint=device_fp,
                    defaults={
                        'ip_address': ip_address,
                        'last_used_at': timezone.now(),
                        'is_trusted': True 
                    }
                )

            return True, new_tx