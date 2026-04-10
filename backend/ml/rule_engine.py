from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from django.db.models import Avg

from apps.fraud.models import SystemSetting
from apps.transactions.models import Transaction
from apps.users.models import Device

class RuleEngine:
    def __init__(self):
        # Load cấu hình từ database 
        settings_objs = SystemSetting.objects.all()
        self.settings = {s.setting_key: s.setting_value for s in settings_objs}

    def get_setting(self, key, default):
        return self.settings.get(key, default)

    def run_all_rules(self, transaction_data):
        """
        transaction_data: dict chứa thông tin giao dịch hiện tại:
        {
            'sender_wallet_id': uuid,
            'receiver_wallet_id': uuid,
            'amount': Decimal,
            'device_fingerprint': str,
            'ip_address': str
        }
        """
        total_rule_score = Decimal('0.0')
        reasons = []

        # Danh sách các hàm kiểm tra tương ứng với 5 rule 
        rules_to_run = [
            (self.check_high_amount_spike, "HIGH_AMOUNT"),
            (self.check_late_night, "LATE_NIGHT"),
            (self.check_high_frequency, "HIGH_FREQUENCY"),
            (self.check_new_receiver, "NEW_RECEIVER"),
            (self.check_untrusted_device, "UNTRUSTED_DEVICE"),
        ]

        for rule_func, code in rules_to_run:
            if code == "HIGH_AMOUNT":
                score, reason = rule_func(transaction_data['sender_wallet_id'], transaction_data['amount'])
            elif code == "NEW_RECEIVER":
                score, reason = rule_func(transaction_data['sender_wallet_id'], transaction_data['receiver_wallet_id'])
            elif code == "HIGH_FREQUENCY":
                score, reason = rule_func(transaction_data['sender_wallet_id'])
            elif code == "UNTRUSTED_DEVICE":
                score, reason = rule_func(transaction_data['user_id'], transaction_data['device_fingerprint'])
            else:
                score, reason = rule_func()

            if score > 0:
                total_rule_score += Decimal(str(score))
                reasons.append({
                    'code': code, 
                    'text': reason,
                    'weight': score
                })

        # Final Rule Score không được vượt quá 1.0
        final_rule_score = min(total_rule_score, Decimal('1.0'))
        return float(final_rule_score), reasons

    # Rule 1: Dựa trên thói quen giao dịch: Số tiền giao dịch vượt xa thói quen trung bình của người dùng trong 30 ngày(lớn hơn 20tr)
    def check_high_amount_spike(self, sender_wallet_id, current_amount):
        thirty_days_ago = timezone.now() - timedelta(days=30)
        avg_data = Transaction.objects.filter(
            sender_wallet_id=sender_wallet_id,
            status='success',
            created_at__gte=thirty_days_ago
        ).aggregate(avg_amount=Avg('amount'))

        avg_amount = avg_data['avg_amount'] or Decimal('0.0')
        gap_limit = Decimal(self.get_setting('HIGH_AMOUNT_GAP', '20000000'))

        if current_amount > (avg_amount + gap_limit):
            return 0.3, f"Giao dịch đột biến: {current_amount:,.0f} VND (Trung bình trong 30 ngày: {avg_amount:,.0f} VND )"        
        return 0, None

    # Rule 2: Giao dịch trong khung giờ đêm (1h-4h sáng)
    def check_late_night(self):
        now_hour = timezone.localtime().hour
        start = int(self.get_setting('LATE_NIGHT_START', '1'))
        end = int(self.get_setting('LATE_NIGHT_END', '4'))
        if start <= now_hour <= end:
            return 0.2, f"Giao dịch trong khung giờ đêm ({start}h-{end}h)"
        return 0, None

    # Rule 3: Tần suất giao dịch cao trong 10 phút (vượt quá 7 giao dịch)
    def check_high_frequency(self, sender_wallet_id):
        ten_mins_ago = timezone.now() - timedelta(minutes=10)
        tx_count = Transaction.objects.filter(
            sender_wallet_id=sender_wallet_id,
            created_at__gte=ten_mins_ago
        ).count()
        
        limit = int(self.get_setting('MAX_TX_PER_10_MIN', '7'))
        if tx_count >= limit:
            return 0.4, f"Tần suất cao: {tx_count} giao dịch/10 phút (vượt ngưỡng {limit})"
        return 0, None

    # Rule 4: Giao dịch với người nhận mới (chưa từng giao dịch thành công trước đó)
    def check_new_receiver(self, sender_id, receiver_id):
        exists = Transaction.objects.filter(
            sender_wallet_id=sender_id,
            receiver_wallet_id=receiver_id,
            status='success'
        ).exists()
        
        if not exists:
            weight = float(self.get_setting('NEW_RECEIVER_RISK_WEIGHT', '0.15'))
            return weight, "Chuyển tiền cho tài khoản mới lần đầu"
        return 0, None

    # Rule 5: Giao dịch từ thiết bị hoặc trình duyệt lạ (dựa trên device fingerprint)
    def check_untrusted_device(self, user_id, device_fingerprint):
        # Kiểm tra thiết bị này đã được xác thực (trusted) bởi User này chưa
        is_known = Device.objects.filter(
            user_id=user_id,
            device_fingerprint=device_fingerprint,
            is_trusted=True
        ).exists()
        
        if not is_known:
            weight = float(self.get_setting('NEW_DEVICE_RISK_WEIGHT', '0.2'))
            return weight, "Thiết bị hoặc trình duyệt lạ chưa từng sử dụng"
        return 0, None