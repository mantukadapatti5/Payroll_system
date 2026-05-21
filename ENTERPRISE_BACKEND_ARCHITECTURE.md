# Enterprise Backend Architecture for Secure Corporate HR and Payroll

This document defines a production-grade backend architecture for a Corporate HR and Automated Payroll Distribution System.

## Technology Stack
- Framework: Django + Django REST Framework
- Database: PostgreSQL
- Authentication: JWT
- Encryption: Fernet (AES-256 symmetric encryption)
- Cloud Storage: Amazon S3 / Google Cloud Storage for profile photos
- Banking Gateway: Pluggable payout adapter (RazorpayX / Cashfree)

## Core Entities

### Users Table
- `id`: UUID primary key
- `username`: unique
- `email`
- `password_hash`
- `role`: `CEO`, `MANAGER`, `EMPLOYEE`
- `is_active`
- `created_at`, `updated_at`
- RBAC flags defined in application logic

### Employees Table
- `id`: UUID primary key
- `employee_code`: unique employee ID
- `name`
- `phone`
- `email`
- `encrypted_account_number`
- `encrypted_pan_number`
- `profile_photo_url`
- `monthly_salary`
- `is_active`
- `created_at`, `updated_at`

### ManagerAccount Table
- `id`: UUID primary key
- `ledger_name`
- `balance`
- `last_funded_at`
- `created_at`, `updated_at`

### TransactionLedger Table
- `id`: UUID primary key
- `transaction_id`: unique audit identifier
- `employee_id` (foreign key)
- `employee_code`
- `amount_paid`
- `status`: `SUCCESS`, `FAILED`
- `reason`
- `executed_at`
- append-only, no delete

## Security Requirements
- Encrypt `account_number` and `pan_number` before database persistence
- Decrypt only inside backend service context, not in raw SQL
- Issue JWT access tokens on login with short expiration
- Protect every API route with role-based permission checks
- Use HTTPS in production for all endpoints
- Store encryption key in secure vault / environment variable

## File Upload Architecture
- Frontend uploads employee photo using multipart form data to `POST /api/employees`
- Backend streams file to S3/GCS through a storage service layer
- Database stores only the secure `profile_photo_url`

## API Endpoints
- `POST /api/auth/login` -> JWT token for `CEO` and `MANAGER`
- `POST /api/employees` -> Manager-only route; accepts file upload and employee profile fields
- `GET /api/payroll/total` -> Returns total required payroll for active employees
- `POST /api/payroll/execute` -> Transaction-isolated payroll execution with full rollback

## Banking Integration
- Create an abstraction layer: `PayoutGatewayInterface`
- Implement a mock gateway for simulation
- In production, implement `RazorpayXPayoutDriver` or `CashfreePayoutDriver`
- Keep external banking calls outside the transaction scope until payout intent is verified

## Deployment Notes
- Use Docker with separate services for Django app and PostgreSQL
- Use environment variables for DB credentials, JWT secret, encryption key, S3 credentials
- Enable DB connection pooling and migrations
- Use Django admin for CEO / corporate reporting
- Use Celery for async payout and audit processing if real bank transfers are needed
