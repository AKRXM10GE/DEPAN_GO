# DepanneGo — WAMS Requirements Gap Analysis & Microservices Roadmap

**Date:** 2026-12-12  
**Assignment Target:** WAMS — *"Pipeline Microservices Complet"*  
**Current State:** Integrated React + Vite SPA + Django 6 / DRF **Modular Monolith** + single PostgreSQL 17 database (`depannego_db`).

---

## 1. Official WAMS Requirements Gap Analysis

| # | WAMS Requirement | Classification | Honest Assessment of Current Codebase |
| :--- | :--- | :--- | :--- |
| 1 | **REST Business Application & CRUD** | **COMPLETE** | Django REST Framework APIs under `/api/v1/` implement full business logic and CRUD for profiles, catalog, service requests, tracking, messaging, notifications, reviews, and administration (`57/57` backend tests passing). |
| 2 | **Dedicated Authentication Service** | **PARTIALLY IMPLEMENTED** | `apps/accounts/` provides JWT issuing, rotation, blacklisting, roles, and `/auth/me/` behind clean HTTP contracts, **but** runs inside the same Django monolith and `RegisterSerializer.create()` directly imports `DriverProfile`, `DepanneurProfile`, and `MechanicProfile`. |
| 3 | **Web UI/UX Consuming the API** | **COMPLETE** | React 18 + Vite SPA consumes the `/api/v1/` REST APIs across all 4 roles (`DRIVER`, `DEPANNEUR`, `MECHANIC`, `ADMIN`) with Leaflet + OSRM maps and single-flight JWT refresh. |
| 4 | **RabbitMQ Asynchronous Communication** | **NOT IMPLEMENTED** | Notifications and Conversation creation currently run synchronously via Django `transaction.on_commit()` inside the monolith. No RabbitMQ broker, Celery/Pika publisher, or consumer exists. |
| 5 | **Consul Service Registry / Discovery** | **NOT IMPLEMENTED** | No Consul server, service registration manifests, health-check registration, or DNS/KV discovery exists. |
| 6 | **Traefik Reverse Proxy / Load Balancing** | **NOT IMPLEMENTED** | No Traefik container, static/dynamic routing rules, or load balancer exists; Vite currently calls `VITE_API_BASE_URL=http://127.0.0.1:8000` directly. |
| 7 | **Independent Microservices** | **NOT IMPLEMENTED** | All 12 Django apps (`accounts`, `drivers`, `depanneurs`, `mechanics`, `service_catalog`, `service_requests`, `tracking`, `messaging`, `notifications`, `reviews`, `administration`, `common`) run in a single Django process (`config/urls.py`). |
| 8 | **Independent Service Databases / Data Ownership** | **NOT IMPLEMENTED** | All apps share one PostgreSQL database (`depannego_db`) with cross-app SQL `ForeignKey` / `OneToOneField` constraints (especially to `accounts.User` and `service_requests.ServiceRequest`). |
| 9 | **Multi-Server Deployment** | **NOT IMPLEMENTED** | No Dockerfiles, `docker-compose.yml`, or multi-server deployment topology exists yet. |
| 10 | **Technical Documentation & Deployment Evidence** | **PARTIALLY IMPLEMENTED** | Phase 8 verification reports (`docs/PHASE_8_PART_*.md`) and `PHASE_8_INTEGRATION_AUDIT.md` exist; microservices deployment evidence and final WAMS PDF report remain to be produced after migration. |

---

## 2. Key Monolith Coupling Points Identified

1. **`accounts` → `drivers` / `depanneurs` / `mechanics`**: `backend/apps/accounts/serializers.py` (`RegisterSerializer.create`) directly imports and creates profile rows in the same DB transaction.
2. **All business apps → `accounts.User`**: Models use `ForeignKey(settings.AUTH_USER_MODEL)` / `OneToOneField(settings.AUTH_USER_MODEL)` and views import `apps.accounts.permissions`.
3. **Synchronous cross-domain side effects**: `apps/service_requests/services.py` and `apps/messaging/services.py` call `apps/notifications` and `apps/messaging` directly inside `transaction.on_commit()` instead of publishing domain events.
4. **Admin aggregation (`apps/administration`)**: Queries `User`, `DepanneurProfile`, `MechanicProfile`, `ServiceRequest`, `Review`, `Conversation`, `Message`, and `Notification` directly via Django ORM.

---

## 3. Prioritized Future Implementation Roadmap

Each step builds on the previous one without breaking the React frontend's `/api/v1/*` HTTP contracts:

1. **Step 1 — Dedicated Authentication Service (`auth-service`)**:
   - Extract `apps/accounts/` into a standalone Django/DRF service with its own `auth_db`.
   - Embed `role` and `email` in JWT claims (RS256/JWKS or shared key) so downstream services validate JWTs **statelessly**.
   - Replace synchronous profile creation in `RegisterSerializer` with a RabbitMQ `user.registered` event (or lazy creation).
2. **Step 2 — Microservices Extraction & Independent Databases**:
   - Split the monolith into bounded services with separate PostgreSQL databases (e.g., `auth-service` / `auth_db`, `provider-catalog-service` / `providers_db`, `dispatch-tracking-service` / `dispatch_db`, `engagement-service` for messaging/notifications/reviews or separate services, `admin-bff-service`).
   - Replace cross-DB `ForeignKey(User)` with `user_id = UUIDField()`.
3. **Step 3 — RabbitMQ Asynchronous Event Bus**:
   - Deploy RabbitMQ (`amqp://`) and implement durable exchanges/queues for `user.registered`, `service_request.created`, `service_request.status_changed`, `messaging.message_sent`, and `tracking.location_recorded`.
4. **Step 4 — Consul Service Registry & Discovery**:
   - Deploy Consul and register each microservice with `/api/v1/health/` checks so services discover each other dynamically by service name.
5. **Step 5 — Traefik Reverse Proxy & Load Balancing**:
   - Deploy Traefik as the single API entry point (`/api/v1/auth/*` → `auth-service`, `/api/v1/driver/*` & `/tracking/*` → `dispatch-service`, etc.) with `VITE_API_BASE_URL` pointing to Traefik.
6. **Step 6 — Docker Compose & Multi-Server Deployment**:
   - Containerize frontend + each microservice + PostgreSQL instances + RabbitMQ + Consul + Traefik, then deploy each microservice onto a distinct server/VM with network connectivity verified.
7. **Step 7 — End-to-End Integration, Security Testing & Live Demo**:
   - Re-verify all 57+ backend scenarios, live E2E workflows through Traefik, RabbitMQ event delivery, Consul failover, and capture multi-server deployment evidence for the final WAMS PDF report and presentation.
