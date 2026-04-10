from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid

"""User model"""
class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True, max_length=150)
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    ROLE_CHOICES = [
        ('user', 'user'),
        ('admin', 'admin'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    is_verified = models.BooleanField(default=False)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'full_name']

    def __str__(self):
        return self.email

"""Device model"""
class Device(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'users.User', 
        on_delete=models.CASCADE, 
        related_name='devices'
    )
    device_name = models.CharField(max_length=100, null=True, blank=True)
    device_fingerprint = models.CharField(max_length=255, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    is_trusted = models.BooleanField(default=False)
    last_used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'device_fingerprint')

    def __str__(self):
        return f"{self.device_name} - {self.user.email}"
    
"""Loginhistory model"""
class LoginHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='login_histories')
    device = models.ForeignKey('users.Device', on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    STATUS_CHOICES = [('success', 'Success'),('failed', 'Failed'),]
    login_status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email} - {self.login_status} at {self.created_at}"

