"""
Payroll Distribution System
A hierarchical payroll management system for automated monthly salary distribution.

System Architecture:
- Owner/CEO: Top-level oversight
- Manager: Central "Holding Account" that funds payroll
- Employees: 20 individuals with fixed monthly salaries

Author: Financial Software Architect
Version: 1.0.0
"""

from datetime import datetime
from typing import List, Dict, Tuple
from dataclasses import dataclass, asdict
import json


# ============================================================================
# PART 1: DATA STRUCTURES
# ============================================================================

@dataclass
class Employee:
    """
    Represents an individual employee in the organization.
    
    Attributes:
        employee_id (str): Unique identifier for the employee
        name (str): Employee's full name
        role (str): Job title/position
        fixed_monthly_salary (float): Fixed monthly salary amount
        account_balance (float): Current account balance
    """
    employee_id: str
    name: str
    role: str
    fixed_monthly_salary: float
    account_balance: float = 0.0

    def __repr__(self):
        return (f"Employee(ID: {self.employee_id}, Name: {self.name}, "
                f"Role: {self.role}, Salary: ${self.fixed_monthly_salary:,.2f})")


@dataclass
class ManagerAccount:
    """
    Represents the Manager's central holding account for payroll funding.
    
    Attributes:
        account_id (str): Unique identifier for the account
        manager_name (str): Name of the manager
        balance (float): Current account balance
        total_payroll_requirement (float): Sum of all employee salaries
    """
    account_id: str
    manager_name: str
    balance: float
    total_payroll_requirement: float = 0.0

    def __repr__(self):
        return (f"ManagerAccount(ID: {self.account_id}, Manager: {self.manager_name}, "
                f"Balance: ${self.balance:,.2f}, Requirement: ${self.total_payroll_requirement:,.2f})")


@dataclass
class TransactionRecord:
    """
    Represents a single payroll transaction.
    
    Attributes:
        transaction_id (str): Unique transaction identifier
        employee_id (str): Employee receiving payment
        employee_name (str): Employee's name
        amount (float): Amount transferred
        timestamp (str): When the transaction occurred
        status (str): 'success' or 'failed'
        error_message (str): Error details if transaction failed
    """
    transaction_id: str
    employee_id: str
    employee_name: str
    amount: float
    timestamp: str
    status: str
    error_message: str = None


