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

## Admin Dashboard & Platform Management API (Phase 7)

All `/api/v1/admin/` endpoints require `Authorization: Bearer <access_token>` for an authenticated, active user with `role=ADMIN` (checked via `IsStrictAdmin`).

### Dashboard
- `GET /api/v1/admin/dashboard/stats/`
  - Returns aggregated counts for `users`, `providers`, `service_requests`, `reviews`, `messaging`, and `notifications`.
- `GET /api/v1/admin/dashboard/activity/`
  - Query params: `period` (`day` | `week` | `month` | `year`, default `day`), `date_from` (`YYYY-MM-DD`), `date_to` (`YYYY-MM-DD`).
  - Returns time-bucketed series (`requests_created`, `requests_completed`, `new_users`, `new_reviews`) and `revenue` (`{"available": false, "reason": "..."}`).

### User Management
- `GET /api/v1/admin/users/` — Paginated list (`search`, `role`, `is_active`, newest first).
- `GET /api/v1/admin/users/{id}/` — Safe user details + associated profile summary.
- `PATCH /api/v1/admin/users/{id}/status/` — Body: `{"is_active": true|false, "reason": "..."}`. Self-deactivation and role escalation are blocked.

### Professional Management
- `GET /api/v1/admin/professionals/` — Paginated list (`provider_type`, `approval_status`, `is_active`, `search`).
- `GET /api/v1/admin/professionals/pending/` — Pending professionals list.
- `GET /api/v1/admin/professionals/{id}/` — Professional profile details.
- `POST /api/v1/admin/professionals/{id}/approve/` — Approves active professional (inactive users rejected with HTTP 400).
- `POST /api/v1/admin/professionals/{id}/reject/` — Rejects professional.
- `POST /api/v1/admin/professionals/{id}/suspend/` — Suspends professional.

### Service Request Management
- `GET /api/v1/admin/requests/` — Paginated list (`status`, `provider_type`, `request_mode`, `date_from`, `date_to`, `driver`, `provider`, `reference_code`).
- `GET /api/v1/admin/requests/{id}/` — Full request details including `tracking_timeline`.

### Review Moderation
- `GET /api/v1/admin/reviews/` — Paginated list (`provider_type`, `rating`, `date_from`, `date_to`, `search`).
- `GET /api/v1/admin/reviews/{id}/` — Review details.
- `DELETE /api/v1/admin/reviews/{id}/` — Requires non-empty `reason` (JSON body or `?reason=...`). Deletes review, recalculates provider `rating_average` and `total_reviews`, and writes an `AdminAuditLog` entry.
