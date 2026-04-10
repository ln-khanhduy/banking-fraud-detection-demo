from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from common.responses import success_response, error_response
from common.utils import get_client_ip
from .services.transaction_service import TransactionService
from .serializers import TransactionSerializer

class TransferAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        service = TransactionService()
        try:
            success, result = service.process_transfer(
                sender_user=request.user,
                receiver_account=request.data.get('receiver_account'),
                amount_str=request.data.get('amount'),
                device_fp=request.headers.get('X-Device-Fingerprint', 'unknown'),
                ip_address=get_client_ip(request),
                description=request.data.get('description', '')
            )
            
            if not success:
                return error_response(message="Giao dịch bị chặn vì lý do bảo mật.", status_code=403)

            return success_response(data={"tx_id": result.id}, message="Chuyển tiền thành công.", status_code=201)
        except Exception as e:
            return error_response(message=str(e))

class TransactionHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .repositories.transaction_repository import TransactionRepository
        repo = TransactionRepository()
        wallet = request.user.wallet
        transactions = repo.get_history_by_wallet(wallet)
        serializer = TransactionSerializer(transactions, many=True, context={'current_wallet': wallet})
        return success_response(data=serializer.data)