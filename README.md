# Finance Data Processing and Access Control Backend

A Django + Django REST Framework backend for a finance dashboard system with:

- Role-based access control (Viewer, Analyst, Admin)
- Financial records CRUD with filtering/search/sorting
- Dashboard summary APIs for aggregates and trends
- Input validation and consistent HTTP error handling
- PostgreSQL persistence for local development

## Tech Stack

- Python 3.14
- Django 6
- Django REST Framework
- django-filter
- PostgreSQL

## Role Model

- Viewer
  - Can access dashboard summary
  - Cannot access records CRUD
  - Cannot manage users
- Analyst
  - Can read financial records
  - Can access dashboard summary
  - Cannot create/update/delete records
  - Cannot manage users
- Admin
  - Full access to users and records
  - Can access dashboard summary

## Data Model

### User

- `username`
- `email`
- `password`
- `role` (`viewer`, `analyst`, `admin`)
- `is_active`

### FinancialRecord

- `amount` (decimal, > 0)
- `record_type` (`income` or `expense`)
- `category`
- `date`
- `notes`
- `created_by` (FK to user)
- `created_at`, `updated_at`

## Setup

1. Create and activate a virtual environment
2. Install dependencies
3. Create a local .env file from .env.example and set PostgreSQL credentials
4. Ensure PostgreSQL role/database exist
5. Run migrations
6. Create an admin user
7. Start the server

### Windows PowerShell

```powershell
Set-Location d:\intern_task
d:/intern_task/.venv/Scripts/python.exe -m pip install -r requirements.txt

# Create local env file once (Django now auto-loads .env)
Copy-Item .env.example .env -Force

# Edit .env and set POSTGRES_PASSWORD (default is finance_pass)
# If needed, open quickly in VS Code:
code .env

# PostgreSQL one-time bootstrap (Windows default install path)
# This will prompt for the postgres superuser password
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h 127.0.0.1 -U postgres -d postgres -c "CREATE ROLE finance_user WITH LOGIN PASSWORD 'finance_pass';"
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h 127.0.0.1 -U postgres -d postgres -c "CREATE DATABASE finance_dashboard OWNER finance_user;"
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h 127.0.0.1 -U postgres -d postgres -c "ALTER ROLE finance_user CREATEDB;"

d:/intern_task/.venv/Scripts/python.exe manage.py makemigrations
d:/intern_task/.venv/Scripts/python.exe manage.py migrate
d:/intern_task/.venv/Scripts/python.exe manage.py createsuperuser
d:/intern_task/.venv/Scripts/python.exe manage.py runserver
```

### PostgreSQL Connection Settings

The app uses PostgreSQL by default and reads these environment variables:

It auto-loads values from a local .env file if present.

- `DB_ENGINE` (use `postgresql`)
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`

Optional fallback for quick local testing:

- Set `DB_ENGINE=sqlite3` to use SQLite instead.

Base URL: `http://127.0.0.1:8000`

## API Overview

### Authentication

- `POST /api/auth/token/`
  - Body: `{"username": "...", "password": "..."}`
  - Returns token for Token Authentication
- `GET /api/auth/session/login/` and `POST /api/auth/session/logout/`
  - Session auth endpoints for the browsable API login/logout flow
- `GET /api/auth/me/`
  - Returns currently authenticated user

Use header:

`Authorization: Token <your_token>`

### API Documentation

- This `README.md` includes setup, auth, endpoint list, filters, and behavior notes.
- See `API_DOCUMENTATION.md` for endpoint-focused reference docs.
- Generated Postman files are available in `postman/Finance_Backend_API.postman_collection.json` and `postman/Finance_Backend_Local.postman_environment.json`.

### Users (Admin only)

- `GET /api/users/`
- `POST /api/users/`
- `GET /api/users/{id}/`
- `PUT /api/users/{id}/`
- `PATCH /api/users/{id}/`
- `DELETE /api/users/{id}/`

### Financial Records

- `GET /api/records/` (Analyst, Admin)
- `GET /api/records/{id}/` (Analyst, Admin)
- `POST /api/records/` (Admin)
- `PUT /api/records/{id}/` (Admin)
- `PATCH /api/records/{id}/` (Admin)
- `DELETE /api/records/{id}/` (Admin)

Filtering examples:

- `GET /api/records/?record_type=income`
- `GET /api/records/?category__icontains=food`
- `GET /api/records/?date__gte=2026-01-01&date__lte=2026-03-31`
- `GET /api/records/?ordering=-date`
- `GET /api/records/?search=salary`

### Dashboard Summary

- `GET /api/dashboard/summary/` (Viewer, Analyst, Admin)

Optional date window:

- `GET /api/dashboard/summary/?start_date=2026-01-01&end_date=2026-03-31`

Response includes:

- total income
- total expenses
- net balance
- category-wise totals
- monthly trends
- recent activity (latest 5 records)

## Assignment Requirement Mapping

1. User and Role Management
  - Implemented with custom `User` model (`role`, `is_active`) and Admin-only user CRUD API.
  - Roles supported: `viewer`, `analyst`, `admin`.
  - Role restrictions are enforced by dedicated permission classes.

2. Financial Records Management
  - Implemented with `FinancialRecord` model and full records API.
  - Supports create/read/update/delete behavior (delete is soft-delete).
  - Supports filtering by type, category, date range, plus search and ordering.

3. Dashboard Summary APIs
  - Implemented at `GET /api/dashboard/summary/`.
  - Returns totals for income/expenses, net balance, category aggregates, monthly trends, and recent activity.
  - Supports optional date-window query params (`start_date`, `end_date`).

4. Access Control Logic
  - Viewer: summary access only.
  - Analyst: read-only access to records + summary.
  - Admin: full user and record management + summary.
  - Access control is enforced server-side in view permission checks.

5. Validation and Error Handling
  - Serializer validation for business rules (positive amount, non-empty category, date rules, notes length).
  - Consistent exception response envelope from custom DRF exception handler.
  - Appropriate HTTP status codes for auth, permission, validation, and not-found conditions.

6. Data Persistence
  - Primary: PostgreSQL via environment variables.
  - Fallback: SQLite (`DB_ENGINE=sqlite3`) for quick local testing and evaluation.

## Validation and Error Handling

- Required fields enforced via serializers
- Amount must be positive
- Category cannot be blank
- Notes max length: 1000 chars
- Date cannot be in the future
- Invalid date filter formats return `400 Bad Request`
- Unauthorized or insufficient-role access returns `401` or `403`

## Tests

Run tests with:

```powershell
d:/intern_task/.venv/Scripts/python.exe manage.py test
```

The suite covers:

- Role-based permissions for viewer/analyst/admin
- Record CRUD restrictions
- User management restrictions
- Summary endpoint aggregates
- Record filtering behavior

## Optional Enhancements Included

- Authentication with both token and session support
- Pagination for list endpoints (global DRF pagination, page size 20)
- Search and ordering support on records listing
- Soft-delete behavior for financial records
- API rate limiting for anonymous and authenticated users
- Unit/integration-style API tests using DRF APITestCase
- API documentation in project docs (`README.md` + `API_DOCUMENTATION.md`)

## Assumptions and Tradeoffs

- PostgreSQL is the primary database for realistic relational modeling
- SQLite fallback is kept available via `DB_ENGINE=sqlite3` for quick local testing
- Token auth is used as a lightweight auth mechanism
- Viewer role is restricted to summary/dashboard data only
- API documentation is maintained as version-controlled markdown docs
