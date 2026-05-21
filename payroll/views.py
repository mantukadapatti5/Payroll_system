import uuid

from django.contrib.auth import authenticate
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Sum
from rest_framework import status, views
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .gateways import MockPayoutGateway
from .models import Employee, ManagerAccount, TransactionLedger, User
from .permissions import IsCEOOrManager, IsManager
from .serializers import EmployeeCreateSerializer, LoginSerializer
from .utils import generate_jwt_token


class AuthLoginView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data["username"]
        password = serializer.validated_data["password"]

        user = authenticate(request, username=username, password=password)
        if not user:
            try:
                user_candidate = User.objects.get(email__iexact=username)
                if user_candidate.check_password(password):
                    user = user_candidate
            except User.DoesNotExist:
                user = None

        if not user:
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

        if user.role not in {"MANAGER", "CEO"}:
            return Response({"detail": "Unauthorized role."}, status=status.HTTP_403_FORBIDDEN)

        token = generate_jwt_token(str(user.id), user.role)
        return Response({"access_token": token, "token_type": "Bearer", "role": user.role})


class CreateEmployeeView(views.APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsManager]

    def post(self, request, *args, **kwargs):
        serializer = EmployeeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        file_obj = serializer.validated_data["profile_photo"]
        destination = f"employee-photos/{serializer.validated_data['employee_code']}.jpg"
        saved_path = default_storage.save(destination, file_obj)
        profile_url = default_storage.url(saved_path)

        employee = Employee(
            employee_code=serializer.validated_data["employee_code"],
            name=serializer.validated_data["name"],
            phone=serializer.validated_data["phone"],
            email=serializer.validated_data["email"],
            profile_photo_url=profile_url,
            monthly_salary=serializer.validated_data["monthly_salary"],
            is_active=serializer.validated_data["is_active"],
        )
        employee.set_account_number(serializer.validated_data["account_number"])
        employee.set_pan_number(serializer.validated_data["pan_number"])
        employee.save()

        return Response(
            {"employee_id": employee.employee_code, "profile_photo_url": profile_url},
            status=status.HTTP_201_CREATED,
        )


class PayrollTotalView(views.APIView):
    permission_classes = [IsCEOOrManager]

    def get(self, request, *args, **kwargs):
        total_required = Employee.objects.filter(is_active=True).aggregate(total=Sum("monthly_salary"))["total"] or 0
        return Response({"total_required": total_required})


class PayrollExecuteView(views.APIView):
    permission_classes = [IsCEOOrManager]

    def post(self, request, *args, **kwargs):
        with transaction.atomic():
            manager_account = ManagerAccount.objects.select_for_update().first()
            if not manager_account:
                return Response({"detail": "Manager account is not configured."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            employees = Employee.objects.filter(is_active=True).select_for_update()
            total_required = employees.aggregate(total=Sum("monthly_salary"))["total"] or 0

            if manager_account.balance < total_required:
                return Response(
                    {
                        "success": False,
                        "reason": "Insufficient funds",
                        "required_amount": total_required,
                        "available_amount": manager_account.balance,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payout_gateway = MockPayoutGateway()
            transaction_records = []

            manager_account.balance -= total_required
            manager_account.save(update_fields=["balance", "updated_at"])

            for employee in employees:
                payout_response = payout_gateway.disburse(
                    account_number=employee.get_account_number(),
                    amount=float(employee.monthly_salary),
                    beneficiary_name=employee.name,
                )

                status_text = "SUCCESS" if payout_response.get("status") == "SUCCESS" else "FAILED"
                reason = ""
                if status_text == "FAILED":
                    reason = payout_response.get("error", "Payout gateway failure")
                    raise Exception(reason)

                transaction_records.append(
                    TransactionLedger.objects.create(
                        transaction_id=f"PR-{uuid.uuid4()}",
                        employee=employee,
                        employee_code=employee.employee_code,
                        amount_paid=employee.monthly_salary,
                        status=status_text,
                        reason=reason,
                    )
                )

        return Response(
            {
                "success": True,
                "processed_records": len(transaction_records),
                "total_transferred": total_required,
                "manager_balance_after": manager_account.balance,
            }
        )


class PayrollHealthView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        return Response({"status": "ok", "detail": "Payroll API is available."})
