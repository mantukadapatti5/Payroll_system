/**
 * Payroll Distribution System (Node.js Version)
 * A hierarchical payroll management system for automated monthly salary distribution.
 * 
 * System Architecture:
 * - Owner/CEO: Top-level oversight
 * - Manager: Central "Holding Account" that funds payroll
 * - Employees: 20 individuals with fixed monthly salaries
 * 
 * Author: Financial Software Architect
 * Version: 1.0.0
 * 
 * Usage: node payroll_system.js
 */

// ============================================================================
// PART 1: DATA STRUCTURES AND CLASSES
// ============================================================================

/**
 * Employee class representing an individual employee
 */
class Employee {
    constructor(employeeId, name, role, fixedMonthlySalary) {
        this.employeeId = employeeId;
        this.name = name;
        this.role = role;
        this.fixedMonthlySalary = fixedMonthlySalary;
        this.accountBalance = 0.0;
    }

    toString() {
        return `Employee(ID: ${this.employeeId}, Name: ${this.name}, Role: ${this.role}, Salary: $${this.fixedMonthlySalary.toLocaleString('en-US', { minimumFractionDigits: 2 })})`;
    }
}

/**
 * ManagerAccount class for the central holding account
 */
class ManagerAccount {
    constructor(accountId, managerName, balance) {
        this.accountId = accountId;
        this.managerName = managerName;
        this.balance = balance;
        this.totalPayrollRequirement = 0.0;
    }

    toString() {
        return `ManagerAccount(ID: ${this.accountId}, Manager: ${this.managerName}, Balance: $${this.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })})`;
    }
}

/**
 * TransactionRecord class for logging individual transactions
 */
class TransactionRecord {
    constructor(transactionId, employeeId, employeeName, amount, timestamp, status, errorMessage = null) {
        this.transactionId = transactionId;
        this.employeeId = employeeId;
        this.employeeName = employeeName;
        this.amount = amount;
        this.timestamp = timestamp;
        this.status = status;
        this.errorMessage = errorMessage;
    }
}

/**
 * PayrollDistributionSystem - Main class for all payroll operations
 */
class PayrollDistributionSystem {
    constructor(ownerName = "CEO/Owner") {
        this.ownerName = ownerName;
        this.employees = [];
        this.managerAccount = null;
        this.transactionHistory = [];
        this.transactionCounter = 0;
    }

    // ========================================================================
    // PART 2: DATA MANAGEMENT FUNCTIONS
    // ========================================================================

    /**
     * Add a new employee to the system
     */
    addEmployee(employeeId, name, role, fixedMonthlySalary) {
        // Validation
        if (this.employees.some(emp => emp.employeeId === employeeId)) {
            throw new Error(`Employee ID '${employeeId}' already exists.`);
        }
        if (fixedMonthlySalary < 0) {
            throw new Error("Fixed monthly salary cannot be negative.");
        }

        const employee = new Employee(employeeId, name, role, fixedMonthlySalary);
        this.employees.push(employee);
        return employee;
    }

    /**
     * Initialize the Manager's central holding account
     */
    setupManagerAccount(accountId, managerName, initialBalance) {
        if (initialBalance < 0) {
            throw new Error("Initial balance cannot be negative.");
        }

        this.managerAccount = new ManagerAccount(accountId, managerName, initialBalance);
        return this.managerAccount;
    }

    /**
     * Retrieve an employee record by ID
     */
    getEmployeeById(employeeId) {
        return this.employees.find(emp => emp.employeeId === employeeId) || null;
    }

    // ========================================================================
    // PART 3: PAYROLL CALCULATION FUNCTION (The Ledger)
    // ========================================================================

    /**
     * Calculate the total monthly payroll requirement
     */
    calculateTotalPayroll() {
        const total = this.employees.reduce((sum, emp) => sum + emp.fixedMonthlySalary, 0);
        if (this.managerAccount) {
            this.managerAccount.totalPayrollRequirement = total;
        }
        return total;
    }

    /**
     * Generate a detailed breakdown of payroll by salary level
     */
    getPayrollBreakdown() {
        const breakdown = {};
        for (const emp of this.employees) {
            const salaryKey = `$${emp.fixedMonthlySalary.toLocaleString('en-US', { minimumFractionDigits: 2 })}`;
            if (!breakdown[salaryKey]) {
                breakdown[salaryKey] = { count: 0, employees: [] };
            }
            breakdown[salaryKey].count++;
            breakdown[salaryKey].employees.push(emp.name);
        }
        return breakdown;
    }

