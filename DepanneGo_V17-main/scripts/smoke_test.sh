#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost}"
BASE_URL="${BASE_URL%/}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@depannego.dz}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-AdminStrongPass123!}"
RUN_TAG="$(date +%s)"
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || command -v python)}"

DRIVER_EMAIL="smoke.driver.${RUN_TAG}@depannego.local"
DEP_EMAIL="smoke.dep.${RUN_TAG}@depannego.local"
USER_PASS="StrongPass123!"

json_get() {
    "$PYTHON_BIN" -c '
import json, sys
data = json.load(sys.stdin)
cur = data
for part in sys.argv[1].split("."):
    if part == "":
        continue
    if isinstance(cur, list):
        cur = cur[int(part)]
    else:
        cur = cur[part]
if isinstance(cur, (dict, list)):
    print(json.dumps(cur))
else:
    print(cur)
' "$1"
}

api_call() {
    local method="$1"
    local path="$2"
    local token="${3:-}"
    local body="${4:-}"
    local url="${BASE_URL}${path}"

    local args=(-sS -w "\n%{http_code}" -X "$method" "$url" -H "Accept: application/json")
    if [ -n "$token" ]; then
        args+=(-H "Authorization: Bearer ${token}")
    fi
    if [ -n "$body" ]; then
        args+=(-H "Content-Type: application/json" -d "$body")
    fi

    local raw
    raw="$(curl "${args[@]}")"
    HTTP_STATUS="$(printf '%s' "$raw" | tail -n1)"
    HTTP_BODY="$(printf '%s' "$raw" | sed '$d')"
}

assert_status() {
    local expected="$1"
    local label="$2"
    if [ "$HTTP_STATUS" != "$expected" ]; then
        echo "FAIL [${label}]: expected HTTP ${expected}, got ${HTTP_STATUS}" >&2
        echo "$HTTP_BODY" >&2
        exit 1
    fi
}

echo "=== DepanneGo Microservices End-to-End Smoke Test (${BASE_URL}) ==="

# 1. Health & JWKS via Traefik
api_call GET "/api/v1/health/"
assert_status 200 "api-service health"
echo "[OK] /api/v1/health/ -> $(printf '%s' "$HTTP_BODY" | json_get status)"

api_call GET "/api/v1/auth/.well-known/jwks.json"
assert_status 200 "auth-service JWKS"
echo "[OK] /api/v1/auth/.well-known/jwks.json"

# 2. Register Driver and Depanneur on auth-service via Traefik
api_call POST "/api/v1/auth/register/" "" "{\"email\":\"${DRIVER_EMAIL}\",\"password\":\"${USER_PASS}\",\"password_confirm\":\"${USER_PASS}\",\"full_name\":\"Smoke Driver\",\"phone\":\"+213555000101\",\"role\":\"DRIVER\"}"
assert_status 201 "register driver"
DRIVER_TOKEN="$(printf '%s' "$HTTP_BODY" | json_get access)"
echo "[OK] Registered driver ${DRIVER_EMAIL}"

api_call POST "/api/v1/auth/register/" "" "{\"email\":\"${DEP_EMAIL}\",\"password\":\"${USER_PASS}\",\"password_confirm\":\"${USER_PASS}\",\"full_name\":\"Smoke Depanneur\",\"phone\":\"+213555000202\",\"role\":\"DEPANNEUR\"}"
assert_status 201 "register depanneur"
DEP_TOKEN="$(printf '%s' "$HTTP_BODY" | json_get access)"
echo "[OK] Registered depanneur ${DEP_EMAIL}"

# 3. Wait for Depanneur profile in api-service (RabbitMQ sync or lazy replica creation)
DEP_PROFILE_ID=""
for i in $(seq 1 15); do
    api_call GET "/api/v1/depanneurs/me/" "$DEP_TOKEN"
    if [ "$HTTP_STATUS" = "200" ]; then
        DEP_PROFILE_ID="$(printf '%s' "$HTTP_BODY" | json_get id)"
        break
    fi
    sleep 1
done
if [ -z "$DEP_PROFILE_ID" ]; then
    echo "FAIL: Depanneur profile was not synced to api-service" >&2
    exit 1
fi
echo "[OK] Depanneur synced in api-service (profile_id=${DEP_PROFILE_ID})"

# 4. Admin login + approve Depanneur
api_call POST "/api/v1/auth/login/" "" "{\"email\":\"${ADMIN_EMAIL}\",\"password\":\"${ADMIN_PASSWORD}\"}"
assert_status 200 "admin login (create admin first via create_initial_admin if missing)"
ADMIN_TOKEN="$(printf '%s' "$HTTP_BODY" | json_get access)"

api_call POST "/api/v1/admin/professionals/${DEP_PROFILE_ID}/approve/" "$ADMIN_TOKEN" "{\"reason\":\"Smoke test approval\"}"
assert_status 200 "admin approve depanneur"
echo "[OK] Admin approved depanneur ${DEP_PROFILE_ID}"

