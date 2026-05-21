"""Django/PostgreSQL Enterprise Backend Skeleton

This file demonstrates the core backend architecture for a secure corporate HR and
payroll distribution system. It includes Django models, cryptography utilities,
JWT auth helpers, API view skeletons, and an atomic payroll execution service.
"""

import os
import sys
import types
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional

import jwt
from cryptography.fernet import Fernet

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_enterprise_backend_skeleton_settings")
    if "django_enterprise_backend_skeleton_settings" not in sys.modules:
        settings_module = types.ModuleType("django_enterprise_backend_skeleton_settings")
        settings_module.SECRET_KEY = "replace-me-in-production"
        settings_module.INSTALLED_APPS = [
            "django.contrib.auth",
            "django.contrib.contenttypes",
            "django.contrib.sessions",
        ]
        settings_module.DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": ":memory:",
            }
        }
        settings_module.USE_TZ = True
        settings_module.DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
        settings_module.MIDDLEWARE = []
        settings_module.ROOT_URLCONF = __name__
        settings_module.ALLOWED_HOSTS = ["*"]
        sys.modules["django_enterprise_backend_skeleton_settings"] = settings_module
    import django
    django.setup()

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.files.storage import default_storage
from django.db import connection, models, transaction
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import permissions, serializers, status, views, viewsets
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response


# -----------------------------------------------------------------------------
# Security utilities
# -----------------------------------------------------------------------------

ENCRYPTION_KEY = os.environ.get("FERNET_KEY") or Fernet.generate_key().decode()
FernetCipher = Fernet(ENCRYPTION_KEY.encode())
JWT_SECRET = os.environ.get("JWT_SECRET_KEY", "replace-me-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60


def encrypt_field(value: str) -> str:
    return FernetCipher.encrypt(value.encode()).decode()


def decrypt_field(value: str) -> str:
    return FernetCipher.decrypt(value.encode()).decode()


def generate_jwt_token(user_id: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRATION_MINUTES),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token: str) -> Dict[str, str]:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


# -----------------------------------------------------------------------------
# Django Models
# -----------------------------------------------------------------------------

class UserManager(BaseUserManager):
    def create_user(self, username, email, password=None, role="EMPLOYEE", **extra_fields):
        if not email:
            raise ValueError("Users must have an email address")
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, role=role, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        return self.create_user(username, email, password, role="CEO", is_staff=True, is_superuser=True, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ("CEO", "Chief Executive Officer"),
        ("MANAGER", "Manager"),
        ("EMPLOYEE", "Employee"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="EMPLOYEE")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        app_label = "django_enterprise_backend_skeleton"

    objects = UserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"


class Employee(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee_code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, unique=True)
    email = models.EmailField(unique=True)
    encrypted_account_number = models.TextField()
    encrypted_pan_number = models.TextField()
    profile_photo_url = models.URLField(max_length=1024)
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "django_enterprise_backend_skeleton"

    def set_account_number(self, account_number: str) -> None:
        self.encrypted_account_number = encrypt_field(account_number)

    def get_account_number(self) -> str:
        return decrypt_field(self.encrypted_account_number)

    def set_pan_number(self, pan_number: str) -> None:
        self.encrypted_pan_number = encrypt_field(pan_number)

    def get_pan_number(self) -> str:
        return decrypt_field(self.encrypted_pan_number)

    def __str__(self):
        return f"{self.employee_code} - {self.name}"


class ManagerAccount(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ledger_name = models.CharField(max_length=150)
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    last_funded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "django_enterprise_backend_skeleton"

    def deposit(self, amount: float) -> None:
        self.balance += amount
        self.last_funded_at = timezone.now()
        self.save(update_fields=["balance", "last_funded_at", "updated_at"])

    def __str__(self):
        return f"{self.ledger_name} - Balance: {self.balance}"


class TransactionLedger(models.Model):
    STATUS_CHOICES = [("SUCCESS", "Success"), ("FAILED", "Failed")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction_id = models.CharField(max_length=64, unique=True)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="transactions")
    employee_code = models.CharField(max_length=32)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    reason = models.TextField(blank=True)
    executed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "django_enterprise_backend_skeleton"
        ordering = ["-executed_at"]
        indexes = [models.Index(fields=["transaction_id"])]

    def __str__(self):
        return f"{self.transaction_id} - {self.employee_code} - {self.status}"


# -----------------------------------------------------------------------------
# Serializers
# -----------------------------------------------------------------------------

class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)


class EmployeeCreateSerializer(serializers.Serializer):
    employee_code = serializers.CharField(max_length=32)
    name = serializers.CharField(max_length=200)
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField()
    account_number = serializers.CharField(max_length=64)
    pan_number = serializers.CharField(max_length=32)
    monthly_salary = serializers.DecimalField(max_digits=12, decimal_places=2)
    profile_photo = serializers.ImageField()


class PayrollTotalSerializer(serializers.Serializer):
    total_required = serializers.DecimalField(max_digits=14, decimal_places=2)


# -----------------------------------------------------------------------------
# Storage / Upload Service
# -----------------------------------------------------------------------------

class StorageService:
    def upload_profile_photo(self, file_obj, destination_path: str) -> str:
        """Upload file object to cloud storage and return a secure URL."""
        saved_path = default_storage.save(destination_path, file_obj)
        return default_storage.url(saved_path)


# -----------------------------------------------------------------------------
# Banking Gateway Interface
# -----------------------------------------------------------------------------

class PayoutGatewayInterface:
    def disburse(self, account_number: str, amount: float, beneficiary_name: str) -> Dict[str, str]:
        raise NotImplementedError("Payout gateway must implement disburse().")


class MockPayoutGateway(PayoutGatewayInterface):
    def disburse(self, account_number: str, amount: float, beneficiary_name: str) -> Dict[str, str]:
        return {
            "status": "SUCCESS",
            "transaction_reference": f"MOCK-{uuid.uuid4()}",
            "account_number": account_number,
            "amount": str(amount),
            "beneficiary": beneficiary_name,
        }


# -----------------------------------------------------------------------------
# Permissions and Auth Helpers
# -----------------------------------------------------------------------------

class IsCEO(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "CEO"


class IsManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "MANAGER"


class IsCEOOrManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) in {"CEO", "MANAGER"}


# -----------------------------------------------------------------------------
# API Views
# -----------------------------------------------------------------------------

class LoginView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data["username"]
        password = serializer.validated_data["password"]

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.check_password(password):
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

        token = generate_jwt_token(str(user.id), user.role)
        return Response({"access_token": token, "role": user.role})


class CreateEmployeeView(views.APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated, IsManager]

    def post(self, request, *args, **kwargs):
        serializer = EmployeeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        storage = StorageService()
        file_obj = serializer.validated_data["profile_photo"]
        destination = f"employee-photos/{serializer.validated_data['employee_code']}.jpg"
        profile_url = storage.upload_profile_photo(file_obj, destination)

        employee = Employee(
            employee_code=serializer.validated_data["employee_code"],
            name=serializer.validated_data["name"],
            phone=serializer.validated_data["phone"],
            email=serializer.validated_data["email"],
            profile_photo_url=profile_url,
            monthly_salary=serializer.validated_data["monthly_salary"],
        )
        employee.set_account_number(serializer.validated_data["account_number"])
        employee.set_pan_number(serializer.validated_data["pan_number"])
        employee.save()

        return Response({"employee_id": employee.employee_code, "profile_photo_url": profile_url}, status=status.HTTP_201_CREATED)


class PayrollTotalView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, IsCEOOrManager]

    def get(self, request, *args, **kwargs):
        total_required = Employee.objects.filter(is_active=True).aggregate(
            total=models.Sum("monthly_salary")
        )["total"] or 0
        return Response({"total_required": total_required})


