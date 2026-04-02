# Finance Backend Documentation

This document provides complete backend documentation for the Finance Data Processing and Access Control project.

## 1. Project Overview

The system is a Django + Django REST Framework backend for a finance dashboard where users interact with financial records based on role.

Primary capabilities:
- Role-based access control with Viewer, Analyst, and Admin roles
- Financial records CRUD with filtering, search, ordering, and soft-delete
- Dashboard summary analytics (income, expenses, net, trends, category totals, recent activity)
- Token and session authentication
- Input validation, consistent error responses, and rate limiting
- PostgreSQL-first persistence with SQLite fallback for quick local runs

## 2. Tech Stack

- Python 3.14
- Django 6
- Django REST Framework
- django-filter
- PostgreSQL (primary)
- SQLite (optional fallback)

## 3. High-Level Architecture

Application structure:
- config: project settings and URL root
- finance/models.py: User and FinancialRecord models
- finance/serializers.py: API validation and serialization logic
- finance/permissions.py: role-based permission classes
- finance/views.py: ViewSets and summary API logic
- finance/urls.py: API route registration
- finance/exception_handlers.py: uniform error response envelope
- finance/tests.py: role, validation, filtering, auth, and summary tests

Data flow:
1. Request hits API route in finance/urls.py
2. Authentication + permission checks run
3. Serializer validates request data
4. ORM queries execute against configured DB
5. Response returns paginated data or analytics payload

## 4. Authentication

Base API URL:
- http://127.0.0.1:8000/api/

Supported methods:
- Token authentication
- Session authentication (browsable API)

### 4.1 Token Authentication

Endpoint:
- POST /api/auth/token/

Request body example:
{
  "username": "admin",
  "password": "AdminPass123!"
}

Success response example:
{
  "token": "<token_value>"
}

Use token header in protected requests:
- Authorization: Token <token_value>

### 4.2 Session Authentication

Session endpoints:
- GET /api/auth/session/login/
- POST /api/auth/session/logout/

### 4.3 Current User

Endpoint:
- GET /api/auth/me/

Returns currently authenticated user details.

## 5. Role-Based Access Control

Roles:
- viewer
- analyst
- admin

Permission matrix:

| Action | Viewer | Analyst | Admin |
|---|---|---|---|
| View dashboard summary | Yes | Yes | Yes |
| List/retrieve records | No | Yes | Yes |
| Create/update/delete records | No | No | Yes |
| Manage users | No | No | Yes |

Implementation notes:
- User management routes require admin role
- Financial records list/retrieve allow analyst or admin
- Financial records write operations require admin role
- Dashboard summary requires authentication and is available to all roles

## 6. Data Model

## 6.1 User Model

Custom user extends Django AbstractUser with:
- role: viewer | analyst | admin
- is_active (built-in)

## 6.2 FinancialRecord Model

Fields:
- amount (Decimal, must be > 0)
- record_type (income | expense)
- category
- date
- notes
- created_by (FK to User)
- created_at
- updated_at
- is_deleted (soft-delete flag)
- deleted_at

Soft-delete behavior:
- DELETE does not hard-remove row
- API default manager excludes deleted records
- all_objects manager includes deleted rows for auditing/debugging

## 7. API Reference

## 7.1 Users (Admin only)

- GET /api/users/
  - List users
- POST /api/users/
  - Create user
- GET /api/users/{id}/
  - Retrieve user
- PUT /api/users/{id}/
  - Full update user
- PATCH /api/users/{id}/
  - Partial update user
- DELETE /api/users/{id}/
  - Delete user

Sample create body:
{
  "username": "new_user",
  "email": "new@example.com",
  "password": "StrongPass123",
  "role": "viewer",
  "is_active": true
}

## 7.2 Financial Records

- GET /api/records/ (analyst, admin)
  - List records (paginated)
- POST /api/records/ (admin)
  - Create record
- GET /api/records/{id}/ (analyst, admin)
  - Retrieve record
- PUT /api/records/{id}/ (admin)
  - Full update
- PATCH /api/records/{id}/ (admin)
  - Partial update
- DELETE /api/records/{id}/ (admin)
  - Soft-delete record

