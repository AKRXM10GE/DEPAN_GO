# Phase 8 — Part B: Authentication Verification & WAMS Alignment

**Date:** 2026-12-11  
**Scope:** Part B (API Client & Authentication) verification against the live Django REST Framework + PostgreSQL backend, plus WAMS ("Pipeline Microservices Complet") compatibility assessment.  
**Constraint:** Part C (Driver Integration) and microservices migration have **not** been started.

---

## 1. Authentication Implementation Inspected

### Frontend (`src/`)
- **`src/services/api/apiClient.js`**: Reads `VITE_API_BASE_URL`, normalizes trailing slashes and `/api/v1` suffix, prefixes `/api/v1`, injects `Authorization: Bearer <access>`, and implements a single-flight `refreshPromise` lock on `401` responses calling `POST /api/v1/auth/token/refresh/` with rotated token persistence and `onAuthFailureHandler` cleanup.
- **`src/services/storage/storageService.js`**: Manages `depannego_auth_tokens` and `depannego_final_v3` in `localStorage`, including `clearSession()`.
- **`src/constants/roles.js`**: Defines `ROLES`, `BACKEND_ROLES`, `PUBLIC_SIGNUP_ROLES`, `toBackendRole()`, and `toFrontendRole()`.
- **`src/features/auth/services/authService.js`**: Real HTTP calls to `/auth/login/`, `/auth/register/`, `/auth/me/`, and `/auth/logout/` (no Demo Mode fallback).
- **`src/context/AuthContext.jsx`**: `isAuthenticated` defaults to `false`; hydrates session on boot via `authService.getMe()` when stored tokens exist (`isHydratingAuth`); registers `apiClient.setAuthFailureHandler`.
- **`src/features/auth/pages/LoginPage.jsx`**, **`SignupPage.jsx`**, **`SplashPage.jsx`**, **`src/app/routes/RouteGuard.jsx`**, **`src/app/layouts/AppLayout.jsx`**: Real login/signup validation (`passwordConfirm`, public roles only), hydration-aware splash/guard routing, and removal of the unauthorized `CHANGER D’ESPACE` role-switcher.

### Backend (`backend/apps/accounts/`)
- **`models.py` / `serializers.py` / `views.py` / `permissions.py`**: Custom `User` (UUID PK, email `USERNAME_FIELD`, `Role`: `DRIVER`, `DEPANNEUR`, `MECHANIC`, `ADMIN`), SimpleJWT (`ACCESS_TOKEN_LIFETIME = 30m`, `REFRESH_TOKEN_LIFETIME = 7d`, `ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True`), atomic registration with automatic profile creation (`DriverProfile`, `DepanneurProfile`, `MechanicProfile`), and role permission classes (`IsDriver`, `IsDepanneur`, `IsMechanic`, `IsAdmin`, `IsOwnerOrAdmin`).

---

## 2. Tests Performed and Results

### A. Backend & Build Checks (Current Session)
| Check / Suite | Command | Result |
| :--- | :--- | :--- |
| Django system check | `python manage.py check` | **PASS** (`System check identified no issues (0 silenced).`) |
| Backend auth & permissions suite | `python manage.py test apps.accounts -v 2` | **PASS** (`Ran 18 tests in 22.157s` — `OK`) |
| Frontend production build | `npm run build` (`vite build`) | **PASS** (`1677 modules transformed`, built in `3.89s`) |

### B. Live End-to-End Integration & Browser UI Verification
Executed against live Django (`127.0.0.1:8000`) + PostgreSQL (`depannego_db`) via Vite SSR integration script (`verify_auth.mjs`) and live Vite browser UI (`http://localhost:5173`):