class ExecutePayrollView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, IsCEOOrManager]

    def post(self, request, *args, **kwargs):
        manager_account = ManagerAccount.objects.first()
        if not manager_account:
            return Response({"detail": "Manager account is not configured."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        employees = Employee.objects.filter(is_active=True).select_for_update()
        total_required = employees.aggregate(total=models.Sum("monthly_salary"))["total"] or 0

        if manager_account.balance < total_required:
            return Response({
                "success": False,
                "reason": "Insufficient Funds",
                "required_amount": total_required,
                "available_amount": manager_account.balance,
            }, status=status.HTTP_400_BAD_REQUEST)

        payout_gateway = MockPayoutGateway()
        transaction_records = []

        with transaction.atomic():
            manager_account.balance -= total_required
            manager_account.save(update_fields=["balance", "updated_at"])

            for employee in employees:
                account_number = employee.get_account_number()
                payout_response = payout_gateway.disburse(
                    account_number=account_number,
                    amount=float(employee.monthly_salary),
                    beneficiary_name=employee.name,
                )

                status_text = "SUCCESS" if payout_response["status"] == "SUCCESS" else "FAILED"
                reason = ""
                if status_text == "FAILED":
                    reason = payout_response.get("error", "Payout gateway failure")
                    raise ValueError(reason)

                transaction = TransactionLedger.objects.create(
                    transaction_id=f"PR-{uuid.uuid4()}",
                    employee=employee,
                    employee_code=employee.employee_code,
                    amount_paid=employee.monthly_salary,
                    status=status_text,
                    reason=reason,
                )
                transaction_records.append(transaction)

        return Response({
            "success": True,
            "processed_records": len(transaction_records),
            "total_transferred": total_required,
            "manager_balance_after": manager_account.balance,
        })


# -----------------------------------------------------------------------------
# Example Configuration Notes
# -----------------------------------------------------------------------------

"""
In settings.py, configure PostgreSQL and REST Framework:

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB'),
        'USER': os.environ.get('POSTGRES_USER'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD'),
        'HOST': os.environ.get('POSTGRES_HOST', 'localhost'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}

INSTALLED_APPS += ['rest_framework', 'your_app_name']

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated'],
}

# Use `django-storages` for S3/GCS storage backend configuration.

"""

if __name__ == "__main__":
    print("This module is a Django backend skeleton. Integrate it into a Django project and run via manage.py.")
