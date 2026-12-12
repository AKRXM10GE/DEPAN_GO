# Phase 9 — Target Microservices Architecture (DepanneGo WAMS)

**Date:** 2026-12-12  
**Status:** Architectural Design (No implementation started)

---

## 1. Proposed Microservice Boundaries (5 Services)

Rather than splitting 12 Django apps into 12 tiny services, DepanneGo groups tightly coupled domains into **5 pragmatic bounded-context microservices** that run comfortably on a student PC during development and map cleanly onto distinct servers for WAMS deployment:

| Service | Django Apps Grouped | Owned Domain & Responsibilities | Why Grouped Together |
| :--- | :--- | :--- | :--- |
| **1. `auth-service`** | `accounts` | `User`, password hashing, JWT issuance/refresh/rotation/blacklist, `/api/v1/auth/*` | Satisfies WAMS Dedicated Authentication Service requirement cleanly. |
| **2. `provider-catalog-service`** | `drivers`, `depanneurs`, `mechanics`, `service_catalog` | `DriverProfile`, `DepanneurProfile`, `MechanicProfile`, `ServiceItem`, `ProviderService`, public listings, rating aggregates | `ProviderService` has FKs to both `DepanneurProfile` and `MechanicProfile`; keeps profile & catalog queries atomic. |
| **3. `dispatch-tracking-service`** | `service_requests`, `tracking` | `ServiceRequest` state machine, pricing (`price_dzd`), `TrackingEvent` timeline, `GpsLocation` pings | `ServiceRequest` creation atomically writes initial `TrackingEvent`; avoids cross-service latency on GPS polling. |
| **4. `engagement-service`** | `messaging`, `notifications`, `reviews` | `Conversation`, `Message`, `Notification`, `Review` | `Notification.related_message` references `Message`; keeps async event consumers & user engagement cohesive. |
| **5. `admin-service`** | `administration` | `AdminAuditLog`, dashboard aggregation/BFF, user status, pro approvals, request monitoring, review moderation | Isolates `IsStrictAdmin` orchestration and audit trail from customer-facing services. |

*(Note: `common` choices/health utilities become a small shared internal Python package or are replicated cleanly per service.)*

---

## 2. Target Architecture & Communication Diagrams

### A. Target Microservices Architecture

```mermaid
flowchart TB
    Client["React 18 + Vite Web UI"] -->|"HTTPS /api/v1/*"| Traefik["Traefik Reverse Proxy & Load Balancer"]
    Traefik -->|"Service Discovery"| Consul["Consul Registry & Health Checks"]

    Traefik -->|"/api/v1/auth/*"| Auth["auth-service"]
    Traefik -->|"/api/v1/drivers/*, /depanneurs/*, /mechanics/*, /services/*, /providers/*"| Prov["provider-catalog-service"]
    Traefik -->|"/api/v1/driver/requests/*, /depanneur/*, /mechanic/*, /tracking/*"| Disp["dispatch-tracking-service"]
    Traefik -->|"/api/v1/messaging/*, /notifications/*, /reviews/*"| Eng["engagement-service"]
    Traefik -->|"/api/v1/admin/*"| Adm["admin-service"]

    Auth --> DB1[("auth_db")]
    Prov --> DB2[("providers_db")]
    Disp --> DB3[("dispatch_db")]
    Eng --> DB4[("engagement_db")]
    Adm --> DB5[("admin_db")]

    Auth -.->|"RabbitMQ Events"| RMQ(("RabbitMQ"))
    Prov <-.->|"RabbitMQ Events"| RMQ
    Disp -.->|"RabbitMQ Events"| RMQ
    RMQ -.->|"RabbitMQ Events"| Eng
```

### B. Inter-Service Communication Flow (Request + Tracking + Notifications)

```mermaid
sequenceDiagram
    participant D as Driver UI
    participant T as Traefik
    participant DS as dispatch-tracking-service
    participant PS as provider-catalog-service
    participant R as RabbitMQ
    participant ES as engagement-service

    D->>T: POST /api/v1/driver/requests/ (Bearer JWT)
    T->>DS: Forward with JWT
    DS->>PS: Sync REST GET /internal/providers/{id}/eligibility/
    PS-->>DS: 200 { approved: true, online: true, base_price, price_per_km }
    DS->>DS: Save ServiceRequest + TrackingEvent + OutboxEvent (atomic)
    DS-->>D: 201 Created (DG-XXXX, price_dzd)
    DS-)R: Publish service_request.created
    R-)ES: Consume -> Create Conversation + Notification (idempotent)
```

---

## 3. Database Ownership & Cross-Service Identity

