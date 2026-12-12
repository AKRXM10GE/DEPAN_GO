# Phase 9 — Architecture Audit (Current Modular Monolith)

**Date:** 2026-12-12  
**Type:** Read-Only Architecture Audit (Source of Truth: current repository)

---

## 1. Current Architecture Overview

DepanneGo currently consists of:
- **Frontend**: React `18.3.1` + Vite `6.0.5` SPA (`src/`), consuming `/api/v1/*` via `src/services/api/apiClient.js` (`VITE_API_BASE_URL`).
- **Backend**: Django 6 + Django REST Framework **Modular Monolith** (`backend/`) with 12 apps mounted in `backend/config/urls.py`.
- **Database**: Single **PostgreSQL 17** instance (`depannego_db`) shared by all 12 Django apps.
- **Auth**: SimpleJWT (`ACCESS_TOKEN_LIFETIME = 30m`, `REFRESH_TOKEN_LIFETIME = 7d`, `ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True`).
- **Deployment**: Local development servers (`manage.py runserver` + `vite`); no Dockerfiles, JWKS endpoint, RabbitMQ, Consul, or Traefik exist in the repository.
- **Note**: All items in this document describe **verified current repository facts**; proposed target microservices and infrastructure are documented separately in `PHASE_9_TARGET_ARCHITECTURE.md`.

```mermaid
flowchart LR
    UI["React 18 + Vite SPA (src/)"] -->|"HTTP /api/v1/* + Bearer JWT"| DJ["Django 6 + DRF Modular Monolith (backend/)"]
    UI -->|"HTTPS Driving Routes"| OSRM["Public OSRM API"]
    DJ -->|"Django ORM (Shared Schema)"| PG[("PostgreSQL 17: depannego_db")]
```

---

## 2. Backend Applications & Responsibilities

| App (`backend/apps/`) | Responsibility | Owned Models |
| :--- | :--- | :--- |
| `common` | Shared status choices & `/api/v1/health/` | None (`ApprovalStatus` TextChoices) |
| `accounts` | Custom `User`, JWT auth, registration, `/auth/me/`, role permissions | `User` |
| `drivers` | Driver vehicle profile (`/drivers/me/`) | `DriverProfile` |
| `depanneurs` | Depanneur business profile, public approved listings | `DepanneurProfile` |
| `mechanics` | Mechanic business profile, `allows_direct_request`, public listings | `MechanicProfile` |
| `service_catalog` | Service items & provider-service assignments | `ServiceItem`, `ProviderService` |
| `service_requests` | `LIVE_DISPATCH` & `MECHANIC_REQUEST` lifecycle, pricing (`price_dzd`), state machine | `ServiceRequest` |
| `tracking` | Ordered workflow `TrackingEvent`s & provider `GpsLocation` pings | `TrackingEvent`, `GpsLocation` |
| `messaging` | 1-to-1 `Conversation` per `ServiceRequest` & `Message` history | `Conversation`, `Message` |
| `notifications` | User `Notification` records & unread counts | `Notification` |
| `reviews` | 1-to-5 `Review` per completed request & provider rating aggregation | `Review` |
| `administration` | Platform stats, analytics, user status, pro approvals, moderation, audit log | `AdminAuditLog` |

---

## 3. Verified Cross-App Coupling Inventory

Inspection of `backend/apps/**/*.py` reveals five critical coupling patterns that prevent direct extraction without refactoring:

1. **Outbound Coupling from `accounts` → Profile Apps**:
   - `apps/accounts/serializers.py` (`RegisterSerializer.create`) directly imports `DriverProfile` (`apps.drivers.models`), `DepanneurProfile` (`apps.depanneurs.models`), and `MechanicProfile` (`apps.mechanics.models`) and executes `profile_model.objects.get_or_create(user=user)` inside `transaction.atomic()`.
2. **Universal Inbound Coupling to `accounts.User` & Permissions**:
   - `AUTH_USER_MODEL` SQL `ForeignKey` / `OneToOneField` exists in: `drivers/models.py`, `depanneurs/models.py`, `mechanics/models.py`, `service_requests/models.py`, `tracking/models.py`, `messaging/models.py`, `notifications/models.py`, `reviews/models.py`, `administration/models.py`.
   - `apps/accounts/permissions.py` (`IsDriver`, `IsDepanneur`, `IsMechanic`) is imported by `drivers/views.py`, `depanneurs/views.py`, `mechanics/views.py`, `service_requests/views.py`, `reviews/views.py`.
3. **Orchestration Coupling in `service_requests/services.py`**:
   - Imports `DepanneurProfile`, `MechanicProfile`, `apps.tracking.services.record_tracking_event`, `apps.messaging.services.ensure_conversation_for_request`, and `apps.notifications.services.notify_*` (called via `transaction.on_commit()`).
   - `ServiceRequest` holds SQL `ForeignKey`s to `DepanneurProfile` and `MechanicProfile`.
4. **Cross-Domain FKs & Rating Side Effects in `reviews`, `tracking`, `messaging`, `notifications`**:
   - `TrackingEvent` & `GpsLocation` hold `ForeignKey(ServiceRequest)`.
   - `Conversation` holds `OneToOneField(ServiceRequest)`.
   - `Notification` holds nullable `ForeignKey(ServiceRequest)` and `ForeignKey(messaging.Message)`.
   - `Review` holds `OneToOneField(ServiceRequest)` and `ForeignKey`s to `DepanneurProfile`/`MechanicProfile`; `apps/reviews/services.py` directly updates `DepanneurProfile.rating_average`/`total_reviews` and `MechanicProfile.rating_average`/`total_reviews`.
5. **Monolith-Wide ORM Queries in `administration`**:
   - `apps/administration/services.py`, `serializers.py`, and `views.py` directly import and query `User`, `DriverProfile`, `DepanneurProfile`, `MechanicProfile`, `ServiceRequest`, `TrackingEventSerializer`, `Review`, `recalculate_provider_rating`, `Conversation`, `Message`, and `Notification`.

---

## 4. Frontend API Dependencies (Phase 8 Baseline)

The React frontend is already cleanly decoupled from backend internals via `src/services/api/apiClient.js` and 6 isolated service modules:
- `src/features/auth/services/authService.js` → `/api/v1/auth/*`
- `src/features/driver/services/driverService.js` → `/api/v1/drivers/me/`, `/depanneurs/`, `/mechanics/`, `/services/`, `/providers/<id>/services/`, `/driver/requests/*`, `/tracking/*`, `/reviews/*`
- `src/features/depanneur/services/depanneurService.js` → `/api/v1/depanneurs/me/`, `/depanneur/*`, `/tracking/*`, `/reviews/*`
- `src/features/mechanic/services/mechanicService.js` → `/api/v1/mechanics/me/`, `/mechanic/*`, `/tracking/*`, `/reviews/*`
- `src/features/admin/services/adminService.js` → `/api/v1/admin/*`, `/auth/me/`
- `src/features/shared/services/messagingService.js` & `notificationService.js` → `/api/v1/messaging/*`, `/notifications/*`

**Key takeaway:** As long as Traefik preserves `/api/v1/*` routes and JSON contracts, microservices extraction requires **minimal to zero frontend changes**.