    // ========================================================================
    // PART 4: DISTRIBUTION ENGINE (The Core)
    // ========================================================================

    /**
     * Generate a unique transaction ID
     */
    _generateTransactionId() {
        this.transactionCounter++;
        const timestamp = new Date().toISOString().replace(/[:-]/g, '').split('.')[0];
        return `TXN-${timestamp}-${String(this.transactionCounter).padStart(5, '0')}`;
    }

    /**
     * Record a transaction in the transaction history
     */
    _recordTransaction(employeeId, employeeName, amount, status, errorMessage = null) {
        const record = new TransactionRecord(
            this._generateTransactionId(),
            employeeId,
            employeeName,
            amount,
            new Date().toISOString(),
            status,
            errorMessage
        );
        this.transactionHistory.push(record);
        return record;
    }

    /**
     * MAIN DISTRIBUTION ENGINE - Execute the monthly payroll distribution
     */
    executeMonthlyPayroll() {
        // Pre-execution validations
        if (!this.managerAccount) {
            throw new Error("Manager account not initialized. Call setupManagerAccount() first.");
        }
        if (this.employees.length === 0) {
            throw new Error("No employees in the system. Add employees before executing payroll.");
        }

        // Calculate total payroll requirement
        const totalPayroll = this.calculateTotalPayroll();
        const currentBalance = this.managerAccount.balance;

        // ====================================================================
        // CRITICAL CHECK: Insufficient Funds
        // ====================================================================
        if (currentBalance < totalPayroll) {
            const alertMessage = `
⚠️  CRITICAL: INSUFFICIENT PAYROLL FUNDS
   Required: $${totalPayroll.toLocaleString('en-US', { minimumFractionDigits: 2 })}
   Available: $${currentBalance.toLocaleString('en-US', { minimumFractionDigits: 2 })}
   Shortfall: $${(totalPayroll - currentBalance).toLocaleString('en-US', { minimumFractionDigits: 2 })}
   STATUS: PAYROLL FROZEN - NO TRANSACTIONS EXECUTED`;
            console.log(alertMessage);

            // Record failed transactions for all employees
            for (const emp of this.employees) {
                this._recordTransaction(
                    emp.employeeId,
                    emp.name,
                    emp.fixedMonthlySalary,
                    "failed",
                    "Manager account has insufficient funds"
                );
            }

            return {
                success: false,
                reason: "Insufficient Funds",
                requiredAmount: totalPayroll,
                availableAmount: currentBalance,
                shortfall: totalPayroll - currentBalance,
                transactionsExecuted: 0,
                transactionsFailed: this.employees.length,
                managerBalanceBefore: currentBalance,
                managerBalanceAfter: currentBalance
            };
        }

        // ====================================================================
        // PAYROLL EXECUTION: Loop through employees and distribute salaries
        // ====================================================================
        let successfulTransfers = 0;
        let failedTransfers = 0;
        let transferredAmount = 0.0;

        for (const emp of this.employees) {
            try {
                // Deduct from manager's account
                this.managerAccount.balance -= emp.fixedMonthlySalary;

                // Credit to employee's account
                emp.accountBalance += emp.fixedMonthlySalary;

                // Record successful transaction
                this._recordTransaction(
                    emp.employeeId,
                    emp.name,
                    emp.fixedMonthlySalary,
                    "success"
                );

                successfulTransfers++;
                transferredAmount += emp.fixedMonthlySalary;

            } catch (error) {
                // Record failed transaction
                this._recordTransaction(
                    emp.employeeId,
                    emp.name,
                    emp.fixedMonthlySalary,
                    "failed",
                    error.message
                );
                failedTransfers++;
                // Restore manager's balance for this failed transaction
                this.managerAccount.balance += emp.fixedMonthlySalary;
            }
        }

        // ====================================================================
        // GENERATE COMPLETION REPORT
        // ====================================================================
        return {
            success: true,
            executionTimestamp: new Date().toISOString(),
            payrollPeriod: new Date().toLocaleString('en-US', { month: 'long', year: 'numeric' }),
            totalPayrollDistributed: transferredAmount,
            transactionsExecuted: successfulTransfers,
            transactionsFailed: failedTransfers,
            managerBalanceBefore: currentBalance,
            managerBalanceAfter: this.managerAccount.balance,
            totalEmployees: this.employees.length
        };
    }

    // ========================================================================
    // PART 5: REPORTING AND LOGGING
    // ========================================================================

