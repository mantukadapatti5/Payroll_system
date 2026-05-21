from django.contrib import admin

from .models import Employee, ManagerAccount, TransactionLedger, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "role", "is_staff", "is_active")
    search_fields = ("username", "email")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_code", "name", "email", "monthly_salary", "is_active")
    search_fields = ("employee_code", "name", "email")


@admin.register(ManagerAccount)
class ManagerAccountAdmin(admin.ModelAdmin):
    list_display = ("ledger_name", "balance", "last_funded_at")


@admin.register(TransactionLedger)
class TransactionLedgerAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "employee_code", "amount_paid", "status", "executed_at")
    readonly_fields = ("transaction_id", "executed_at")