# 5. Depanneur goes online & available with coordinates
api_call PATCH "/api/v1/depanneurs/me/" "$DEP_TOKEN" "{\"business_name\":\"Smoke Tow DZ\",\"city\":\"Algiers\",\"latitude\":\"36.753800\",\"longitude\":\"3.058800\",\"is_available\":true,\"is_online\":true,\"allows_direct_request\":true,\"price_per_km\":\"150.00\",\"base_price\":\"1500.00\"}"
assert_status 200 "depanneur go online"
echo "[OK] Depanneur online & available"

# 6. Driver creates a ServiceRequest
api_call POST "/api/v1/driver/requests/" "$DRIVER_TOKEN" "{\"provider_type\":\"DEPANNEUR\",\"provider_id\":\"${DEP_PROFILE_ID}\",\"problem_type\":\"TIRE\",\"vehicle_label\":\"Renault Clio\",\"issue_description\":\"Flat tire smoke test\",\"pickup_latitude\":\"36.752000\",\"pickup_longitude\":\"3.042000\",\"pickup_address\":\"Alger Centre\"}"
assert_status 201 "driver create request"
REQ_ID="$(printf '%s' "$HTTP_BODY" | json_get id)"
REQ_REF="$(printf '%s' "$HTTP_BODY" | json_get reference_code)"
echo "[OK] Created ServiceRequest ${REQ_REF} (${REQ_ID})"

# 7. Depanneur transitions request statuses through COMPLETED
for next_status in ACCEPTED EN_ROUTE COMPLETED; do
    api_call PATCH "/api/v1/depanneur/requests/${REQ_ID}/status/" "$DEP_TOKEN" "{\"status\":\"${next_status}\",\"note\":\"Smoke ${next_status}\"}"
    assert_status 200 "status -> ${next_status}"
done
echo "[OK] Completed full status lifecycle -> COMPLETED"

# 8. Driver sends a chat message
api_call GET "/api/v1/messaging/conversations/" "$DRIVER_TOKEN"
assert_status 200 "list conversations"
CONV_ID="$(printf '%s' "$HTTP_BODY" | "$PYTHON_BIN" -c '
import json, sys
data = json.load(sys.stdin)
items = data.get("results", data) if isinstance(data, dict) else data
target = sys.argv[1]
for item in items:
    if str(item.get("service_request_id")) == target:
        print(item["id"])
        break
' "$REQ_ID")"
if [ -z "$CONV_ID" ]; then
    echo "FAIL: Conversation for ${REQ_ID} not found" >&2
    exit 1
fi

api_call POST "/api/v1/messaging/conversations/${CONV_ID}/messages/" "$DRIVER_TOKEN" "{\"content\":\"Thanks for the quick roadside assistance!\"}"
assert_status 201 "send message"
echo "[OK] Sent chat message in conversation ${CONV_ID}"

# 9. Driver submits review
api_call POST "/api/v1/reviews/" "$DRIVER_TOKEN" "{\"service_request_id\":\"${REQ_ID}\",\"rating\":5,\"comment\":\"Service impeccable\"}"
assert_status 201 "create review"
echo "[OK] Created 5-star review"

# 10. Verify async RabbitMQ notifications received via notification-service (through Traefik)
NOTIF_COUNT=0
for i in $(seq 1 20); do
    api_call GET "/api/v1/notifications/" "$DRIVER_TOKEN"
    assert_status 200 "driver notifications"
    NOTIF_COUNT="$(printf '%s' "$HTTP_BODY" | json_get count)"
    if [ "$NOTIF_COUNT" -ge 1 ]; then
        break
    fi
    sleep 1
done
if [ "$NOTIF_COUNT" -lt 1 ]; then
    echo "FAIL: Driver did not receive notifications from notification-service" >&2
    exit 1
fi
echo "[OK] Driver notifications count in notification-service: ${NOTIF_COUNT}"

# 11. Verify Consul discovery from api-service -> notification-service via admin dashboard stats
api_call GET "/api/v1/admin/dashboard/stats/" "$ADMIN_TOKEN"
assert_status 200 "admin dashboard stats"
printf '%s' "$HTTP_BODY" | "$PYTHON_BIN" -c '
import json, sys
data = json.load(sys.stdin)
notif = data["notifications"]
assert notif.get("available", True) is True, f"notification-service unavailable via Consul: {notif}"
assert notif["total_notifications"] >= 1, f"expected >= 1 notifications, got {notif}"
print("[OK] Admin dashboard stats via Consul -> notification-service:", notif)
'

# 12. Verify Load Balancing across api-1 and api-2 via X-Instance header
echo "Checking Traefik load balancing across api-service instances:"
SEEN_INSTANCES=""
for i in $(seq 1 8); do
    inst="$(curl -sS -D - -o /dev/null "${BASE_URL}/api/v1/services/" | grep -i '^X-Instance:' | tr -d '\r' | awk '{print $2}')"
    echo "  Call ${i}: X-Instance=${inst}"
    SEEN_INSTANCES="${SEEN_INSTANCES} ${inst}"
done

if ! printf '%s' "$SEEN_INSTANCES" | grep -q "api-1" || ! printf '%s' "$SEEN_INSTANCES" | grep -q "api-2"; then
    echo "WARN: Did not observe both api-1 and api-2 in X-Instance headers (${SEEN_INSTANCES})." >&2
    exit 1
fi

echo "=== ALL PHASE 7 SMOKE CHECKS PASSED ==="
