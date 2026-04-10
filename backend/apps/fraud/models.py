from django.db import models
import uuid

class FraudLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Một giao dịch chỉ có 1 bản log phân tích (OneToOne)
    transaction = models.OneToOneField('transactions.Transaction', on_delete=models.CASCADE,related_name='fraud_log')
    
    # Các loại điểm số (0.0000 đến 1.0000)
    ml_score = models.DecimalField(max_digits=5, decimal_places=4)
    rule_score = models.DecimalField(max_digits=5, decimal_places=4)
    final_score = models.DecimalField(max_digits=5, decimal_places=4)
    
    fraud_label = models.CharField(max_length=20, choices=[('normal', 'Normal'), ('fraud', 'Fraud')])
    
    reason_summary = models.TextField(null=True, blank=True)
    model_version = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class FraudReason(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fraud_log = models.ForeignKey(FraudLog, on_delete=models.CASCADE, related_name='reasons')
    # Mã lỗi (VD: HIGH_AMOUNT, NEW_DEVICE)
    reason_code = models.CharField(max_length=50)
    reason_text = models.CharField(max_length=255)
    weight = models.DecimalField(max_digits=5, decimal_places=4, default=0.0000)
    created_at = models.DateTimeField(auto_now_add=True)

class SystemSetting(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    setting_key = models.CharField(max_length=100, unique=True)
    setting_value = models.TextField()
    description = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.setting_key}: {self.setting_value}"