import os
import uuid
from datetime import datetime, timedelta

from cryptography.fernet import Fernet
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone

ENCRYPTION_KEY = os.environ.get("FERNET_KEY") or Fernet.generate_key().decode()
FernetCipher = Fernet(ENCRYPTION_KEY.encode())

JWT_EXPIRATION_MINUTES = 60


def encrypt_field(value: str) -> str:
    return FernetCipher.encrypt(value.encode()).decode()


def decrypt_field(value: str) -> str:
    return FernetCipher.decrypt(value.encode()).decode()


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
    profile_photo_url = models.URLField(max_length=1024, blank=True)
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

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
        ordering = ["-executed_at"]
        indexes = [models.Index(fields=["transaction_id"])]

    def __str__(self):
        return f"{self.transaction_id} - {self.employee_code} - {self.status}"
