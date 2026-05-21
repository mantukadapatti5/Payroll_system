from django.urls import path

from .views import (
    AuthLoginView,
    CreateEmployeeView,
    PayrollExecuteView,
    PayrollHealthView,
    PayrollTotalView,
)

urlpatterns = [
    path("auth/login/", AuthLoginView.as_view(), name="auth-login"),
    path("employees/", CreateEmployeeView.as_view(), name="create-employee"),
    path("payroll/total/", PayrollTotalView.as_view(), name="payroll-total"),
    path("payroll/execute/", PayrollExecuteView.as_view(), name="payroll-execute"),
    path("health/", PayrollHealthView.as_view(), name="payroll-health"),
]
