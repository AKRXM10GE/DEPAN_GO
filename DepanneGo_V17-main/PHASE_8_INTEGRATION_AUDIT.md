# PHASE 8 — INTEGRATION AUDIT (`DepanneGo`)

**Audit Date:** 2026-12-11  
**Scope:** Read-only inspection of React + Vite frontend (`src/`) and Django REST Framework backend (`backend/`).  
**Rule:** No source code was modified during this audit.

---

## 1. Frontend Architecture Summary

- **Stack & Build (`package.json`, `vite.config.js`)**:
  - React `18.3.1`, Vite `6.0.5`, `leaflet` `1.9.4`, `lucide-react` `0.468.0`.
  - No `react-router-dom` or `axios`; uses native `fetch` and custom React-state routing.
  - No `.env*` files exist at the frontend root (`import.meta.env.VITE_API_BASE_URL` is currently unset), and `vite.config.js` has no `/api` dev proxy.
- **State & Routing**:
  - `src/context/NavigationContext.jsx`: Holds `screen` (starts at `'splash'`) and `navHistory` in React state (not synced to browser URL).
  - `src/app/routes/routeConfig.js` & `RouteGuard.jsx`: `PUBLIC_ROUTES = ['splash', 'onboarding', 'login', 'signup']`. Role constants in `src/constants/roles.js` use French display strings: `'Conducteur'`, `'Dépanneur'`, `'Mécanicien'`, `'Administrateur'`.
  - `src/context/AuthContext.jsx`: Stores `isAuthenticated` (defaults to `true`), `role`, `authTokens`, `userProfile`, and `adminProfile`.
  - `src/context/AppDataContext.jsx`: Holds all domain data (`driverLocation`, `customPros`, `selectedProvider`, `favorites`, `problem`, `vehicleInput`, `issueDescription`, `trackingStep`, `activeRequestId`, `liveCountdownSec`, `historyList`, `messages`, `workerRequests`, `workerOnline`, `employees`, `selectedEmployeeId`) persisted under `localStorage` key `'depannego_final_v3'`.
- **Services**:
  - `src/services/api/apiClient.js`: Thin `fetch` wrapper reading `VITE_API_BASE_URL`, injecting `Authorization: Bearer <access>` from `storageService.getAuthTokens()`, with **no token refresh / 401 retry logic**.
  - `src/services/storage/storageService.js`: Manages `depannego_final_v3` and `depannego_auth_tokens` in `localStorage`.
  - `src/services/maps/osrmService.js`: Calls public `https://router.project-osrm.org/route/v1/driving/...` directly with an in-memory `routeCache`.
  - Feature services: `authService.js`, `driverService.js`, `depanneurService.js`, `mechanicService.js`, `adminService.js`.
- **Feature Modules (`src/features/`)**:
  - `auth/`: `SplashPage`, `OnboardingPage`, `LoginPage`, `SignupPage`.
  - `driver/`: `HomePage`, `GpsMapOnlyPage`, `ProvidersListPage`, `MechanicsListPage`, `ProviderDetailPage`, `LiveTrackingPage`, `ProviderCallPage`, `RequestPage`, `RequestConfirmPage`, `TrackingPage`, `ChatPage`, `RatingPage`, `HistoryPage`, `FavoritesPage`, `PaymentsPage`, `PrivacyPage`, `HelpPage`.
  - `depanneur/`: `DepanneurHomePage`, `DepanneurRequestsPage`, `DepanneurHistoryPage`, `DepanneurProfilePage`, `useDepanneurWorkspace`.
  - `mechanic/`: `MechanicHomePage`, `MechanicRequestsPage`, `MechanicHistoryPage`, `MechanicProfilePage`, `useMechanicWorkspace`.
  - `admin/`: `AdminDashboardPage`, `AdminEmployeesPage`, `AdminSearchPage`, `AdminEmployeeDetailPage`, `AdminPerformancePage`, `AdminEmployeeAddPage`, `AdminEmployeeEditPage`, `AdminHistoryPage`, `AdminProfilePage`.
  - `shared/`: `NotificationsPage`, `ProfilePage`, `ProfileEditPage`.

