# Phase 9 — Incremental Microservices Migration Roadmap

**Date:** 2026-12-12  
**Strategy:** Strangler-Fig incremental extraction from the verified Phase 8 Modular Monolith. Never break the React frontend's `/api/v1/*` contract.

---

## Migration Phases Overview

| Phase | Name | Goal |
| :--- | :--- | :--- |
| **M0** | Preparation & Shared Auth Primitives | Add `role`/`email` JWT claims + `StatelessJWTAuthentication` + `/health/` readiness |
| **M1** | Infrastructure Baseline (Local) | Introduce RabbitMQ, Consul, and Traefik routing in front of the monolith |
| **M2** | Extract `auth-service` | Separate `apps/accounts` + `auth_db` + `user.registered` RabbitMQ event |
| **M3** | Extract `engagement-service` | Separate `messaging`, `notifications`, `reviews` + `engagement_db` + event consumers |
| **M4** | Extract `dispatch-tracking-service` | Separate `service_requests`, `tracking` + `dispatch_db` + Outbox publisher |
| **M5** | Extract `provider-catalog-service` | Separate `drivers`, `depanneurs`, `mechanics`, `service_catalog` + `providers_db` |
| **M6** | Extract `admin-service` | Separate `administration` + `admin_db` using internal service APIs/events |
| **M7** | Multi-Server Deployment & WAMS Evidence | Deploy each service on a distinct server/VM + TLS + live WAMS demo |

---

## Detailed Phase Breakdown

### Phase M0 — Preparation & Stateless RS256 JWT Claims
- **Objective:** Enable any future service to authenticate JWTs via RS256 public keys without importing `apps/accounts/models.py`.
- **Modules Affected:** `apps/accounts`, `apps/common`.
- **Prerequisites:** Phase 8 complete (`57/57` backend tests passing).
- **Planned Code Changes:** Configure SimpleJWT **RS256** asymmetric signing with `kid` header and the **proposed future endpoint** `GET /api/v1/auth/.well-known/jwks.json`; embed `sub`, `user_id`, `role`, `iss`, `aud`, `iat`, `exp`, `jti`; create a reusable `StatelessJWTAuthentication` enforcing explicit `iss` and `aud` validation; ensure all services expose `GET /api/v1/health/`.
- **Data Migration:** None.
- **Tests & Acceptance:** All 57 existing tests pass; decoded JWT contains `role`, `iss`, `aud`, and `user_id`.
- **Rollback:** Revert token serializer customization.
- **Risks:** Stateless access tokens remain valid until `exp` (`30m` currently) even after refresh blacklisting or account deactivation (no immediate access-token revocation is implemented; shorten `ACCESS_TOKEN_LIFETIME` or add a future denylist if urgent revocation is required).

### Phase M1 — Infrastructure Baseline (Traefik + Consul + RabbitMQ)
- **Objective:** Place Traefik in front of the monolith and start RabbitMQ + Consul locally (Docker Compose for local testing).
- **Modules Affected:** Infrastructure config only (`docker-compose.yml`, `traefik.yml`, Consul config).
- **Prerequisites:** M0.
- **Planned Code Changes:** Configure Traefik to route `/api/v1/*` to the monolith registered in Consul.
- **Data Migration:** None.
- **Tests & Acceptance:** React frontend connects through Traefik URL and passes all Phase 8 E2E checks.
- **Rollback:** Point `VITE_API_BASE_URL` directly back to Django port `8000`.
- **Risks:** CORS header duplication between Traefik and Django (configure CORS in one place).

### Phase M2 — Extract `auth-service` (Dedicated Authentication Service)
- **Objective:** Run `accounts` as an independent service with `auth_db`, satisfying WAMS Requirement #2.
- **Modules Affected:** `apps/accounts`, `drivers`/`depanneurs`/`mechanics` (profile creation on registration).
- **Prerequisites:** M1.
- **Planned Code Changes:** Remove `DriverProfile`/`DepanneurProfile`/`MechanicProfile` imports from `RegisterSerializer.create()`; publish `user.registered` via RabbitMQ (with lazy `get_or_create` fallback on `/drivers/me/`, `/depanneurs/me/`, `/mechanics/me/`); route `/api/v1/auth/*` in Traefik to `auth-service`.
- **Data Migration:** Dump/copy `accounts_user` + `token_blacklist_*` tables to `auth_db`.
- **Tests & Acceptance:** Registration, login, refresh rotation, logout blacklist, and `/auth/me/` pass via Traefik; profile creation verified end-to-end.
- **Rollback:** Route `/api/v1/auth/*` back to monolith.
- **Risks:** Brief race between signup and immediate `/me/` profile fetch (mitigated by lazy `get_or_create` fallback).