| Requirement | Test Case | Result | Notes |
| :--- | :--- | :--- | :--- |
| Registration (DRIVER, DEPANNEUR, MECHANIC) | `authService.signup()` + UI `Conducteur` signup | **PASS** | Verified `password_confirm`, `role` mapping, token storage, and atomic profile creation |
| ADMIN registration rejected | Frontend guard + direct `POST /api/v1/auth/register/` with `role: "ADMIN"` + Signup UI pills | **PASS** | Frontend rejects `ADMIN`, backend returns `400`, UI hides `Administrateur` pill |
| Login (valid & invalid credentials) | `authService.login()` + UI Login form | **PASS** | Valid returns `{ access, refresh, user }`; invalid returns `401` (`"Invalid email or password."`) |
| JWT access token handling | Authenticated `GET /api/v1/auth/me/` | **PASS** | `Authorization: Bearer <access>` sent automatically |
| Refresh token rotation & concurrent 401s | 3 simultaneous `getMe()` calls with invalid access + valid refresh | **PASS** | Only **1** `POST /api/v1/auth/token/refresh/` request sent; rotated `access` & `refresh` stored; each original request retried once |
| Expired / blacklisted refresh token | `getMe()` with invalid access + blacklisted refresh | **PASS** | Clears `localStorage` session and triggers `onAuthFailureHandler` |
| Session persistence & `/auth/me/` hydration | Browser reload on authenticated Driver workspace | **PASS** | Remains authenticated on Driver workspace after reload |
| Unauthenticated default state | Fresh browser open at `http://localhost:5173` | **PASS** | Transitions Splash → Onboarding without auto-login |
| Logout & token blacklisting + cleanup | `authService.logout()` + UI `Déconnexion` | **PASS** | Sends `{ refresh }` to `/api/v1/auth/logout/`, backend blacklists token (`401` on reuse), `localStorage` cleared (post-logout reload returns to Onboarding; direct `localStorage` read blocked by browser sandbox, verified directly in Node script) |
| Protected routes & role mapping | `RouteGuard`, `toBackendRole` / `toFrontendRole`, sidebar check | **PASS** | No `CHANGER D’ESPACE` role-switcher; role mapping verified for all 4 roles |
| Backend unavailable / network failure | Simulated `TypeError: Failed to fetch` during `getMe()` | **PASS** | Rejects cleanly without crashing; user stays unauthenticated |
| Cross-role login UI matrix (DEPANNEUR, MECHANIC, ADMIN) | Live browser UI login per role | **NOT TESTED** | Verified via backend tests (`test_login_returns_db_role_and_ignores_spoofed_role`), `RouteGuard` inspection, and Node script; UI tested directly with `DRIVER` |

---

## 3. Bugs Discovered

1. **Duplicate `/api/v1/api/v1/` path risk in `apiClient.js`**: If `VITE_API_BASE_URL` was configured with `/api/v1` included (e.g. `http://127.0.0.1:8000/api/v1`), `buildUrl()` previously only stripped trailing `/` and would prepend `/api/v1` a second time.
2. **Vite pre-bundle conflict (`504 Outdated Optimize Dep`) during concurrent SSR script + dev server**: Running `vite.createServer()` while `vite` dev server was already running invalidated `node_modules/.vite/deps`; resolved by restarting Vite with `--force`. (Not an application code bug.)

---

## 4. Fixes Applied

- Updated `src/services/api/apiClient.js` line 6:
  ```js
  const API_BASE_URL = RAW_API_BASE_URL.replace(/\/+$/, '').replace(/\/api\/v1$/, '');
  ```
  This guarantees `/api/v1` is never duplicated regardless of whether `VITE_API_BASE_URL` includes `/api/v1` or only the origin.

---

## 5. Files Modified (Part B Total)

- `.env.example` (created)
- `.gitignore` (added `.env`)
- `src/services/api/apiClient.js`
- `src/services/storage/storageService.js`
- `src/constants/roles.js`
- `src/features/auth/services/authService.js`
- `src/context/AuthContext.jsx`
- `src/features/auth/pages/LoginPage.jsx`
- `src/features/auth/pages/SignupPage.jsx`
- `src/features/auth/pages/SplashPage.jsx`
- `src/app/routes/RouteGuard.jsx`
- `src/app/layouts/AppLayout.jsx`
- `docs/PHASE_8_PART_B_VERIFICATION.md` (this report)

*(Note: `docs/PROJECT_CURRENT_STATUS.md` does not exist in the repository and was not created.)*

---

## 6. Remaining Issues

- **Signup `commune` field for professionals**: `SignupPage.jsx` captures `commune` for `Dépanneur` and `Mécanicien`, which is not accepted by `POST /api/v1/auth/register/` (`User` model does not store `commune`). Saving `commune` to `DepanneurProfile` / `MechanicProfile` belongs in the Depanneur/Mechanic profile integration phase (`PATCH /api/v1/depanneurs/me/` or `/mechanics/me/`).
- **Driver profile fields (`vehicle`) & `ProfileEditPage`**: Still local until Part C (Driver Integration).