- **Rule**: Zero shared PostgreSQL tables and zero cross-database SQL `ForeignKey` constraints.
- **UUID References**:
  - Replace all `ForeignKey(settings.AUTH_USER_MODEL)` with `user_id = models.UUIDField(db_index=True)` (or `driver_id`, `sender_id`, `recipient_id`, `actor_id`).
  - Replace `ServiceRequest.depanneur` / `mechanic` FKs with `provider_id = models.UUIDField(db_index=True)` + `provider_type`.
  - Replace `Conversation.service_request`, `Review.service_request`, and `Notification.service_request` FKs with `service_request_id = models.UUIDField(...)` (retaining `unique=True` on `Conversation.service_request_id` and `Review.service_request_id`).
- **Database per Service**: `auth_db`, `providers_db`, `dispatch_db`, `engagement_db`, `admin_db`.

---

## 4. Dedicated Authentication Service (`auth-service`) & JWT Security Architecture

- **Responsibilities**: Owns `User`, registration (`POST /api/v1/auth/register/`), login (`POST /api/v1/auth/login/`), refresh rotation + blacklist (`POST /api/v1/auth/token/refresh/`), logout (`POST /api/v1/auth/logout/`), `/api/v1/auth/me/`, and the **proposed future endpoint** `GET /api/v1/auth/.well-known/jwks.json` *(not yet implemented)*.
- **RS256 Asymmetric Signing & Key Management (Proposed)**:
  - `auth-service` signs access JWTs with **RS256** using a private RSA key stored **exclusively** inside `auth-service` (never shared with downstream services).
  - Downstream services (`provider-catalog`, `dispatch-tracking`, `engagement`, `admin`) fetch and cache the RSA public keys from `auth-service`'s **proposed future JWKS endpoint** `GET /api/v1/auth/.well-known/jwks.json`, or receive them via read-only public-key distribution.
  - **Key Rotation (`kid`)**: Every JWT header carries a `kid` (Key ID). During rotation, `auth-service` publishes both the old and new public keys at `GET /api/v1/auth/.well-known/jwks.json`, begins signing new tokens with the new `kid`, and removes the retired `kid` only after its `exp` window (`ACCESS_TOKEN_LIFETIME = 30m`) has elapsed.
- **Stateless JWT Validation & Claims (Proposed)**:
  - Issued JWT payload includes: `sub`, `user_id`, `role`, `iss` (`depannego-auth`), `aud` (`depannego-api`), `iat`, `exp`, and `jti`.
  - Every downstream service uses a lightweight `StatelessJWTAuthentication` class that verifies signature, `exp`, and **explicitly validates `iss` and `aud`** locally without querying `auth_db` or importing `accounts.User`.
- **Access-Token Expiration vs. Refresh-Token Revocation**:
  - **Refresh tokens** (`7d`) are stateful on `auth-service` via SimpleJWT `token_blacklist`: logout or rotation blacklists the refresh token so no new access tokens can be minted.
  - **Access tokens** (`30m` currently) are **stateless**: **blacklisting a refresh token does not revoke already-issued access tokens**, which remain valid until their `exp` timestamp.
  - **Trade-offs & Urgent Suspension**: Shorter access-token lifetimes (e.g., `5m`–`15m`) reduce the exposure window at the cost of more frequent refresh calls. If immediate revocation is ever required for urgent account suspension, an optional future mechanism (such as a short-TTL Redis `jti`/suspended-`user_id` denylist updated via `user.status_changed` events) can be added; **no immediate access-token revocation mechanism is currently implemented**.
- **Profile Creation After Extraction**:
  - `auth-service` removes direct `DriverProfile` / `DepanneurProfile` / `MechanicProfile` imports.
  - On registration, `auth-service` writes `user.registered` to its outbox table and publishes to RabbitMQ; `provider-catalog-service` consumes `user.registered` idempotently (`get_or_create(user_id=...)`). As a safety net for immediate login, `GET /drivers/me/`, `/depanneurs/me/`, `/mechanics/me/` also lazily `get_or_create` if the async event is still in flight.

---

## 5. Synchronous REST vs RabbitMQ Asynchronous Events

### Synchronous REST (Low-Latency Validation & Administrative Commands)
- `dispatch-tracking-service` → `provider-catalog-service`: validate provider approval, online/availability, `allows_direct_request`, and pricing fields at request creation.
- **Administrative Command Pattern (`admin-service`)**: `admin-service` initiates synchronous administrative commands to the owning service (e.g., `PATCH /internal/users/{id}/status/` on `auth-service`, `POST /internal/professionals/{id}/approve/` on `provider-catalog-service`, `DELETE /internal/reviews/{id}/` on `engagement-service`) and records its own `AdminAuditLog`. **`admin-service` must never publish domain events pretending to own another service's data**; the **owning service** persists the state change and publishes the resulting domain event via its own Transactional Outbox.