---

## 2. Backend API Summary

- **Base & Auth (`backend/config/settings/base.py`, `backend/config/urls.py`)**:
  - All endpoints live under `/api/v1/`.
  - JWT via SimpleJWT: `ACCESS_TOKEN_LIFETIME = 30m`, `REFRESH_TOKEN_LIFETIME = 7d`, `ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True`, `AUTH_HEADER_TYPES = ("Bearer",)`.
  - `CORS_ALLOWED_ORIGINS` defaults to `["http://localhost:5173", "http://127.0.0.1:5173"]` with `CORS_ALLOW_CREDENTIALS = True`.
  - **Roles**: `DRIVER`, `DEPANNEUR`, `MECHANIC`, `ADMIN`.
  - **Pagination**: `AdminPagination`, `MessagePagination`, `NotificationPagination`, `ReviewPagination` return `{ count, next, previous, results }` (`page_size = 20`, max `100`). Public lists (`depanneurs/`, `mechanics/`, `services/`, `driver/requests/`, `depanneur/requests/`, `mechanic/requests/`, `messaging/conversations/`) return **unpaginated arrays**.
- **Endpoint Groups**:
  - **Health**: `GET /api/v1/health/`
  - **Auth (`/api/v1/auth/`)**: `POST register/`, `POST login/`, `POST token/refresh/`, `POST logout/`, `GET|PATCH me/`
  - **Profiles**: `GET|PATCH /api/v1/drivers/me/`, `GET|PATCH /api/v1/depanneurs/me/`, `GET /api/v1/depanneurs/`, `GET /api/v1/depanneurs/<id>/`, `GET|PATCH /api/v1/mechanics/me/`, `GET /api/v1/mechanics/`, `GET /api/v1/mechanics/<id>/`
  - **Catalog**: `GET /api/v1/services/`, `GET /api/v1/services/<id>/`, `GET /api/v1/providers/<provider_id>/services/`
  - **Service Requests**:
    - Driver: `GET|POST /api/v1/driver/requests/`, `GET /api/v1/driver/requests/history/`, `GET /api/v1/driver/requests/<id>/`, `POST /api/v1/driver/requests/<id>/cancel/`
    - Depanneur: `GET /api/v1/depanneur/requests/`, `PATCH /api/v1/depanneur/requests/<id>/status/`, `GET /api/v1/depanneur/history/`
    - Mechanic: `GET /api/v1/mechanic/requests/`, `PATCH /api/v1/mechanic/requests/<id>/status/`, `PATCH /api/v1/mechanic/requests/<id>/diagnostic/`, `GET /api/v1/mechanic/history/`
  - **Tracking**: `GET /api/v1/tracking/<request_id>/`, `POST /api/v1/tracking/<request_id>/location/`, `GET /api/v1/tracking/<request_id>/locations/`
  - **Messaging**: `GET /api/v1/messaging/conversations/`, `GET /api/v1/messaging/conversations/<id>/`, `GET|POST /api/v1/messaging/conversations/<id>/messages/`, `POST /api/v1/messaging/conversations/<id>/read/`, `GET /api/v1/messaging/unread-count/`
  - **Notifications**: `GET /api/v1/notifications/`, `GET /api/v1/notifications/unread-count/`, `POST /api/v1/notifications/read-all/`, `POST /api/v1/notifications/<id>/read/`, `DELETE /api/v1/notifications/<id>/`
  - **Reviews**: `POST /api/v1/reviews/`, `GET /api/v1/reviews/me/`, `GET /api/v1/reviews/providers/<provider_id>/`, `GET /api/v1/reviews/<id>/`
  - **Admin (`/api/v1/admin/`)**: `dashboard/stats/`, `dashboard/activity/`, `users/`, `users/<id>/`, `users/<id>/status/`, `professionals/`, `professionals/pending/`, `professionals/<id>/`, `professionals/<id>/(approve|reject|suspend)/`, `requests/`, `requests/<id>/`, `reviews/`, `reviews/<id>/` (`GET`, `DELETE`)

