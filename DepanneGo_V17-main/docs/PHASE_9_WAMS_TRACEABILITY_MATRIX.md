# Phase 9 — WAMS Traceability Matrix

**Date:** 2026-12-12  
**Assignment:** WAMS — *"Pipeline Microservices Complet"*

| # | WAMS Requirement | Current Status (After Phase 8) | Planned Phase | Evidence Required to Prove Completion |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **REST Business Application & CRUD** | **PARTIALLY IMPLEMENTED** *(REST business operations implemented; complete CRUD coverage requires endpoint-by-endpoint verification.)* | Done (Phases 1–7) | `57/57` DRF tests passing, `/api/v1/` endpoint inventory, endpoint-by-endpoint CRUD verification |
| 2 | **Dedicated Authentication Service** | **PARTIALLY IMPLEMENTED** (`apps/accounts` in monolith) | **M0, M2** | Standalone `auth-service` + `auth_db`, RS256 signing + proposed `GET /api/v1/auth/.well-known/jwks.json` (`kid` rotation), stateless `iss`/`aud` JWT validation, `user.registered` event |
| 3 | **Web UI/UX Consuming the API** | **PARTIALLY VERIFIED / INTEGRATED** *(Build and live Vite SSR integration checks passed across all 4 roles; full interactive browser click-through for Depanneur, Mechanic, and Admin was not completed.)* | Done (Phase 8) | `npm run build` passing, Part B browser UI test (`DRIVER`), live SSR integration verification across all 4 roles, optional full browser UI click-through |
| 4 | **RabbitMQ Asynchronous Communication** | **NOT IMPLEMENTED** | **M1, M3, M4, M5** | Running RabbitMQ broker, `depannego.events` exchange, Outbox publisher, idempotent consumer & DLQ logs |
| 5 | **Consul Service Registry / Discovery** | **NOT IMPLEMENTED** | **M1, M2–M6** | Consul UI/API showing all 5 microservices + `/api/v1/health/` passing, dynamic peer resolution |
| 6 | **Traefik Reverse Proxy / Load Balancing** | **NOT IMPLEMENTED** | **M1, M7** | `traefik.yml` + dashboard showing `/api/v1/*` routes mapped to Consul services & load-balanced instances |
| 7 | **Independent Microservices** | **NOT IMPLEMENTED** (Modular Monolith) | **M2–M6** | 5 independent service codebases/containers (`auth`, `provider-catalog`, `dispatch-tracking`, `engagement`, `admin`) |
| 8 | **Independent Service Databases** | **NOT IMPLEMENTED** (Shared `depannego_db`) | **M2–M6** | 5 isolated PostgreSQL databases (`auth_db`, `providers_db`, `dispatch_db`, `engagement_db`, `admin_db`) with UUID references and zero cross-DB FKs |
| 9 | **Multi-Server Deployment** | **NOT IMPLEMENTED** | **M7** | Each microservice running on a distinct server/VM IP, firewall rules, TLS on Traefik, multi-host Consul & curl/browser proof |
| 10 | **Technical Documentation & Deployment Evidence** | **PARTIALLY IMPLEMENTED** (Phase 8 & 9 docs) | **M7** | Final PDF technical report, complete Git repo, multi-server screenshots/logs, and live demonstration |
