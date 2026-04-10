from django.db.models import Q
from ..models import Transaction

class TransactionRepository:
    @staticmethod
    def create_transaction(sender_wallet, receiver_wallet, amount, description, status, fraud_label, risk_level, ip_address):
        return Transaction.objects.create(
            sender_wallet=sender_wallet,
            receiver_wallet=receiver_wallet,
            amount=amount,
            description=description,
            status=status,
            fraud_label=fraud_label,
            risk_level=risk_level,
            ip_address=ip_address
        )

    @staticmethod
    def get_history_by_wallet(wallet):
        return Transaction.objects.filter(
            Q(sender_wallet=wallet) | Q(receiver_wallet=wallet)
        ).order_by('-created_at')