---

## 3. Existing Mock Data & Demo Mode Locations

1. **`src/context/AuthContext.jsx`**:
   - `const [isAuthenticated, setIsAuthenticated] = useState(true);` — treats every visitor as logged in by default without a token.
   - Default `userProfile` (`Amine Benali`, `amine.driver@depannego.dz`) and `adminProfile` (`Karim Admin`, `admin@depannego.dz`).
2. **`src/components/layout/AppLayout.jsx`**:
   - "CHANGER D’ESPACE" role-switcher in both desktop sidebar and mobile drawer calls `setRole(r)` + `navigateByRole(r)` directly without authentication.
3. **`src/services/api/mockData.js`**:
   - `DEPANNAGE_PROVIDERS` (`dep-1`..`dep-4`), `MECHANIC_PROVIDERS` (`mec-1`..`mec-4`), `ALL_PROVIDERS`, `INITIAL_WORKER_REQUESTS`, `INITIAL_EMPLOYEES`, `DEFAULT_USER_AVATAR`, `DEFAULT_ADMIN_AVATAR`.
4. **`src/context/AppDataContext.jsx`**:
   - Pre-populates `favorites`, `historyList`, `workerRequests`, `employees`, `activeRequestId: '#DG-0142'`, `trackingStep: 2`, `liveCountdownSec: 342`.
   - `createPro()` generates fake `pro-${Date.now()}` providers with random coordinates.
5. **Fallback branches in feature services**:
   - `authService.js`, `driverService.js`, `depanneurService.js`, `mechanicService.js`, `adminService.js` all check `if (apiClient.isApiConfigured())` and otherwise return synthetic `{ ok: true, ... }` or resolve locally.
6. **Hardcoded page data**:
   - `src/features/driver/pages/ChatPage.jsx`: 800ms `setTimeout` simulated auto-reply.
   - `src/features/shared/NotificationsPage.jsx`: 2 hardcoded notification cards.
   - `src/features/driver/pages/TrackingPage.jsx`: Hardcoded diagnostic text (`"Système électrique vérifié - Alternateur 14.1V"`).
   - `src/features/depanneur/pages/DepanneurHistoryPage.jsx` & `DepanneurProfilePage.jsx`: Hardcoded `HISTORY_ITEMS` and stats (`4.9`, `148`, `98%`, `'Zineddine Nabach'`).
   - `src/features/mechanic/pages/MechanicHistoryPage.jsx` & `MechanicProfilePage.jsx`: Hardcoded `HISTORY_ITEMS` and stats (`4.9`, `148`, `98%`, `'Rafik Diagnostic'`).
   - `src/features/depanneur/hooks/useDepanneurWorkspace.js` & `src/features/mechanic/hooks/useMechanicWorkspace.js`: Hardcode `selfProvider` to `DEPANNAGE_PROVIDERS[0]` / `MECHANIC_PROVIDERS[0]`.
   - `src/features/admin/pages/AdminDashboardPage.jsx`: Hardcoded `37`, `140:15:00`, `103:15:00`, and `employees.length + 100`.

---

## 4. Frontend-to-Backend Integration Matrix

