from django.urls import path
from .views import TransferAPIView, TransactionHistoryAPIView

urlpatterns = [
    path('transfer/', TransferAPIView.as_view(), name='transfer'),
    path('history/', TransactionHistoryAPIView.as_view(), name='history'),
]