# Warehouse Management System - API

A Django REST Framework API for warehouse inventory management, pallet operations, occupancy history, authentication and role-based user administration.

## Live deployment

- API health check: https://ananyapal.pythonanywhere.com/api/health/
- Frontend: https://warehouse-management-dei.pages.dev/
- Frontend repository: https://github.com/ananyapal/warehouse-ui

The backend is hosted on PythonAnywhere with persistent SQLite storage and HTTPS access.

## Technology stack

Python 3.13.1, Django, Django REST Framework, SQLite and DRF token authentication.

## Local setup

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Activate on Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies and apply migrations:

```bash
pip install -r requirements.txt
python manage.py migrate --noinput
```

## Demo data

Configure the following environment variables with disposable local credentials:

- EVAL_ADMIN_USERNAME
- EVAL_ADMIN_PASSWORD
- EVAL_AUDITOR_USERNAME
- EVAL_AUDITOR_PASSWORD
- EVAL_TECHNICIAN_USERNAME
- EVAL_TECHNICIAN_PASSWORD

Initialize the database:

```bash
python manage.py seed_demo
```

The seed command initializes warehouse locations, sample pallets, shuttle information, seven-day occupancy history and demo accounts. It is idempotent and preserves existing warehouse data during repeated setup.

## Run the API

```bash
python manage.py runserver 127.0.0.1:8000 --noreload
```

Health endpoint: http://127.0.0.1:8000/api/health/

## Configuration

| Variable | Purpose |
|---|---|
| SQLITE_PATH | SQLite database file path |
| DJANGO_SECRET_KEY | Django secret key |
| DJANGO_DEBUG | Enable or disable debug mode |
| DJANGO_ALLOWED_HOSTS | Comma-separated allowed hostnames |
| CORS_ALLOWED_ORIGINS | Comma-separated permitted frontend origins |

The hosted backend uses a private secret key, disabled debug mode and explicitly configured hostnames and frontend origins.

## API endpoints

| Method | Endpoint | Access |
|---|---|---|
| GET | /api/health/ | Public |
| POST | /api/login/ | Public |
| POST | /api/logout/ | Authenticated |
| GET | /api/me/ | Authenticated |
| GET | /api/locations/ | All roles |
| GET | /api/shuttle/ | All roles |
| GET | /api/dashboard/ | Admin, auditor |
| POST | /api/load/ | Admin, technician |
| POST | /api/unload/ | Admin, technician |
| GET | /api/users/ | Admin |
| POST | /api/users/ | Admin |
| PATCH | /api/users/{id}/ | Admin |
| POST | /api/users/{id}/reset-password/ | Admin |

Authenticated requests use the following header:

```text
Authorization: Token <token>
```

Role-based permissions are enforced on the backend.

## Evaluation and testing

The `evaluation.json` file specifies additional setup commands, environment configuration and the readiness endpoint.

Authentication, authorization, account management and API health checks were manually verified. All three Playwright end-to-end integration tests passed locally.

Automated tests and additional project documentation are available in the [frontend repository](https://github.com/ananyapal/warehouse-ui).