| Domain | Frontend File(s) | Current Frontend Behavior / Call | Actual Backend Endpoint | Status |
| :--- | :--- | :--- | :--- | :--- |
| Login | `authService.js` | `POST /auth/login/` (mismatch path & body) | `POST /api/v1/auth/login/` | Mismatch |
| Register | `authService.js` | `POST /auth/register/` (missing `password_confirm`, wrong `role`) | `POST /api/v1/auth/register/` | Mismatch |
| Refresh | `apiClient.js` | None | `POST /api/v1/auth/token/refresh/` | Missing |
| Logout | `authService.js` | Clears localStorage only | `POST /api/v1/auth/logout/` | Missing API call |
| Current User | `AuthContext.jsx` | LocalStorage only | `GET / PATCH /api/v1/auth/me/` | Missing |
| Driver Profile | `ProfilePage.jsx`, `ProfileEditPage.jsx` | Local `userProfile.vehicle` | `GET / PATCH /api/v1/drivers/me/` | Missing |
| Providers List | `useDriverProviders.js` | `DEPANNAGE_PROVIDERS` / `MECHANIC_PROVIDERS` | `GET /api/v1/depanneurs/`, `GET /api/v1/mechanics/` | Missing |
| Service Catalog | `mockData.js` (`services: string[]`) | Static strings on provider | `GET /api/v1/services/`, `GET /api/v1/providers/<id>/services/` | Missing |
| Create Request | `driverService.js`, `ProviderDetailPage.jsx`, `RequestPage.jsx` | `POST /driver/requests/` (wrong body) or local-only for Depanneur | `POST /api/v1/driver/requests/` | Mismatch / Partial |
| Driver Requests & History | `HistoryPage.jsx`, `AppDataContext.jsx` | Static `historyList` | `GET /api/v1/driver/requests/`, `GET /api/v1/driver/requests/history/`, `GET /api/v1/driver/requests/<id>/`, `POST .../cancel/` | Missing |
| Tracking & GPS | `LiveTrackingPage.jsx`, `TrackingPage.jsx` | Countdown timer + local step clicks | `GET /api/v1/tracking/<id>/`, `POST /api/v1/tracking/<id>/location/` | Missing |
| Messaging | `ChatPage.jsx` | Local `messages` + `setTimeout` reply | `GET /api/v1/messaging/conversations/`, `.../messages/`, `.../read/`, `unread-count/` | Missing |
| Notifications | `NotificationsPage.jsx` | 2 hardcoded cards | `GET /api/v1/notifications/`, `unread-count/`, `read-all/`, `<id>/read/`, `DELETE` | Missing |
| Reviews | `driverService.js`, `RatingPage.jsx` | `POST /driver/requests/<id>/rating/` | `POST /api/v1/reviews/`, `GET /api/v1/reviews/providers/<id>/` | Mismatch |
| Depanneur Workspace | `depanneurService.js`, `useDepanneurWorkspace.js` | `PATCH /depanneur/availability/`, `PATCH /depanneur/requests/<id>/` | `GET/PATCH /api/v1/depanneurs/me/`, `GET /api/v1/depanneur/requests/`, `PATCH .../status/`, `GET /api/v1/depanneur/history/` | Mismatch |
| Mechanic Workspace | `mechanicService.js`, `useMechanicWorkspace.js` | `PATCH /mechanic/availability/`, `PATCH /mechanic/requests/<id>/` | `GET/PATCH /api/v1/mechanics/me/`, `GET /api/v1/mechanic/requests/`, `PATCH .../status/`, `PATCH .../diagnostic/`, `GET /api/v1/mechanic/history/` | Mismatch |
| Admin Dashboard & Mgmt | `adminService.js`, `src/features/admin/*` | `POST /admin/reports/weekly/export/`, `POST /admin/employees/reset-password/`, local `employees` | `GET /api/v1/admin/dashboard/stats/`, `dashboard/activity/`, `users/`, `professionals/`, `requests/`, `reviews/` | Mismatch / Missing |

---

## 5. Missing or Incompatible Fields

1. **API Prefix**: Frontend calls `/auth/login/` etc., whereas backend mounts all routes under `/api/v1/` (unless `VITE_API_BASE_URL` includes `/api/v1`; normalizing `VITE_API_BASE_URL` to origin `http://127.0.0.1:8000` and prefixing `/api/v1` or documenting the convention clearly is essential).
2. **Role Values**: Frontend uses `'Conducteur'`, `'Dépanneur'`, `'Mécanicien'`, `'Administrateur'`. Backend uses `'DRIVER'`, `'DEPANNEUR'`, `'MECHANIC'`, `'ADMIN'`. A bidirectional mapper (`toBackendRole` / `toFrontendRole` or canonicalizing internal roles while preserving UI labels) is required.
3. **Auth Payloads**:
   - Login response: Frontend expects `{ tokens, role, name, email }`; backend returns `{ access, refresh, user: { id, email, full_name, phone, role, avatar, ... } }`.
   - Register request: Frontend sends `{ name, email, password, phone, commune, role }`; backend requires `{ email, password, password_confirm, full_name, phone, role }` (`password_confirm` missing, `name` vs `full_name`).
