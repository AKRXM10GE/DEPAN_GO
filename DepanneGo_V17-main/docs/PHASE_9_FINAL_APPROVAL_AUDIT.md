# Phase 9 — Part C: Final Architecture Approval Audit

**Date:** 2026-12-12  
**Type:** Read-Only Final Consistency & Readiness Audit  
**Files Inspected:**
- `backend/config/urls.py` and all `backend/apps/*/urls.py`
- `backend/apps/accounts/serializers.py`, `backend/apps/administration/models.py`, `backend/apps/administration/services.py`
- `backend/apps/drivers/models.py`, `backend/apps/depanneurs/models.py`, `backend/apps/mechanics/models.py`
- `docs/PHASE_9_ARCHITECTURE_AUDIT.md`
- `docs/PHASE_9_TARGET_ARCHITECTURE.md`
- `docs/PHASE_9_MIGRATION_ROADMAP.md`
- `docs/PHASE_9_WAMS_TRACEABILITY_MATRIX.md`

---

## 1. Migration Transition Validation (M2 & M3)

### Finding 1.1 — M2 ForeignKey Blocker (`auth-service` extracted, `provider-catalog` still in monolith)
- **Verified Repository Fact:** `backend/apps/drivers/models.py`, `backend/apps/depanneurs/models.py`, `backend/apps/mechanics/models.py` (and `service_requests`, `tracking`, `messaging`, `notifications`, `reviews`, `administration`) define SQL `OneToOneField`/`ForeignKey` constraints to `settings.AUTH_USER_MODEL` (`accounts.User`).
- **Transition Gap in M2:** If `auth-service` is extracted in **M2** with its own `auth_db`, newly registered users exist in `auth_db` but **not** in the monolith's `accounts_user` table. Creating `DriverProfile` / `DepanneurProfile` / `MechanicProfile` inside the monolith will fail with a PostgreSQL `IntegrityError` unless:
  1. `AUTH_USER_MODEL` foreign keys in the monolith are converted to `user_id = UUIDField` **before** M2 (e.g., in M0/pre-M2), **OR**
  2. The monolith runs a temporary `user.registered` consumer that shadows `User` rows into `accounts_user` until M5.
- **Temporary Adapter Needed in M2:** Because `provider-catalog` remains inside the monolith during M2, **the monolith must temporarily run a RabbitMQ consumer** for `user.registered` (plus the planned lazy `get_or_create` fallback) until M5 extracts `provider-catalog-service`.

### Finding 1.2 — M3 Temporary Monolith Bridges (`engagement-service` extracted, `dispatch-tracking` still in monolith)
- **Verified Repository Fact:** `backend/apps/service_requests/services.py` currently calls `ensure_conversation_for_request` (`apps.messaging`) and `notify_*` (`apps.notifications`) directly via `transaction.on_commit()`, while `apps/reviews/services.py` updates `DepanneurProfile` and `MechanicProfile` rating fields directly.
- **Transition Gap in M3:** When `engagement-service` (`messaging`, `notifications`, `reviews`) is extracted in M3 while `service_requests` and `depanneurs`/`mechanics` remain in the monolith:
  1. The monolith must temporarily run an **Outbox + RabbitMQ producer** for `service_request.created` and `service_request.status_changed`.
  2. The monolith must temporarily run a **RabbitMQ consumer** for `review.submitted` and `review.deleted` to update `DepanneurProfile` and `MechanicProfile` ratings until M5.
  3. `engagement-service` must convert `ServiceRequest` and `User` FKs to `UUIDField`s (`service_request_id`, `driver_id`, `sender_id`, `recipient_id`) during M3.

---

## 2. Admin Service Data Ownership

- **Verified Repository Fact:** `backend/apps/administration/models.py` defines only `AdminAuditLog` (with `actor = ForeignKey(settings.AUTH_USER_MODEL)`).
- **Ownership Verification:** `admin-service` (`admin_db`) owns **only** `AdminAuditLog` (with `actor` converted to `actor_id = UUIDField` in M6) and optional admin configuration / ephemeral read models if introduced later.
- **No Duplicated Ownership:** `admin-service` does **not** duplicate ownership of Users/Auth (`auth-service`), Providers/Catalog (`provider-catalog-service`), Service Requests/Tracking (`dispatch-tracking-service`), or Messaging/Notifications/Reviews (`engagement-service`). Administrative mutations are sent as synchronous REST commands to the owning service, which persists the change and emits the domain event.

