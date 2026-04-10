from django.urls import path
from .views import WalletLookupView

urlpatterns = [
    path('lookup/', WalletLookupView.as_view(), name='wallet-lookup'),
]