4. **Provider Fields**:
   - Frontend expects `{ id, type, name, job, vehicle, license, city, address, distance, eta, rating, reviewsCount, price, phone, phoneDisplay, available, initials, photo, coords: [lat, lng], services, bio }`.
   - Backend returns `{ id, business_name, phone, description, truck_type, vehicle_description, license_number (me only), commune, city, address, latitude, longitude, price_per_km, base_price, is_available, is_online, rating_average, total_reviews, allows_direct_request }`.
   - Frontend `allows_direct_request` for mechanics was approximated by array index (`idx < 2`) instead of reading `provider.allows_direct_request` from backend!
5. **Service Request Creation & Status**:
   - Frontend sends `{ providerId, vehicle, problem, description, location, coords }`.
   - Backend requires `{ provider_type: 'DEPANNEUR'|'MECHANIC', provider_id, problem_type: 'BATTERY'|'ENGINE'|'TIRE'|'FUEL'|'OTHER', vehicle_label, issue_description, pickup_latitude, pickup_longitude, pickup_address }`.
   - Backend calculates `price_dzd` server-side; frontend must not send or override `price`.
   - Backend statuses are uppercase (`PENDING`, `ACCEPTED`, `REFUSED`, `EN_ROUTE`, `VEHICLE_PICKED_UP`, `AT_GARAGE`, `REPAIRING`, `COMPLETED`, `CANCELLED`), whereas frontend uses lowercase (`pending`, `accepted`, `refused`).
6. **Tracking Steps**:
   - Backend `TrackingEvent` uses `step_index` and `step_label` (and `current_status`), plus `latest_provider_location: { latitude, longitude }`. Frontend `TrackingPage` uses local 0-6 `trackingStep` indices.
7. **Admin Endpoints**:
   - Frontend `adminService.js` references `/admin/reports/weekly/export/` and `/admin/employees/reset-password/`, neither of which exists in the backend. Backend provides `dashboard/stats/`, `dashboard/activity/`, `users/`, `professionals/` (with `approve`/`reject`/`suspend`), `requests/`, and `reviews/`.

---

## 6. Authentication Integration Gaps

1. **`isAuthenticated` defaults to `true`** in `AuthContext.jsx` (bypasses login on boot).
2. **No session hydration on startup**: App never calls `GET /api/v1/auth/me/` when tokens exist in `localStorage`.
3. **No access token refresh**: `apiClient.js` does not intercept `401 Unauthorized`, does not call `POST /api/v1/auth/token/refresh/`, and has no single-flight refresh lock to prevent concurrent refresh calls (critical because `ROTATE_REFRESH_TOKENS = True` + `BLACKLIST_AFTER_ROTATION = True` means a second parallel refresh with the old token will fail with 401/token_not_valid!).
4. **Logout does not call backend**: `POST /api/v1/auth/logout/` with `{ refresh }` is never called, leaving refresh tokens unblacklisted. Also, `depannego_final_v3` is not cleared on logout, leaking previous user state.
5. **Dev role-switcher in `AppLayout.jsx`**: Allows switching between `DRIVER`, `DEPANNEUR`, `MECHANIC`, `ADMIN` in-place without logging in as a user with that role.
6. **Login/Signup UI forms**: `SignupPage` needs `password_confirm` (or client-side confirmation/mapping matching backend validation) and must not send `ADMIN` or expect `commune` to be saved on `User` (commune belongs on professional profile `PATCH /depanneurs/me/` or `/mechanics/me/`).

---

## 7. Risks and Proposed Solutions

