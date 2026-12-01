# Warehouse Management System - API

A Django REST Framework API for warehouse inventory management, occupancy history, authentication and role-based user administration.

## Technology stack

- Python 3.13
- Django
- Django REST Framework
- SQLite
- DRF token authentication

Local development was performed using Python 3.13.1.

## Local setup

Create and activate a Python virtual environment.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies and apply migrations:

```bash
pip install -r requirements.txt
python manage.py migrate --noinput
```

## Demo data

Provide the following environment variables with disposable local credentials:

- EVAL_ADMIN_USERNAME
- EVAL_ADMIN_PASSWORD
- EVAL_AUDITOR_USERNAME
- EVAL_AUDITOR_PASSWORD
- EVAL_TECHNICIAN_USERNAME
- EVAL_TECHNICIAN_PASSWORD

Run:

```bash
python manage.py seed_demo
```

The seed command prepares warehouse locations, sample pallets, shuttle information, occupancy history and demo accounts.

Existing warehouse data is retained during normal repeated setup.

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

Production deployments should use a secure secret key, disabled debug mode and explicitly configured hostnames and origins.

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

## Evaluation

The `evaluation.json` file specifies additional setup commands, environment configuration and the readiness endpoint.

Manual API verification was performed for authentication, authorization, account management and health checks. Browser-based integration tests are maintained in the frontend repository.

Frontend repository and hosted API links will be added before submission.