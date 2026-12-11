# DepanneGo Backend (Django REST Framework + PostgreSQL)

Modular Monolith backend for the DepanneGo roadside assistance platform.

## Structure

- `config/` — Modular settings (`base.py`, `dev.py`, `prod.py`), URLs, ASGI/WSGI.
- `apps/` — Independent domain apps (`common`, `accounts`, `drivers`, `depanneurs`, `mechanics`, `administration`, `service_catalog`, `service_requests`, `tracking`, `messaging`, `notifications`, `reviews`).

## Setup (Phase 1)

1. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure `.env` (see `.env.example`) with your PostgreSQL credentials and `SECRET_KEY`.
4. Verify configuration:
   ```powershell
   python manage.py check
   ```
5. Run development server:
   ```powershell
   python manage.py runserver
   ```
   Health check endpoint: `GET http://127.0.0.1:8000/api/v1/health/`
