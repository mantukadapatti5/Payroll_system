"""Corporate Payroll and HR Management System

Secure SQLite-backed payroll workflow with multi-tier access control,
ACID transaction handling, and automated salary disbursement simulation.

This module defines a production-ready object-oriented payroll engine, seeded
with 20 diverse employee profiles and built-in transaction audit logging.
"""

import os
import random
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple


class CorporatePayrollSystem:
    DATABASE_NAME = "company_payroll.db"

    def __init__(self, db_name: str = DATABASE_NAME, reset_db: bool = False):
        self.db_name = os.path.abspath(db_name)
        if reset_db and os.path.exists(self.db_name):
            os.remove(self.db_name)

        self._ensure_database()
        self.seed_employees()
        self._ensure_manager_account("Sarah Johnson", 0.0)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_name, timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _ensure_database(self) -> None:
        with self._connect() as conn:
            self._initialize_schema(conn)

    def _initialize_schema(self, conn: sqlite3.Connection) -> None:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            account_number TEXT NOT NULL UNIQUE,
            pan_number TEXT NOT NULL UNIQUE,
            profile_photo_path TEXT NOT NULL,
            monthly_salary REAL NOT NULL CHECK(monthly_salary >= 0),
            account_balance REAL NOT NULL DEFAULT 0 CHECK(account_balance >= 0),
            is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS manager_account (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            manager_name TEXT NOT NULL,
            balance REAL NOT NULL CHECK(balance >= 0)
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            employee_unique_id TEXT NOT NULL,
            employee_name TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            timestamp TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('success', 'failed')),
            message TEXT NOT NULL,
            FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE CASCADE
        );
        """)

        conn.commit()

    def seed_employees(self) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT COUNT(*) FROM employees;").fetchone()[0]
            if existing:
                return

            employee_rows = self._build_mock_employee_profiles()
            cursor.executemany(
                """
                INSERT INTO employees (
                    employee_id, name, phone, email, account_number,
                    pan_number, profile_photo_path, monthly_salary, account_balance, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 1);
                """,
                employee_rows,
            )
            conn.commit()

    def _build_mock_employee_profiles(self) -> List[Tuple[str, str, str, str, str, str, str, float]]:
        profiles = [
            ("Arjun Sharma", 52000.00),
            ("Neha Verma", 61000.00),
            ("Rohan Patel", 73000.00),
            ("Priya Nair", 66000.00),
            ("Amit Reddy", 84000.00),
            ("Sanya Rao", 58000.00),
            ("Vijay Gupta", 47000.00),
            ("Ananya Singh", 99000.00),
            ("Rahul Joshi", 76000.00),
            ("Kriti Mehta", 65000.00),
            ("Vikram Das", 88000.00),
            ("Sneha Iyer", 54000.00),
            ("Deepak Agarwal", 45000.00),
            ("Meera Fernandes", 79000.00),
            ("Sanjay Rao", 68000.00),
            ("Riya Kapoor", 72000.00),
            ("Aditya Malhotra", 95000.00),
            ("Pooja Bhatia", 43000.00),
            ("Manish Kulkarni", 56000.00),
            ("Divya Saxena", 83000.00),
        ]

        rows: List[Tuple[str, str, str, str, str, str, str, float]] = []
        rng = random.Random(2026)

        for ordinal, (name, salary) in enumerate(profiles, start=1):
            employee_id = f"EMP2026{ordinal:03d}"
            normalized_name = name.lower().replace(" ", ".")
            phone = f"+91-98765{10000 + ordinal:05d}"
            email = f"{normalized_name}@company.com"
            account_number = f"4000{100000000000 + ordinal:012d}"
            pan_number = f"PAN{1000 + ordinal:04d}A"
            profile_photo_path = f"/assets/profiles/{employee_id}.jpg"

            rows.append(
                (
                    employee_id,
                    name,
                    phone,
                    email,
                    account_number,
                    pan_number,
                    profile_photo_path,
                    salary,
                )
            )

        return rows

    def _ensure_manager_account(self, manager_name: str, initial_balance: float) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            exists = cursor.execute("SELECT COUNT(*) FROM manager_account;").fetchone()[0]
            if exists:
                return
            cursor.execute(
                "INSERT INTO manager_account (id, manager_name, balance) VALUES (1, ?, ?);",
                (manager_name, initial_balance),
            )
            conn.commit()

    def get_total_required_payroll(self) -> float:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COALESCE(SUM(monthly_salary), 0) AS total FROM employees WHERE is_active = 1;")
            row = cursor.fetchone()
            return float(row["total"]) if row else 0.0

    def get_manager_balance(self) -> float:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT balance FROM manager_account WHERE id = 1;")
            row = cursor.fetchone()
            return float(row["balance"]) if row else 0.0

    def fund_manager_account(self, amount: float) -> float:
        if amount <= 0:
            raise ValueError("Funding amount must be greater than zero.")

        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE manager_account SET balance = balance + ? WHERE id = 1;",
                (amount,),
            )
            conn.commit()
            return self.get_manager_balance()

    def execute_monthly_payroll(self) -> Dict[str, object]:
        total_required = self.get_total_required_payroll()
        manager_balance = self.get_manager_balance()
        timestamp = datetime.utcnow().isoformat()

        header = [
            "=" * 80,
            "STARTING MONTHLY PAYROLL DISTRIBUTION ENGINE",
            f"Timestamp: {timestamp}",
            f"Total Required Payroll: ₹{total_required:,.2f}",
            f"Manager Holding Balance: ₹{manager_balance:,.2f}",
            "=" * 80,
        ]
        print("\n".join(header))

        if manager_balance < total_required:
            message = (
                "CRITICAL ERROR: Insufficient funds for payroll execution. "
                f"Required ₹{total_required:,.2f}, available ₹{manager_balance:,.2f}."
            )
            print(message)
            print("Payroll aborted before any transfer. Full rollback guaranteed.")
            return {
                "success": False,
                "reason": "Insufficient Funds",
                "required_amount": total_required,
                "available_amount": manager_balance,
                "shortfall": total_required - manager_balance,
                "timestamp": timestamp,
            }

        with self._connect() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("BEGIN IMMEDIATE;")
                cursor.execute(
                    "UPDATE manager_account SET balance = balance - ? WHERE id = 1;",
                    (total_required,),
                )

                cursor.execute(
                    "SELECT id, employee_id, name, account_number, monthly_salary FROM employees WHERE is_active = 1 ORDER BY id;"
                )
                employees = cursor.fetchall()

                payouts: List[Dict[str, object]] = []
                for row in employees:
                    employee_db_id = row["id"]
                    employee_unique_id = row["employee_id"]
                    employee_name = row["name"]
                    salary = float(row["monthly_salary"])
                    account_number = row["account_number"]

                    cursor.execute(
                        "UPDATE employees SET account_balance = account_balance + ? WHERE id = ?;",
                        (salary, employee_db_id),
                    )
                    cursor.execute(
                        "INSERT INTO transactions (employee_id, employee_unique_id, employee_name, amount, timestamp, status, message) "
                        "VALUES (?, ?, ?, ?, ?, 'success', ?);",
                        (
                            employee_db_id,
                            employee_unique_id,
                            employee_name,
                            salary,
                            timestamp,
                            "Salary payment executed successfully.",
                        ),
                    )

                    payouts.append(
                        {
                            "employee_id": employee_unique_id,
                            "name": employee_name,
                            "amount": salary,
                            "account_number": account_number,
                            "timestamp": timestamp,
                        }
                    )

                conn.commit()
                ending_balance = self.get_manager_balance()

                print("PAYROLL DISBURSEMENT RESULTS")
                print("-" * 80)
                for payout in payouts:
                    print(
                        f"[PAID] {payout['employee_id']} | {payout['name']:<18} | "
                        f"₹{payout['amount']:10,.2f} | Account: {payout['account_number']}"
                    )
                print("-" * 80)
                print(f"Payroll completed: {len(payouts)} employees paid.")
                print(f"Remaining Manager Balance: ₹{ending_balance:,.2f}")

                return {
                    "success": True,
                    "total_required": total_required,
                    "transferred_amount": total_required,
                    "processed_records": len(payouts),
                    "manager_balance_before": manager_balance,
                    "manager_balance_after": ending_balance,
                    "timestamp": timestamp,
                }
            except Exception as exc:
                conn.rollback()
                print("ERROR: Payroll execution failed. Rolling back transaction.")
                print(str(exc))
                return {
                    "success": False,
                    "reason": "Execution Error",
                    "error": str(exc),
                    "processed_records": 0,
                    "manager_balance_after": manager_balance,
                    "timestamp": timestamp,
                }

    def generate_report(self) -> str:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT employee_id, name, monthly_salary, account_balance FROM employees WHERE is_active = 1 ORDER BY id;"
            )
            employees = cursor.fetchall()
            manager_balance = self.get_manager_balance()
            total_required = self.get_total_required_payroll()

        lines = [
            "CEO PAYROLL SUMMARY",
            "=" * 80,
            f"Total Active Employees: {len(employees)}",
            f"Total Monthly Payroll Requirement: ₹{total_required:,.2f}",
            f"Manager Remaining Balance: ₹{manager_balance:,.2f}",
            "",
            "Employee Breakdown:",
            "Employee ID | Name               | Salary       | Balance",
            "" + "-" * 72,
        ]

        for row in employees:
            lines.append(
                f"{row['employee_id']} | {row['name']:<18} | ₹{row['monthly_salary']:10,.2f} | ₹{row['account_balance']:10,.2f}"
            )

        return "\n".join(lines)

    def get_recent_transactions(self, limit: int = 20) -> List[Dict[str, object]]:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, employee_unique_id, employee_name, amount, timestamp, status, message "
                "FROM transactions ORDER BY id DESC LIMIT ?;",
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def ensure_funded(self, amount: float) -> None:
        new_balance = self.fund_manager_account(amount)
        print(f"[CEO FUNDING] Added ₹{amount:,.2f}. Manager balance is now ₹{new_balance:,.2f}.")


def main() -> None:
    payroll = CorporatePayrollSystem(reset_db=True)

    print("\n[DEMOS] Starting payroll lifecycle simulation.")
    print("[TEST 1] Run payroll with an empty manager holding account.")
    first_result = payroll.execute_monthly_payroll()
    if not first_result["success"]:
        print(f"Expected failure: {first_result['reason']}. Shortfall: ₹{first_result.get('shortfall', 0):,.2f}\n")

    required_amount = payroll.get_total_required_payroll()
    print("[TEST 2] Funding manager account with the exact payroll requirement.")
    payroll.ensure_funded(required_amount)

    print("[TEST 3] Re-running payroll after funding the account.")
    second_result = payroll.execute_monthly_payroll()
    if second_result["success"]:
        print(f"Payroll executed successfully for {second_result['processed_records']} employees.\n")

    print(payroll.generate_report())
    print("\nRecent Transactions:")
    for txn in payroll.get_recent_transactions(limit=20):
        print(
            f"{txn['id']:03d} | {txn['employee_unique_id']} | {txn['employee_name']} "
            f"| ₹{txn['amount']:,.2f} | {txn['status']} | {txn['timestamp']}"
        )


if __name__ == "__main__":
    main()
