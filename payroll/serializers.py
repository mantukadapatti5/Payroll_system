from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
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
    is_active = serializers.BooleanField(default=True)
