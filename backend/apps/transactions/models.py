from django.db import models
import uuid

class Transaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sender_wallet = models.ForeignKey('wallets.Wallet', on_delete=models.RESTRICT, related_name='sent_transactions')
    receiver_wallet = models.ForeignKey('wallets.Wallet', on_delete=models.RESTRICT, related_name='received_transactions')
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    description = models.CharField(max_length=255, null=True, blank=True)
    
    # Phân loại giao dịch
    TYPE_CHOICES = [('transfer', 'Transfer'),('deposit', 'Deposit'),('withdraw', 'Withdraw'),]
    transaction_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='transfer')
    # Trạng thái xử lý
    STATUS_CHOICES = [('pending', 'Pending'),('success', 'Success'),('blocked', 'Blocked'),]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Kết quả từ Fraud Engine
    FRAUD_CHOICES = [('normal', 'Normal'),('fraud', 'Fraud'),]
    fraud_label = models.CharField(max_length=20, choices=FRAUD_CHOICES, default='normal')
    
    RISK_CHOICES = [('low', 'Low'),('medium', 'Medium'),('high', 'High'),]
    risk_level = models.CharField(max_length=20, choices=RISK_CHOICES, default='low')
    
    # Thông tin snapshot môi trường
    device = models.ForeignKey('users.Device', on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"TX {self.id}: {self.sender_wallet} -> {self.receiver_wallet} ({self.amount})"