class PayrollDistributionSystem:
    """
    Main system for managing payroll operations.
    Handles employee data, manager accounts, and distribution logic.
    """

    def __init__(self, owner_name: str = "CEO/Owner"):
        """
        Initialize the payroll system.
        
        Args:
            owner_name (str): Name of the organization owner/CEO
        """
        self.owner_name = owner_name
        self.employees: List[Employee] = []
        self.manager_account: ManagerAccount = None
        self.transaction_history: List[TransactionRecord] = []
        self._transaction_counter = 0

    # ========================================================================
    # PART 2: DATA MANAGEMENT FUNCTIONS
    # ========================================================================

    def add_employee(self, employee_id: str, name: str, role: str, 
                     fixed_monthly_salary: float) -> Employee:
        """
        Add a new employee to the system.
        
        Args:
            employee_id (str): Unique employee identifier
            name (str): Employee's full name
            role (str): Job title
            fixed_monthly_salary (float): Monthly salary amount
            
        Returns:
            Employee: The newly created employee record
            
        Raises:
            ValueError: If employee_id already exists or salary is negative
        """
        # Validation
        if any(emp.employee_id == employee_id for emp in self.employees):
            raise ValueError(f"Employee ID '{employee_id}' already exists.")
        if fixed_monthly_salary < 0:
            raise ValueError("Fixed monthly salary cannot be negative.")

        employee = Employee(
            employee_id=employee_id,
            name=name,
            role=role,
            fixed_monthly_salary=fixed_monthly_salary,
            account_balance=0.0
        )
        self.employees.append(employee)
        return employee

    def setup_manager_account(self, account_id: str, manager_name: str, 
                             initial_balance: float) -> ManagerAccount:
        """
        Initialize the Manager's central holding account.
        
        Args:
            account_id (str): Unique account identifier
            manager_name (str): Manager's name
            initial_balance (float): Initial funding amount
            
        Returns:
            ManagerAccount: The manager's account object
            
        Raises:
            ValueError: If initial_balance is negative
        """
        if initial_balance < 0:
            raise ValueError("Initial balance cannot be negative.")

        self.manager_account = ManagerAccount(
            account_id=account_id,
            manager_name=manager_name,
            balance=initial_balance,
            total_payroll_requirement=0.0
        )
        return self.manager_account

    # CamelCase wrappers for compatibility with example usage
    def addEmployee(self, employee_id: str, name: str, role: str, fixed_monthly_salary: float) -> Employee:
        return self.add_employee(employee_id, name, role, fixed_monthly_salary)

    def setupManagerAccount(self, account_id: str, manager_name: str, initial_balance: float) -> ManagerAccount:
        return self.setup_manager_account(account_id, manager_name, initial_balance)

    def executeMonthlyPayroll(self):
        return self.execute_monthly_payroll()

    def generatePayrollReport(self, last_execution_report=None):
        return self.generate_payroll_report(last_execution_report)

    def generateTransactionReceipt(self):
        return self.generate_transaction_receipt()

    def get_employee_by_id(self, employee_id: str) -> Employee:
        """
        Retrieve an employee record by ID.
        
        Args:
            employee_id (str): The employee's ID
            
        Returns:
            Employee: The employee record, or None if not found
        """
        for emp in self.employees:
            if emp.employee_id == employee_id:
                return emp
        return None

    # ========================================================================
    # PART 3: PAYROLL CALCULATION FUNCTION (The Ledger)
    # ========================================================================

    def calculate_total_payroll(self) -> float:
        """
        Calculate the total monthly payroll requirement.
        
        This function sums all employee fixed monthly salaries to determine
        the minimum balance the Manager's account must have.
        
        Returns:
            float: Total monthly payroll requirement
        """
        total = sum(emp.fixed_monthly_salary for emp in self.employees)
        if self.manager_account:
            self.manager_account.total_payroll_requirement = total
        return total

    def get_payroll_breakdown(self) -> Dict:
        """
        Generate a detailed breakdown of payroll by role/salary level.
        
        Returns:
            Dict: Breakdown showing salary levels and employee counts
        """
        breakdown = {}
        for emp in self.employees:
            salary_key = f"${emp.fixed_monthly_salary:,.2f}"
            if salary_key not in breakdown:
                breakdown[salary_key] = {"count": 0, "employees": []}
            breakdown[salary_key]["count"] += 1
            breakdown[salary_key]["employees"].append(emp.name)
        return breakdown

    # ========================================================================
    # PART 4: DISTRIBUTION ENGINE (The Core)
    # ========================================================================

    def _generate_transaction_id(self) -> str:
        """
        Generate a unique transaction ID.
        
        Returns:
            str: Unique transaction identifier
        """
        self._transaction_counter += 1
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"TXN-{timestamp}-{self._transaction_counter:05d}"

    def _record_transaction(self, employee_id: str, employee_name: str, 
                           amount: float, status: str, 
                           error_message: str = None) -> TransactionRecord:
        """
        Record a transaction in the transaction history.
        
        Args:
            employee_id (str): Employee ID
            employee_name (str): Employee name
            amount (float): Transaction amount
            status (str): 'success' or 'failed'
            error_message (str): Error description if failed
            
        Returns:
            TransactionRecord: The recorded transaction
        """
        record = TransactionRecord(
            transaction_id=self._generate_transaction_id(),
            employee_id=employee_id,
            employee_name=employee_name,
            amount=amount,
            timestamp=datetime.now().isoformat(),
            status=status,
            error_message=error_message
        )
        self.transaction_history.append(record)
        return record

    def execute_monthly_payroll(self) -> Tuple[bool, Dict]:
        """
        Execute the monthly payroll distribution.
        
        This is the main distribution engine that:
        1. Validates the manager's account has sufficient funds
        2. Loops through all employees
        3. Deducts salary from manager's account
        4. Credits salary to employee's account
        5. Generates transaction log
        
        Returns:
            Tuple[bool, Dict]: (success: bool, report: Dict with transaction details)
            
        Raises:
            RuntimeError: If manager account is not set up or no employees exist
        """
        # Pre-execution validations
        if not self.manager_account:
            raise RuntimeError("Manager account not initialized. Call setup_manager_account() first.")
        if not self.employees:
            raise RuntimeError("No employees in the system. Add employees before executing payroll.")

        # Calculate total payroll requirement
        total_payroll = self.calculate_total_payroll()
        current_balance = self.manager_account.balance

        # ====================================================================
        # CRITICAL CHECK: Insufficient Funds
        # ====================================================================
        if current_balance < total_payroll:
            alert_message = (
                f"⚠️  CRITICAL: INSUFFICIENT PAYROLL FUNDS\n"
                f"   Required: ${total_payroll:,.2f}\n"
                f"   Available: ${current_balance:,.2f}\n"
                f"   Shortfall: ${total_payroll - current_balance:,.2f}\n"
                f"   STATUS: PAYROLL FROZEN - NO TRANSACTIONS EXECUTED"
            )
            print(alert_message)

            # Record failed transactions for all employees
            for emp in self.employees:
                self._record_transaction(
                    employee_id=emp.employee_id,
                    employee_name=emp.name,
                    amount=emp.fixed_monthly_salary,
                    status="failed",
                    error_message="Manager account has insufficient funds"
                )

            return False, {
                "success": False,
                "reason": "Insufficient Funds",
                "required_amount": total_payroll,
                "available_amount": current_balance,
                "shortfall": total_payroll - current_balance,
                "transactions_executed": 0,
                "transactions_failed": len(self.employees),
                "manager_balance_before": current_balance,
                "manager_balance_after": current_balance
            }

        # ====================================================================
        # PAYROLL EXECUTION: Loop through employees and distribute salaries
        # ====================================================================
        successful_transfers = 0
        failed_transfers = 0
        transferred_amount = 0.0

        for emp in self.employees:
            try:
                # Deduct from manager's account
                self.manager_account.balance -= emp.fixed_monthly_salary

                # Credit to employee's account
                emp.account_balance += emp.fixed_monthly_salary

                # Record successful transaction
                self._record_transaction(
                    employee_id=emp.employee_id,
                    employee_name=emp.name,
                    amount=emp.fixed_monthly_salary,
                    status="success"
                )

                successful_transfers += 1
                transferred_amount += emp.fixed_monthly_salary

            except Exception as e:
                # Record failed transaction
                self._record_transaction(
                    employee_id=emp.employee_id,
                    employee_name=emp.name,
                    amount=emp.fixed_monthly_salary,
                    status="failed",
                    error_message=str(e)
                )
                failed_transfers += 1
                # Restore manager's balance for this failed transaction
                self.manager_account.balance += emp.fixed_monthly_salary

        # ====================================================================
        # GENERATE COMPLETION REPORT
        # ====================================================================
        report = {
            "success": True,
            "execution_timestamp": datetime.now().isoformat(),
            "payroll_period": f"{datetime.now().strftime('%B %Y')}",
            "total_payroll_distributed": transferred_amount,
            "transactions_executed": successful_transfers,
            "transactions_failed": failed_transfers,
            "manager_balance_before": current_balance,
            "manager_balance_after": self.manager_account.balance,
            "total_employees": len(self.employees),
        }

        return True, report

    # ========================================================================
    # PART 5: REPORTING AND LOGGING
    # ========================================================================

    def generate_transaction_receipt(self) -> str:
        """
        Generate a detailed receipt of recent transactions.
        
        Returns:
            str: Formatted transaction receipt
        """
        if not self.transaction_history:
            return "No transactions recorded yet."

        receipt = "\n" + "="*80 + "\n"
        receipt += "PAYROLL DISTRIBUTION RECEIPT\n"
        receipt += "="*80 + "\n\n"

        # Get last batch of transactions (assuming monthly execution)
        # For detailed view, show all transactions
        receipt += f"Total Transactions Recorded: {len(self.transaction_history)}\n"
        receipt += f"Timestamp: {datetime.now().isoformat()}\n\n"

        receipt += f"{'Transaction ID':<25} {'Employee':<20} {'Amount':<15} {'Status':<10}\n"
        receipt += "-"*80 + "\n"

        for txn in self.transaction_history[-20:]:  # Show last 20 transactions
            receipt += f"{txn.transaction_id:<25} {txn.employee_name:<20} "
            receipt += f"${txn.amount:>12,.2f}  {txn.status:<10}\n"
            if txn.error_message:
                receipt += f"{'ERROR:':<25} {txn.error_message}\n"

        receipt += "="*80 + "\n"
        return receipt

    def generate_payroll_report(self, last_execution_report: Dict = None) -> str:
        """
        Generate a comprehensive payroll report for CEO and Manager.
        
        Args:
            last_execution_report (Dict): Report from execute_monthly_payroll()
            
        Returns:
            str: Formatted payroll report
        """
        report = "\n" + "="*80 + "\n"
        report += "MONTHLY PAYROLL REPORT\n"
        report += f"Organization: {self.owner_name}\n"
        report += f"Manager: {self.manager_account.manager_name if self.manager_account else 'N/A'}\n"
        report += "="*80 + "\n\n"

        # Employee Summary
        report += "EMPLOYEE SUMMARY:\n"
        report += "-"*80 + "\n"
        report += f"Total Employees: {len(self.employees)}\n"
        report += f"Total Monthly Payroll Requirement: ${self.calculate_total_payroll():,.2f}\n\n"

        # Payroll Breakdown
        report += "PAYROLL BREAKDOWN BY SALARY LEVEL:\n"
        breakdown = self.get_payroll_breakdown()
        for salary_level, data in sorted(breakdown.items()):
            report += f"  {salary_level}: {data['count']} employee(s)\n"

        report += "\n"

        # Manager Account Status
        if self.manager_account:
            report += "MANAGER'S HOLDING ACCOUNT:\n"
            report += "-"*80 + "\n"
            report += f"Account ID: {self.manager_account.account_id}\n"
            report += f"Current Balance: ${self.manager_account.balance:,.2f}\n"
            report += f"Total Payroll Requirement: ${self.manager_account.total_payroll_requirement:,.2f}\n"
            report += f"Remaining After Payroll: ${self.manager_account.balance - self.manager_account.total_payroll_requirement:,.2f}\n\n"

        # Execution Report
        if last_execution_report:
            report += "LAST EXECUTION REPORT:\n"
            report += "-"*80 + "\n"
            if last_execution_report['success']:
                report += f"Status: ✅ SUCCESS\n"
                report += f"Payroll Period: {last_execution_report.get('payroll_period', 'N/A')}\n"
                report += f"Total Distributed: ${last_execution_report['total_payroll_distributed']:,.2f}\n"
                report += f"Successful Transfers: {last_execution_report['transactions_executed']}\n"
                report += f"Failed Transfers: {last_execution_report['transactions_failed']}\n"
                report += f"Manager Balance Before: ${last_execution_report['manager_balance_before']:,.2f}\n"
                report += f"Manager Balance After: ${last_execution_report['manager_balance_after']:,.2f}\n"
            else:
                report += f"Status: ❌ FAILED\n"
                report += f"Reason: {last_execution_report.get('reason', 'Unknown')}\n"
                report += f"Required Amount: ${last_execution_report.get('required_amount', 0):,.2f}\n"
                report += f"Available Amount: ${last_execution_report.get('available_amount', 0):,.2f}\n"
                report += f"Shortfall: ${last_execution_report.get('shortfall', 0):,.2f}\n"

        report += "\n" + "="*80 + "\n"
        return report

    def export_transaction_history_json(self, filepath: str) -> None:
        """
        Export transaction history to a JSON file.
        
        Args:
            filepath (str): Path to save the JSON file
        """
        history_data = [asdict(txn) for txn in self.transaction_history]
        with open(filepath, 'w') as f:
            json.dump(history_data, f, indent=2)
        print(f"✅ Transaction history exported to: {filepath}")

    def display_all_employees(self) -> str:
        """
        Display all employees in the system with their details.
        
        Returns:
            str: Formatted employee list
        """
        display = "\n" + "="*100 + "\n"
        display += "EMPLOYEE DIRECTORY\n"
        display += "="*100 + "\n"
        display += f"{'ID':<8} {'Name':<25} {'Role':<25} {'Monthly Salary':<20} {'Account Balance':<20}\n"
        display += "-"*100 + "\n"

        for emp in self.employees:
            display += (f"{emp.employee_id:<8} {emp.name:<25} {emp.role:<25} "
                       f"${emp.fixed_monthly_salary:>17,.2f}  ${emp.account_balance:>18,.2f}\n")

        display += "="*100 + "\n"
        return display