    /**
     * Generate a detailed receipt of recent transactions
     */
    generateTransactionReceipt() {
        if (this.transactionHistory.length === 0) {
            return "No transactions recorded yet.";
        }

        let receipt = "\n" + "=".repeat(80) + "\n";
        receipt += "PAYROLL DISTRIBUTION RECEIPT\n";
        receipt += "=".repeat(80) + "\n\n";

        receipt += `Total Transactions Recorded: ${this.transactionHistory.length}\n`;
        receipt += `Timestamp: ${new Date().toISOString()}\n\n`;

        receipt += `${"Transaction ID".padEnd(25)} ${"Employee".padEnd(20)} ${"Amount".padEnd(15)} ${"Status".padEnd(10)}\n`;
        receipt += "-".repeat(80) + "\n";

        // Show last 20 transactions
        const recentTxns = this.transactionHistory.slice(-20);
        for (const txn of recentTxns) {
            const amountStr = `$${txn.amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}`.padStart(13);
            receipt += `${txn.transactionId.padEnd(25)} ${txn.employeeName.padEnd(20)} ${amountStr}  ${txn.status.padEnd(10)}\n`;
            if (txn.errorMessage) {
                receipt += `${"ERROR:".padEnd(25)} ${txn.errorMessage}\n`;
            }
        }

        receipt += "=".repeat(80) + "\n";
        return receipt;
    }

