import uuid

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from payroll.models import Employee, ManagerAccount, User


class Command(BaseCommand):
    help = "Seed the database with enterprise payroll data, including a Manager login and employee ledger." 

    def handle(self, *args, **options):
        with transaction.atomic():
            manager_user, created = User.objects.get_or_create(
                username="manager",
                defaults={
                    "email": "manager@example.com",
                    "role": "MANAGER",
                    "is_staff": False,
                    "is_superuser": False,
                },
            )
            if created:
                manager_user.set_password("123")
                manager_user.save(update_fields=["password"])
                self.stdout.write(self.style.SUCCESS("Created seeded manager user: manager"))
            else:
                self.stdout.write(self.style.WARNING("Manager user already exists. Skipping creation."))

            ceo_user, ceo_created = User.objects.get_or_create(
                username="ceo",
                defaults={
                    "email": "ceo@example.com",
                    "role": "CEO",
                    "is_staff": True,
                    "is_superuser": True,
                },
            )
            if ceo_created:
                ceo_user.set_password("ChangeMe123!")
                ceo_user.save(update_fields=["password"])
                self.stdout.write(self.style.SUCCESS("Created seeded CEO user: ceo"))
            else:
                self.stdout.write(self.style.WARNING("CEO user already exists. Skipping creation."))

            employee_names = [
                "Aiden Parker",
                "Becca Morgan",
                "Cameron Liu",
                "Daniela Ruiz",
                "Elena Novak",
                "Felix Gray",
                "Grace Patel",
                "Hugo Kim",
                "Iris Thompson",
                "Jade Foster",
                "Kiran Shah",
                "Lina Carter",
                "Mason Brooks",
                "Nadia Khan",
                "Oscar Reed",
                "Priya Nair",
                "Quinn Sanders",
                "Rhea Desai",
                "Samira Owens",
                "Trent Hughes",
            ]

            base_salary = 9500
            total_salary = 0
            for index, name in enumerate(employee_names, start=1):
                employee_code = f"EMP{1000 + index}"
                email = f"{name.split()[0].lower()}{index}@example.com"
                phone_number = f"+1555000{100 + index:03d}"
                account_number = f"5000{index:08d}"
                pan_number = f"PAN{uuid.uuid4().hex[:8].upper()}"
                monthly_salary = base_salary + (index * 250)
                total_salary += monthly_salary

                employee, created = Employee.objects.get_or_create(
                    employee_code=employee_code,
                    defaults={
                        "name": name,
                        "phone": phone_number,
                        "email": email,
                        "profile_photo_url": f"https://cdn.example.com/employee-photos/{employee_code}.jpg",
                        "monthly_salary": monthly_salary,
                        "is_active": True,
                    },
                )
                if created:
                    employee.set_account_number(account_number)
                    employee.set_pan_number(pan_number)
                    employee.save()
                    self.stdout.write(self.style.SUCCESS(f"Created employee {employee_code}: {name}"))
                else:
                    self.stdout.write(self.style.WARNING(f"Employee {employee_code} already exists. Skipping."))

            manager_account, account_created = ManagerAccount.objects.get_or_create(
                ledger_name="Corporate Payroll Holding",
                defaults={
                    "balance": total_salary * 2,
                    "last_funded_at": timezone.now(),
                },
            )
            if account_created:
                self.stdout.write(self.style.SUCCESS("Created manager ledger account with initial balance."))
            else:
                self.stdout.write(self.style.WARNING("Manager ledger account already exists. Skipping."))

            self.stdout.write(self.style.SUCCESS("Enterprise payroll seed data installation complete."))