---

## 7. WAMS Architecture Compatibility Assessment

### Can Authentication become an independent microservice?
**Yes — with targeted decoupling.** The frontend is already decoupled behind `/api/v1/auth/*` HTTP contracts, and SimpleJWT already issues stateless signed JWTs with `token_blacklist`. However, inside the Django monolith, `apps/accounts/` currently has **two coupling boundaries** that prevent immediate drop-in extraction without changes:

1. **Outbound coupling (`accounts` → `drivers`, `depanneurs`, `mechanics`)**:
   - `backend/apps/accounts/serializers.py` (`RegisterSerializer.create`) directly imports `DriverProfile`, `DepanneurProfile`, and `MechanicProfile` and creates them inside `transaction.atomic()`.
   - An independent Auth Service with its own `auth_db` will not have direct ORM access to those profile tables.
2. **Inbound coupling (other apps → `accounts`)**:
   - Business apps (`drivers`, `depanneurs`, `mechanics`, `service_requests`, `tracking`, `messaging`, `notifications`, `reviews`, `administration`) reference `settings.AUTH_USER_MODEL` via SQL `ForeignKey` / `OneToOneField` and import `apps.accounts.permissions` (`IsDriver`, `IsDepanneur`, `IsMechanic`, `IsAdmin`, `IsOwnerOrAdmin`).

### Frontend API calls depending on current auth structure
All frontend auth calls are isolated in `src/features/auth/services/authService.js` and `src/services/api/apiClient.js`:
- `POST /api/v1/auth/register/` → expects `{ access, refresh, user }`
- `POST /api/v1/auth/login/` → expects `{ access, refresh, user }`
- `POST /api/v1/auth/token/refresh/` → expects `{ access, refresh }`
- `POST /api/v1/auth/logout/` → expects `{ detail }`
- `GET /api/v1/auth/me/` → expects `UserPublic` (`id, email, full_name, phone, role, avatar, is_active, date_joined, updated_at`)

---

## 8. Future Changes Needed for Dedicated Authentication Service

1. **Decouple profile creation on registration**:
   - Remove direct `DriverProfile` / `DepanneurProfile` / `MechanicProfile` ORM imports from `RegisterSerializer.create()`.
   - Publish a RabbitMQ event (e.g. `user.registered` with `{ user_id, role, email, full_name, phone }`) via an outbox/`on_commit` publisher so the Profile/Provider service creates the corresponding profile asynchronously and idempotently (or lazy-create on first `/me/` profile fetch).
2. **Embed `role` and `email` in JWT claims & use asymmetric/shared verification**:
   - Customize SimpleJWT `TokenObtainPairSerializer` / `RefreshToken.for_user` to include `role` (and `is_active`) in JWT claims, and switch signing to RS256 (JWKS endpoint) or shared secret across Traefik/services so business microservices validate JWTs **statelessly** without querying `auth_db`.
3. **Replace cross-service `AUTH_USER_MODEL` ForeignKeys with `user_id` (`UUIDField`)**:
   - Business microservices store `user_id` UUIDs instead of SQL `ForeignKey(User)` constraints and authorize requests via JWT role claims (`HasRolePermission` reading `request.auth["role"]`).
4. **Route `/api/v1/auth/*` through Traefik**:
   - Configure Traefik to route `/api/v1/auth/*` to the Dedicated Auth Service (registered in Consul), preserving the exact `/api/v1/auth/*` contract.
5. **Keep unchanged to avoid breaking existing functionality**:
   - Keep the `/api/v1/auth/` URL paths, `{ access, refresh, user }` response shapes, `UserPublic` field names, and frontend `apiClient.js` + `authService.js` + `roles.js` contracts unchanged so the React frontend requires **zero changes** when Auth becomes a standalone microservice.

---

## 9. Final Status

**COMPLETE** — Part B (API Client & Authentication) is verified, all backend `apps.accounts` tests (`18/18`) and frontend production build (`vite build`) pass, and WAMS Dedicated Authentication Service compatibility is documented. Ready for user approval before starting Part C (Driver Integration).