### RabbitMQ Asynchronous Events (Topic Exchange: `depannego.events`)
| Event Routing Key | Owning Producer | Consumers | Key Payload Fields |
| :--- | :--- | :--- | :--- |
| `user.registered` | `auth-service` | `provider-catalog-service` | `event_id, user_id, role, email, full_name, phone` |
| `user.status_changed` | `auth-service` | `provider-catalog-service` | `event_id, user_id, is_active` |
| `provider.approval_changed` | `provider-catalog-service` | `engagement-service` | `event_id, provider_id, user_id, approval_status` |
| `service_request.created` | `dispatch-tracking-service` | `engagement-service` | `event_id, request_id, reference_code, driver_id, provider_user_id, provider_type` |
| `service_request.status_changed` | `dispatch-tracking-service` | `engagement-service` | `event_id, request_id, reference_code, old_status, new_status, driver_id, provider_user_id` |
| `messaging.message_sent` | `engagement-service` | `engagement-service` (async worker) | `event_id, message_id, conversation_id, sender_id, recipient_id` |
| `review.submitted` | `engagement-service` | `provider-catalog-service` | `event_id, review_id, provider_id, provider_type, rating_average, total_reviews` |
| `review.deleted` | `engagement-service` | `provider-catalog-service` | `event_id, review_id, provider_id, provider_type, rating_average, total_reviews` |

### Reliability Patterns
- **Transactional Outbox**: Services write domain changes + `OutboxEvent` in the same DB transaction; a relay worker publishes to RabbitMQ and marks `published_at`.
- **Idempotency**: Consumers store `processed_event_ids` (using `event_id` UUID) to ignore duplicate deliveries safely.
- **Retries & Dead Letter Queue (DLQ)**: Exponential backoff retries (e.g., 3 attempts) before routing poison messages to `depannego.dlq` for inspection.

---

## 6. Consul & Traefik Design

- **Consul**:
  - Every microservice registers at startup (via Consul HTTP API or Registrator/sidecar) with `Name`, `Address`, `Port`, and HTTP check `GET /api/v1/health/` (interval `10s`, timeout `2s`).
  - Services resolve peers via Consul DNS (`provider-catalog-service.service.consul`) or Consul HTTP Catalog API instead of hardcoded IPs.
- **Traefik**:
  - Configured with Consul Catalog provider (`--providers.consulcatalog=true`) or dynamic file/Consul tags.
  - Exposes ports `80`/`443` externally and routes `/api/v1/*` path prefixes to the healthy microservice instances, preserving **100% compatibility** with the React frontend's `VITE_API_BASE_URL` without changing frontend code.
  - Handles CORS headers and load balancing across replicated instances.

---

## 7. Deployment Topology (Local vs Docker vs Multi-Server WAMS)

1. **Local Development (1 PC)**: Multiple terminal processes on `localhost` (`8001`–`8005` + Vite `5173`) + local PostgreSQL/RabbitMQ/Consul/Traefik.
2. **Docker Local Testing (1 PC)**: `docker-compose.yml` running containers on a bridge network (`depannego-net`). *Useful for integration testing, but does **not** satisfy WAMS multi-server deployment.*
3. **WAMS Multi-Server Deployment (Distinct Servers/VMs)**:

```mermaid
flowchart LR
    Internet((Users / Browser)) -->|"HTTPS :443"| GW["Server 0: Edge & Infra<br/>Traefik + Frontend Static + Consul + RabbitMQ"]
    GW -->|"Private LAN / VPN"| S1["Server 1: auth-service + auth_db"]
    GW -->|"Private LAN / VPN"| S2["Server 2: provider-catalog + providers_db"]
    GW -->|"Private LAN / VPN"| S3["Server 3: dispatch-tracking + dispatch_db"]
    GW -->|"Private LAN / VPN"| S4["Server 4: engagement-service + engagement_db"]
    GW -->|"Private LAN / VPN"| S5["Server 5: admin-service + admin_db"]
```

- **Firewall & Ports**: Only Server 0 exposes `:80`/`:443` (Traefik HTTPS/TLS) to the public internet. App servers (1–5) only accept internal traffic from Server 0 / private LAN on service ports (`8000`) and block external access to PostgreSQL (`5432`), RabbitMQ (`5672`), and Consul (`8500`).
- **Secrets**: Managed via per-server `.env` / Vault / Consul KV (never committed to Git).
- **Single Point of Failure & High Availability Limitations**:
  - In this proposed student multi-server topology, **Server 0 (hosting Traefik, static frontend, Consul, and RabbitMQ) is a Single Point of Failure (SPOF)**: if Server 0 goes down, external routing, service discovery, and asynchronous messaging become unavailable.
  - Each service's single PostgreSQL instance (`auth_db`–`admin_db`) is also non-replicated, so **this design does not provide high availability (HA)**.
  - **Possible future HA improvements** (out of current scope): redundant Traefik nodes behind Keepalived/DNS load balancing, a 3-node Consul server quorum cluster, a mirrored/clustered RabbitMQ setup, and PostgreSQL primary-replica failover.