Sample create body:
{
  "amount": "120.00",
  "record_type": "expense",
  "category": "Utilities",
  "date": "2026-03-07",
  "notes": "Electricity bill"
}

Filtering and query support on GET /api/records/:
- record_type=income|expense
- category=<exact>
- category__icontains=<partial>
- date=YYYY-MM-DD
- date__gte=YYYY-MM-DD
- date__lte=YYYY-MM-DD
- created_by=<user_id>
- search=<matches category or notes>
- ordering=date|-date|amount|-amount|created_at|-created_at

## 7.3 Dashboard Summary

Endpoint:
- GET /api/dashboard/summary/ (viewer, analyst, admin)

Optional query params:
- start_date=YYYY-MM-DD
- end_date=YYYY-MM-DD

Response includes:
- total_income
- total_expenses
- net_balance
- category_totals
- monthly_trends
- recent_activity (latest 5)

## 8. Validation Rules

Business validation examples:
- Amount must be positive (> 0)
- Category cannot be blank
- Notes max length: 1000 chars
- Date cannot be in the future
- New user creation requires password

Date filter validation:
- Invalid start_date/end_date format returns 400

## 9. Error Handling

All DRF errors are wrapped in a consistent JSON envelope:

{
  "error": {
    "code": "BAD_REQUEST|UNAUTHORIZED|FORBIDDEN|NOT_FOUND|METHOD_NOT_ALLOWED|THROTTLED|ERROR",
    "detail": {}
  }
}

Common status behavior:
- 400 for validation/input errors
- 401 for unauthenticated access (depending on auth flow)
- 403 for insufficient role/permissions
- 404 for unknown resource
- 429 for throttling

## 10. Pagination

Global pagination settings:
- PageNumberPagination
- PAGE_SIZE = 20

List response shape:
- count
- next
- previous
- results

## 11. Rate Limiting

Global throttles:
- Anonymous: 100 requests/minute
- Authenticated user: 300 requests/minute

## 12. Persistence and Environment

Database selection is controlled by DB_ENGINE in environment variables.

PostgreSQL (default):
- DB_ENGINE=postgresql
- POSTGRES_DB
- POSTGRES_USER
- POSTGRES_PASSWORD
- POSTGRES_HOST
- POSTGRES_PORT
- POSTGRES_CONN_MAX_AGE

SQLite fallback:
- DB_ENGINE=sqlite3

The app auto-loads variables from a local .env file when present.

## 13. Setup and Run

Install dependencies:
- d:/intern_task/.venv/Scripts/python.exe -m pip install -r requirements.txt

Apply migrations:
- d:/intern_task/.venv/Scripts/python.exe manage.py migrate

Create superuser:
- d:/intern_task/.venv/Scripts/python.exe manage.py createsuperuser

Run server:
- d:/intern_task/.venv/Scripts/python.exe manage.py runserver

## 14. Demo Data (Optional)

Seed command:
- d:/intern_task/.venv/Scripts/python.exe manage.py seed_data

Creates demo users and sample financial records.

## 15. Testing

Run all tests:
- d:/intern_task/.venv/Scripts/python.exe manage.py test

Test coverage areas include:
- Role permissions
- Record CRUD and soft-delete
- User management restrictions
- Dashboard summary aggregates/date filtering
- Search/filter/ordering
- Validation and authentication behavior
- Pagination response shape

## 16. Assumptions and Tradeoffs

- PostgreSQL is the primary runtime target for realistic persistence
- SQLite remains available for quick local testing
- Token auth is prioritized for lightweight API consumption
- Session auth is included for easy browsable API use
- API documentation is maintained as version-controlled markdown

## 17. Postman Collection (Generated)

Generated Postman files:
- postman/Finance_Backend_API.postman_collection.json
- postman/Finance_Backend_Local.postman_environment.json

Import steps:
1. Open Postman.
2. Click Import.
3. Import both JSON files from the postman folder.
4. Select environment: Finance Backend Local.

How to use:
1. Run Auth -> Get Token.
2. The test script stores the token into auth_token automatically.
3. Run any protected endpoint (Users, Financial Records, Dashboard).

Collection variables included:
- base_url (default: http://127.0.0.1:8000)
- auth_token
- username
- password
- user_id
- record_id
