from rest_framework.exceptions import APIException
from rest_framework import status

class InsufficientBalance(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Số dư trong ví không đủ để thực hiện giao dịch.'
    default_code = 'insufficient_balance'

class WalletLocked(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = 'Ví của bạn hiện đang bị khóa.'
    default_code = 'wallet_locked'