| Risk | Impact | Proposed Solution |
| :--- | :--- | :--- |
| **Concurrent 401 token refresh race** | With `ROTATE_REFRESH_TOKENS = True` & `BLACKLIST_AFTER_ROTATION = True`, two simultaneous `401` responses refreshing the same token will blacklist the first and fail the second, logging the user out unexpectedly. | Implement a module-level `refreshPromise` singleton in `apiClient.js` so concurrent `401`s await the same `POST /api/v1/auth/token/refresh/` call, update tokens atomically, and retry original requests once. |
| **Decimal strings & null coordinates from Django** | DRF serializes `DecimalField` (`latitude`, `longitude`, `base_price`, `price_per_km`, `price_dzd`, `rating_average`) as strings or `null` (newly registered providers have `null` lat/lng). Leaflet `L.latLng` / `.toFixed()` will crash if passed `null` or unparsed strings. | Build explicit adapter/normalizer functions (`normalizeProvider`, `normalizeRequest`, etc.) that safely parse `Number()` with fallback defaults (`ALGIERS_CENTER` on map if coords are `null`). |
| **Mixed paginated vs array responses** | Some endpoints return `[...]` and others return `{ count, next, previous, results }`. | Handle both shapes cleanly in service helpers (`Array.isArray(res) ? res : res?.results || []`). |
| **Role mismatch (`Conducteur` vs `DRIVER`)** | UI labels, CSS/badge checks, and route guards use French strings while backend returns English enum codes. | Keep UI display labels unchanged, introduce a central `roleMapper` (`DRIVER <-> Conducteur`, etc.), and normalize user roles consistently on auth hydration. |
| **Unapproved providers & `allows_direct_request`** | Newly registered Depanneurs/Mechanics start as `PENDING` and have `allows_direct_request=False` or incomplete profiles (`latitude=null`). | Surface clear approval status banners on Depanneur/Mechanic workspaces (`PENDING`/`REJECTED`/`SUSPENDED`), and respect `provider.allows_direct_request` on `ProviderDetailPage`. |
| **Polling intervals causing excessive requests** | GPS tracking, active request status, unread messages, and notifications require polling. | Poll only on relevant mounted screens with `clearInterval` cleanup on unmount/terminal status and `document.visibilityState === 'visible'` guards. |

---

## 8. Recommended Implementation Order

1. **Step 1 — Environment & API Client (`Part B`)**:
   - Add `.env.example` / `.env` with `VITE_API_BASE_URL=http://127.0.0.1:8000`.
   - Upgrade `apiClient.js` with `/api/v1` path handling, single-flight JWT refresh on `401`, and automatic auth clearing on refresh failure.
2. **Step 2 — Auth & Route Guards (`Part B`)**:
   - Remove Demo Mode (`isAuthenticated` defaults to `false`), hydrate session via `GET /api/v1/auth/me/` on boot, integrate `login`, `register`, `logout`, `me` update, and remove/gate the unauthenticated role-switcher in `AppLayout.jsx`.
3. **Step 3 — Driver Integration (`Part C`)**:
   - Connect `drivers/me/`, `depanneurs/` & `mechanics/` public listings, `services/` & `providers/<id>/services/`, `driver/requests/` (creation, active, history, detail, cancel), `tracking/<id>/` polling on Leaflet maps, `messaging/` (conversations, messages, unread count), `notifications/`, and `reviews/` creation.
4. **Step 4 — Depanneur & Mechanic Workspaces**:
   - Connect `depanneurs/me/` & `mechanics/me/` (online/availability toggles, profile edit, approval status), `requests/`, `status/` transitions, `diagnostic/`, `history/`, `tracking/<id>/location/` GPS submission, messaging, and notifications.
5. **Step 5 — Admin Dashboard & Platform Management**:
   - Connect `admin/dashboard/stats/`, `admin/dashboard/activity/`, `admin/users/`, `admin/professionals/` (pending, approve/reject/suspend), `admin/requests/`, and `admin/reviews/` moderation.
6. **Step 6 — End-to-End Verification & Deployment Config**:
   - Verify `npm run build`, live frontend-to-backend flows across all 4 roles, and production environment/CORS/Vite build settings.
