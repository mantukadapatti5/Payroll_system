from payroll_system import PayrollDistributionSystem

# Initialize the system
payroll_system = PayrollDistributionSystem("ULTRON Corporation")

# Prepare manager account
payroll_system.setupManagerAccount("MGR-100", "Payroll Manager", 100000.0)

# Add employees
payroll_system.addEmployee("EMP-001", "Alice Johnson", "Payroll Specialist", 8000.0)
payroll_system.addEmployee("EMP-002", "John Doe", "HR Coordinator", 6500.0)
payroll_system.addEmployee("EMP-003", "Priya Kumar", "Benefits Analyst", 7200.0)

# Run payroll
success_report = payroll_system.executeMonthlyPayroll()
print(payroll_system.generatePayrollReport(success_report))