    /**
     * Generate a comprehensive payroll report for CEO and Manager
     */
    generatePayrollReport(lastExecutionReport = null) {
        let report = "\n" + "=".repeat(80) + "\n";
        report += "MONTHLY PAYROLL REPORT\n";
        report += `Organization: ${this.ownerName}\n`;
        report += `Manager: ${this.managerAccount ? this.managerAccount.managerName : 'N/A'}\n`;
        report += "=".repeat(80) + "\n\n";

        // Employee Summary
        report += "EMPLOYEE SUMMARY:\n";
        report += "-".repeat(80) + "\n";
        report += `Total Employees: ${this.employees.length}\n`;
        report += `Total Monthly Payroll Requirement: $${this.calculateTotalPayroll().toLocaleString('en-US', { minimumFractionDigits: 2 })}\n\n`;

        // Payroll Breakdown
        report += "PAYROLL BREAKDOWN BY SALARY LEVEL:\n";
        const breakdown = this.getPayrollBreakdown();
        const sortedSalaries = Object.keys(breakdown).sort();
        for (const salaryLevel of sortedSalaries) {
            const data = breakdown[salaryLevel];
            report += `  ${salaryLevel}: ${data.count} employee(s)\n`;
        }

        report += "\n";

        // Manager Account Status
        if (this.managerAccount) {
            report += "MANAGER'S HOLDING ACCOUNT:\n";
            report += "-".repeat(80) + "\n";
            report += `Account ID: ${this.managerAccount.accountId}\n`;
            report += `Current Balance: $${this.managerAccount.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
            report += `Total Payroll Requirement: $${this.managerAccount.totalPayrollRequirement.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
            const remaining = this.managerAccount.balance - this.managerAccount.totalPayrollRequirement;
            report += `Remaining After Payroll: $${remaining.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n\n`;
        }

        // Execution Report
        if (lastExecutionReport) {
            report += "LAST EXECUTION REPORT:\n";
            report += "-".repeat(80) + "\n";
            if (lastExecutionReport.success) {
                report += `Status: ✅ SUCCESS\n`;
                report += `Payroll Period: ${lastExecutionReport.payrollPeriod}\n`;
                report += `Total Distributed: $${lastExecutionReport.totalPayrollDistributed.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
                report += `Successful Transfers: ${lastExecutionReport.transactionsExecuted}\n`;
                report += `Failed Transfers: ${lastExecutionReport.transactionsFailed}\n`;
                report += `Manager Balance Before: $${lastExecutionReport.managerBalanceBefore.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
                report += `Manager Balance After: $${lastExecutionReport.managerBalanceAfter.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
            } else {
                report += `Status: ❌ FAILED\n`;
                report += `Reason: ${lastExecutionReport.reason}\n`;
                report += `Required Amount: $${lastExecutionReport.requiredAmount.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
                report += `Available Amount: $${lastExecutionReport.availableAmount.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
                report += `Shortfall: $${lastExecutionReport.shortfall.toLocaleString('en-US', { minimumFractionDigits: 2 })}\n`;
            }
        }

        report += "\n" + "=".repeat(80) + "\n";
        return report;
    }

    /**
     * Display all employees in the system
     */
    displayAllEmployees() {
        let display = "\n" + "=".repeat(100) + "\n";
        display += "EMPLOYEE DIRECTORY\n";
        display += "=".repeat(100) + "\n";
        display += `${"ID".padEnd(8)} ${"Name".padEnd(25)} ${"Role".padEnd(25)} ${"Monthly Salary".padEnd(20)} ${"Account Balance".padEnd(20)}\n`;
        display += "-".repeat(100) + "\n";

        for (const emp of this.employees) {
            const salary = `$${emp.fixedMonthlySalary.toLocaleString('en-US', { minimumFractionDigits: 2 })}`.padStart(17);
            const balance = `$${emp.accountBalance.toLocaleString('en-US', { minimumFractionDigits: 2 })}`.padStart(18);
            display += `${emp.employeeId.padEnd(8)} ${emp.name.padEnd(25)} ${emp.role.padEnd(25)} ${salary}  ${balance}\n`;
        }

        display += "=".repeat(100) + "\n";
        return display;
    }

    /**
     * Export transaction history to JSON
     */
    exportTransactionHistoryJson(filepath) {
        const fs = require('fs');
        const historyData = this.transactionHistory.map(txn => ({
            transactionId: txn.transactionId,
            employeeId: txn.employeeId,
            employeeName: txn.employeeName,
            amount: txn.amount,
            timestamp: txn.timestamp,
            status: txn.status,
            errorMessage: txn.errorMessage
        }));

        fs.writeFileSync(filepath, JSON.stringify(historyData, null, 2));
        console.log(`✅ Transaction history exported to: ${filepath}`);
    }
}

// ============================================================================
// PART 6: MOCK DATA CREATION
// ============================================================================

function createMockDataset() {
    const system = new PayrollDistributionSystem("ULTRON Corporation");

    // Setup Manager Account
    system.setupManagerAccount(
        "MGR-001",
        "Sarah Johnson",
        95000.00
    );

    // Create 20 employees with varying salary packages
    const mockEmployees = [
        ["EMP-001", "Alice Chen", "Senior Software Engineer", 5500.00],
        ["EMP-002", "Bob Martinez", "Senior Software Engineer", 5500.00],
        ["EMP-003", "Carol Williams", "Product Manager", 6000.00],
        ["EMP-004", "David Kim", "Product Manager", 6000.00],
        ["EMP-005", "Emma Davis", "Junior Developer", 4000.00],
        ["EMP-006", "Frank Johnson", "Junior Developer", 4000.00],
        ["EMP-007", "Grace Lee", "Data Scientist", 5200.00],
        ["EMP-008", "Henry Brown", "Data Scientist", 5200.00],
        ["EMP-009", "Iris Thompson", "DevOps Engineer", 5800.00],
        ["EMP-010", "Jack Wilson", "DevOps Engineer", 5800.00],
        ["EMP-011", "Karen White", "UI/UX Designer", 4500.00],
        ["EMP-012", "Leo Rodriguez", "UI/UX Designer", 4500.00],
        ["EMP-013", "Mia Garcia", "Business Analyst", 4200.00],
        ["EMP-014", "Nathan Taylor", "QA Engineer", 4300.00],
        ["EMP-015", "Olivia Anderson", "QA Engineer", 4300.00],
        ["EMP-016", "Paul Jackson", "HR Specialist", 3800.00],
        ["EMP-017", "Quinn Martinez", "Finance Analyst", 4100.00],
        ["EMP-018", "Rachel Green", "Marketing Manager", 5000.00],
        ["EMP-019", "Samuel Lee", "Sales Executive", 4800.00],
        ["EMP-020", "Tina Clark", "Operations Manager", 5500.00],
    ];

    for (const [empId, name, role, salary] of mockEmployees) {
        system.addEmployee(empId, name, role, salary);
    }

    return system;
}

// ============================================================================
// MAIN EXECUTION
// ============================================================================

if (require.main === module) {
    console.log("\n" + "=".repeat(80));
    console.log("PAYROLL DISTRIBUTION SYSTEM - DEMONSTRATION");
    console.log("=".repeat(80));

    // Step 1: Initialize system with mock data
    console.log("\n[STEP 1] Initializing Payroll System with Mock Data...");
    const payrollSystem = createMockDataset();

    // Step 2: Display employee directory
    console.log(payrollSystem.displayAllEmployees());

    // Step 3: Calculate total payroll
    console.log("\n[STEP 2] Calculating Total Monthly Payroll Requirement...");
    const totalPayroll = payrollSystem.calculateTotalPayroll();
    console.log(`✅ Total Monthly Payroll Required: $${totalPayroll.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);

    // Step 4: Display payroll breakdown
    console.log("\n[STEP 3] Payroll Breakdown by Salary Level:");
    const breakdown = payrollSystem.getPayrollBreakdown();
    const sortedSalaries = Object.keys(breakdown).sort();
    for (const salaryLevel of sortedSalaries) {
        const data = breakdown[salaryLevel];
        console.log(`  ${salaryLevel}: ${data.count} employee(s) - ${data.employees.join(', ')}`);
    }

    // Step 5: Show manager account status
    console.log("\n[STEP 4] Manager's Holding Account Status:");
    console.log(`  Account ID: ${payrollSystem.managerAccount.accountId}`);
    console.log(`  Manager: ${payrollSystem.managerAccount.managerName}`);
    console.log(`  Current Balance: $${payrollSystem.managerAccount.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    console.log(`  Required for Payroll: $${totalPayroll.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    const surplus = payrollSystem.managerAccount.balance - totalPayroll;
    console.log(`  Surplus/Shortfall: $${surplus.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);

    // Step 6: EXECUTE PAYROLL
    console.log("\n[STEP 5] EXECUTING MONTHLY PAYROLL...");
    console.log("-".repeat(80));
    const success = payrollSystem.executeMonthlyPayroll();

    if (success.success) {
        console.log("\n✅ PAYROLL EXECUTION SUCCESSFUL!");
        console.log(`   Total Distributed: $${success.totalPayrollDistributed.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
        console.log(`   Successful Transfers: ${success.transactionsExecuted}/${payrollSystem.employees.length}`);
        console.log(`   Manager Balance After: $${success.managerBalanceAfter.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    } else {
        console.log("\n❌ PAYROLL EXECUTION FAILED!");
        console.log(`   Reason: ${success.reason}`);
        console.log(`   Required: $${success.requiredAmount.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
        console.log(`   Available: $${success.availableAmount.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
        console.log(`   Shortfall: $${success.shortfall.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    }

    // Step 7: Generate comprehensive reports
    console.log(payrollSystem.generatePayrollReport(success));
    console.log(payrollSystem.generateTransactionReceipt());

    // Step 8: Export transaction history
    const exportPath = "c:\\Users\\NISHANTH\\Desktop\\ULTRON\\transaction_history.json";
    try {
        payrollSystem.exportTransactionHistoryJson(exportPath);
    } catch (err) {
        console.log(`Note: Could not export to ${exportPath}. Make sure the directory exists.`);
    }

    console.log("\n" + "=".repeat(80));
    console.log("DEMONSTRATION COMPLETE");
    console.log("=".repeat(80));

    // BONUS: Demonstrate error handling with insufficient funds
    console.log("\n\n" + "=".repeat(80));
    console.log("BONUS: TESTING ERROR HANDLING - INSUFFICIENT FUNDS SCENARIO");
    console.log("=".repeat(80));

    console.log("\n[CREATING NEW PAYROLL SYSTEM WITH INSUFFICIENT FUNDS]");
    const insufficientSystem = createMockDataset();
    insufficientSystem.setupManagerAccount(
        "MGR-002",
        "John Doe",
        50000.00  // Less than required ~100,000
    );

    console.log(`Manager Balance: $${insufficientSystem.managerAccount.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    console.log(`Required Payroll: $${insufficientSystem.calculateTotalPayroll().toLocaleString('en-US', { minimumFractionDigits: 2 })}`);

    console.log("\n[ATTEMPTING TO EXECUTE PAYROLL WITH INSUFFICIENT FUNDS]");
    const errorReport = insufficientSystem.executeMonthlyPayroll();

    console.log("\n[ERROR REPORT]");
    console.log(`Execution Success: ${errorReport.success}`);
    console.log(`Required Amount: $${errorReport.requiredAmount.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    console.log(`Available Amount: $${errorReport.availableAmount.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    console.log(`Shortfall: $${errorReport.shortfall.toLocaleString('en-US', { minimumFractionDigits: 2 })}`);
    console.log(`Transactions Executed: ${errorReport.transactionsExecuted}`);
    console.log(`Transactions Failed: ${errorReport.transactionsFailed}`);
    console.log("\n✅ Error handling successful - Payroll frozen, no partial payments made.");
}

module.exports = { PayrollDistributionSystem, Employee, ManagerAccount, TransactionRecord };