---

## 3. API Routing Verification (`config/urls.py` vs. Traefik Map)

Comparison of `backend/config/urls.py` and all `backend/apps/*/urls.py` against `docs/PHASE_9_TARGET_ARCHITECTURE.md`:

| Actual Django Route (`backend/config/urls.py`) | Target Microservice | Audit Result |
| :--- | :--- | :--- |
| `/admin/` | Monolith internal Django Admin | **Not in Traefik public map** (intentional; keep internal/disabled in prod) |
| `/api/v1/health/` (`apps/common/urls.py`) | Each service (Consul health check) | **Unassigned externally** — Traefik should map external `/api/v1/health/` to a designated health endpoint or Traefik `/ping` |
| `/api/v1/auth/*` (`apps/accounts/urls.py`) | `auth-service` | **PASS** (includes proposed future `/api/v1/auth/.well-known/jwks.json`) |
| `/api/v1/drivers/*`, `/api/v1/depanneurs/*`, `/api/v1/mechanics/*` | `provider-catalog-service` | **PASS** (plural prefix; see boundary note below) |
| `/api/v1/services/*`, `/api/v1/providers/<id>/services/` | `provider-catalog-service` | **PASS** |
| `/api/v1/driver/requests/*`, `/api/v1/depanneur/*`, `/api/v1/mechanic/*` | `dispatch-tracking-service` | **PASS WITH CAUTION** — uses **singular** (`driver/`, `depanneur/`, `mechanic/`) vs plural (`drivers/`, `depanneurs/`, `mechanics/`). Traefik rules must enforce exact prefix/slash boundaries (`PathPrefix('/api/v1/driver/requests')`, `PathPrefix('/api/v1/depanneur/')`, `PathPrefix('/api/v1/mechanic/')`) to prevent misrouting |
| `/api/v1/tracking/*` | `dispatch-tracking-service` | **PASS** |
| `/api/v1/messaging/*`, `/api/v1/notifications/*`, `/api/v1/reviews/*` | `engagement-service` | **PASS** |
| `/api/v1/admin/*` | `admin-service` | **PASS** |

- **Missing Routes / Overlapping Prefixes:** No unmapped business API routes were found, and no prefix collisions exist provided Traefik distinguishes singular (`/depanneur/`, `/mechanic/`, `/driver/requests/`) from plural (`/depanneurs/`, `/mechanics/`, `/drivers/`).

---

## 4. Final Architecture Verdict

### Confirmed Architectural Decisions
1. **5 bounded-context microservices** (`auth-service`, `provider-catalog-service`, `dispatch-tracking-service`, `engagement-service`, `admin-service`) with database-per-service and UUID logical references.
2. **RS256 asymmetric JWT** with private key isolated to `auth-service`, `kid` rotation, explicit `iss`/`aud` validation, and proposed future `GET /api/v1/auth/.well-known/jwks.json`.
3. **Strict RabbitMQ event ownership** (`admin-service` sends commands only; owning services publish events via Transactional Outbox with idempotent consumers + DLQ).
4. **Traefik + Consul** preserving `/api/v1/*` frontend compatibility.

### Remaining Risks & Blocking Pre-Conditions
1. **M2 ForeignKey Blocker (Must address before M2):** Convert `AUTH_USER_MODEL` FKs to `user_id` UUIDs prior to M2 (or maintain temporary `accounts_user` shadow replication in the monolith until M5).
2. **Temporary Monolith Event Bridges (Must include in M2 & M3):** Plan explicit temporary RabbitMQ consumer/producer adapters inside the monolith during M2 and M3.
3. **Traefik Singular/Plural Boundary & `/api/v1/health/`:** Configure strict path matching and external `/api/v1/health/` behavior in M1.
4. **Server 0 SPOF:** Accepted limitation for the student multi-server topology (no HA).

### Verdict
**CONDITIONALLY APPROVED — READY FOR M0/M1** (and ready for M2–M7 once the M2 FK-decoupling prerequisite and temporary M2/M3 monolith RabbitMQ bridges are incorporated into implementation).