### Phase M3 — Extract `engagement-service` (`messaging`, `notifications`, `reviews`)
- **Objective:** Move async notifications, conversations, and reviews to their own service (`engagement_db`) driven by RabbitMQ.
- **Modules Affected:** `apps/messaging`, `apps/notifications`, `apps/reviews`, `apps/service_requests`.
- **Prerequisites:** M2.
- **Planned Code Changes:** Replace `ServiceRequest` and `User` FKs with `UUIDField`s; replace synchronous `notify_*` and `ensure_conversation_for_request` calls in `service_requests` with RabbitMQ `service_request.created` / `service_request.status_changed` events; publish `review.submitted` / `review.deleted` events for provider rating updates; route `/api/v1/messaging/*`, `/notifications/*`, `/reviews/*` in Traefik.
- **Data Migration:** Migrate `messaging_*`, `notifications_*`, `reviews_*` tables to `engagement_db`.
- **Tests & Acceptance:** Request creation auto-creates Conversation + Notification asynchronously; review updates provider rating; `403` participant checks pass.
- **Rollback:** Re-enable monolith routes in Traefik and direct calls.
- **Risks:** Duplicate RabbitMQ deliveries (mitigated by `processed_event_ids` idempotency table + DLQ).

### Phase M4 — Extract `dispatch-tracking-service` (`service_requests`, `tracking`)
- **Objective:** Isolate high-frequency request dispatch and GPS tracking (`dispatch_db`).
- **Modules Affected:** `apps/service_requests`, `apps/tracking`.
- **Prerequisites:** M3.
- **Planned Code Changes:** Replace `DepanneurProfile`/`MechanicProfile`/`User` FKs with `UUIDField`s; validate provider eligibility & pricing via synchronous REST call to provider service (discovered via Consul); implement Transactional Outbox for `service_request.*` events; route `/api/v1/driver/requests/*`, `/depanneur/*`, `/mechanic/*`, `/tracking/*` in Traefik.
- **Data Migration:** Migrate `service_requests_*` and `tracking_*` tables to `dispatch_db`.
- **Tests & Acceptance:** Full `LIVE_DISPATCH` and `MECHANIC_REQUEST` E2E workflows pass through Traefik.
- **Rollback:** Route dispatch/tracking paths back to monolith.
- **Risks:** Synchronous call latency during request creation (use short HTTP timeouts + retries).

### Phase M5 — Extract `provider-catalog-service` (`drivers`, `depanneurs`, `mechanics`, `service_catalog`)
- **Objective:** Extract the remaining provider & catalog domain (`providers_db`) and retire the monolith.
- **Modules Affected:** `apps/drivers`, `apps/depanneurs`, `apps/mechanics`, `apps/service_catalog`.
- **Prerequisites:** M4.
- **Planned Code Changes:** Replace `User` FKs with `user_id` UUIDs; consume `user.registered` and `review.submitted`/`review.deleted` from RabbitMQ; expose internal eligibility endpoint for `dispatch-tracking-service`; route `/api/v1/drivers/*`, `/depanneurs/*`, `/mechanics/*`, `/services/*`, `/providers/*` in Traefik.
- **Data Migration:** Migrate `drivers_*`, `depanneurs_*`, `mechanics_*`, `service_catalog_*` tables to `providers_db`.
- **Tests & Acceptance:** Public listings, profile edits, catalog, and rating sync pass end-to-end.
- **Rollback:** Route provider paths back to monolith.
- **Risks:** Rating eventual consistency delay (<1s via RabbitMQ).

### Phase M6 — Extract `admin-service` (`administration`)
- **Objective:** Isolate administrative orchestration (`admin_db`) using service-to-service REST commands via Consul.
- **Modules Affected:** `apps/administration`.
- **Prerequisites:** M5.
- **Planned Code Changes:** Replace direct ORM queries in `administration/services.py` with Consul-discovered internal REST commands to `auth-service` (`user.status_changed` emitted by `auth-service`), `provider-catalog-service` (`provider.approval_changed` emitted by `provider-catalog-service`), `dispatch-tracking-service`, and `engagement-service` (`review.deleted` emitted by `engagement-service`); route `/api/v1/admin/*` in Traefik.
- **Data Migration:** Migrate `administration_adminauditlog` to `admin_db`.
- **Tests & Acceptance:** Dashboard stats, user toggle, pro approve/reject/suspend, request inspection, and review moderation pass.
- **Rollback:** Keep `admin-service` pointing at fallback monolith until verified.
- **Risks:** Cross-service aggregation latency on dashboard stats (mitigate with parallel async/thread HTTP calls + short caching).

### Phase M7 — Multi-Server Deployment & WAMS Evidence
- **Objective:** Deploy each of the 5 microservices onto a **distinct server/VM** with Edge/Infra (Traefik, Consul, RabbitMQ, React static build) and TLS.
- **Prerequisites:** M6 verified in Docker Compose.
- **Planned Work:** Provision servers, configure internal firewall rules, deploy containers/services per server, verify Consul multi-node/multi-host health checks, Traefik load balancing, RabbitMQ event flow, and capture screenshots/logs/architecture evidence for the final WAMS PDF report and live demo.
