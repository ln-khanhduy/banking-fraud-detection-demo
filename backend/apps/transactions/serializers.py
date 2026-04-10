from rest_framework import serializers
from .models import Transaction

class TransactionSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender_wallet.user.full_name', read_only=True)
    receiver_name = serializers.CharField(source='receiver_wallet.user.full_name', read_only=True)
    type = serializers.SerializerMethodField()
    display_status = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Transaction
        fields = [
            'id', 'sender_name', 'receiver_name', 
            'sender_wallet', 'receiver_wallet',
            'amount', 'description', 'status', 'display_status',
            'fraud_label', 'risk_level', 'type', 'created_at'
        ]

    def get_type(self, obj):
        current_wallet = self.context.get('current_wallet')
        if current_wallet and obj.sender_wallet_id == current_wallet.id:
            return "OUT" # Tiền ra
        return "IN" # Tiền vào