# ============================================================================
# PART 6: MOCK DATA AND DEMONSTRATION
# ============================================================================

def create_mock_dataset() -> PayrollDistributionSystem:
    """
    Create a mock payroll system with 20 sample employees and various salary packages.
    
    Returns:
        PayrollDistributionSystem: Initialized system with mock data
    """
    system = PayrollDistributionSystem(owner_name="ULTRON Corporation")

    # Setup Manager Account
    system.setup_manager_account(
        account_id="MGR-001",
        manager_name="Sarah Johnson",
        initial_balance=95000.00
    )

    # Create 20 employees with varying salary packages
    mock_employees = [
        ("EMP-001", "Alice Chen", "Senior Software Engineer", 5500.00),
        ("EMP-002", "Bob Martinez", "Senior Software Engineer", 5500.00),
        ("EMP-003", "Carol Williams", "Product Manager", 6000.00),
        ("EMP-004", "David Kim", "Product Manager", 6000.00),
        ("EMP-005", "Emma Davis", "Junior Developer", 4000.00),
        ("EMP-006", "Frank Johnson", "Junior Developer", 4000.00),
        ("EMP-007", "Grace Lee", "Data Scientist", 5200.00),
        ("EMP-008", "Henry Brown", "Data Scientist", 5200.00),
        ("EMP-009", "Iris Thompson", "DevOps Engineer", 5800.00),
        ("EMP-010", "Jack Wilson", "DevOps Engineer", 5800.00),
        ("EMP-011", "Karen White", "UI/UX Designer", 4500.00),
        ("EMP-012", "Leo Rodriguez", "UI/UX Designer", 4500.00),
        ("EMP-013", "Mia Garcia", "Business Analyst", 4200.00),
        ("EMP-014", "Nathan Taylor", "QA Engineer", 4300.00),
        ("EMP-015", "Olivia Anderson", "QA Engineer", 4300.00),
        ("EMP-016", "Paul Jackson", "HR Specialist", 3800.00),
        ("EMP-017", "Quinn Martinez", "Finance Analyst", 4100.00),
        ("EMP-018", "Rachel Green", "Marketing Manager", 5000.00),
        ("EMP-019", "Samuel Lee", "Sales Executive", 4800.00),
        ("EMP-020", "Tina Clark", "Operations Manager", 5500.00),
    ]

    for emp_id, name, role, salary in mock_employees:
        system.add_employee(emp_id, name, role, salary)

    return system


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*80)
    print("PAYROLL DISTRIBUTION SYSTEM - DEMONSTRATION")
    print("="*80)

    # Step 1: Initialize system with mock data
    print("\n[STEP 1] Initializing Payroll System with Mock Data...")
    payroll_system = create_mock_dataset()

    # Step 2: Display employee directory
    print(payroll_system.display_all_employees())

    # Step 3: Calculate total payroll
    print("\n[STEP 2] Calculating Total Monthly Payroll Requirement...")
    total_payroll = payroll_system.calculate_total_payroll()
    print(f"✅ Total Monthly Payroll Required: ${total_payroll:,.2f}")

    # Step 4: Display payroll breakdown
    print("\n[STEP 3] Payroll Breakdown by Salary Level:")
    breakdown = payroll_system.get_payroll_breakdown()
    for salary_level, data in sorted(breakdown.items()):
        print(f"  {salary_level}: {data['count']} employee(s) - {', '.join(data['employees'])}")

    # Step 5: Show manager account status
    print("\n[STEP 4] Manager's Holding Account Status:")
    print(f"  Account ID: {payroll_system.manager_account.account_id}")
    print(f"  Manager: {payroll_system.manager_account.manager_name}")
    print(f"  Current Balance: ${payroll_system.manager_account.balance:,.2f}")
    print(f"  Required for Payroll: ${total_payroll:,.2f}")
    print(f"  Surplus/Shortfall: ${payroll_system.manager_account.balance - total_payroll:,.2f}")

    # Step 6: EXECUTE PAYROLL
    print("\n[STEP 5] EXECUTING MONTHLY PAYROLL...")
    print("-"*80)
    success, report = payroll_system.execute_monthly_payroll()

    if success:
        print("\n✅ PAYROLL EXECUTION SUCCESSFUL!")
        print(f"   Total Distributed: ${report['total_payroll_distributed']:,.2f}")
        print(f"   Successful Transfers: {report['transactions_executed']}/{len(payroll_system.employees)}")
        print(f"   Manager Balance After: ${report['manager_balance_after']:,.2f}")
    else:
        print("\n❌ PAYROLL EXECUTION FAILED!")
        print(f"   Reason: {report['reason']}")
        print(f"   Required: ${report['required_amount']:,.2f}")
        print(f"   Available: ${report['available_amount']:,.2f}")
        print(f"   Shortfall: ${report['shortfall']:,.2f}")

    # Step 7: Generate comprehensive reports
    print(payroll_system.generate_payroll_report(report))
    print(payroll_system.generate_transaction_receipt())

    # Step 8: Export transaction history
    export_path = "c:\\Users\\NISHANTH\\Desktop\\ULTRON\\transaction_history.json"
    payroll_system.export_transaction_history_json(export_path)

    print("\n" + "="*80)
    print("DEMONSTRATION COMPLETE")
    print("="*80)

    # BONUS: Demonstrate error handling with insufficient funds
    print("\n\n" + "="*80)
    print("BONUS: TESTING ERROR HANDLING - INSUFFICIENT FUNDS SCENARIO")
    print("="*80)

    print("\n[CREATING NEW PAYROLL SYSTEM WITH INSUFFICIENT FUNDS]")
    insufficient_system = create_mock_dataset()
    insufficient_system.setup_manager_account(
        account_id="MGR-002",
        manager_name="John Doe",
        initial_balance=50000.00  # Less than required ~100,000
    )

    print(f"Manager Balance: ${insufficient_system.manager_account.balance:,.2f}")
    print(f"Required Payroll: ${insufficient_system.calculate_total_payroll():,.2f}")

    print("\n[ATTEMPTING TO EXECUTE PAYROLL WITH INSUFFICIENT FUNDS]")
    success, error_report = insufficient_system.execute_monthly_payroll()

    print("\n[ERROR REPORT]")
    print(f"Execution Success: {success}")
    print(f"Required Amount: ${error_report['required_amount']:,.2f}")
    print(f"Available Amount: ${error_report['available_amount']:,.2f}")
    print(f"Shortfall: ${error_report['shortfall']:,.2f}")
    print(f"Transactions Executed: {error_report['transactions_executed']}")
    print(f"Transactions Failed: {error_report['transactions_failed']}")
    print("\n✅ Error handling successful - Payroll frozen, no partial payments made.")
