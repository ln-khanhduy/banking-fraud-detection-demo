from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from common.responses import success_response, error_response
from .models import Wallet

class WalletLookupView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        account_number = request.query_params.get('account_number')
        if not account_number:
            return error_response(message="Vui lòng cung cấp số tài khoản.")
            
        try:
            wallet = Wallet.objects.select_related('user').get(account_number=account_number)
            return success_response(data={
                "full_name": wallet.user.full_name,
                "account_number": wallet.account_number,
                "status": wallet.status
            })
        except Wallet.DoesNotExist:
            return error_response(message="Không tìm thấy tài khoản thụ hưởng.", status_code=404)