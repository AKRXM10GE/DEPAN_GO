#!/bin/sh
set -eu

CONSUL_ADDR="${CONSUL_HTTP_ADDR:-}"
SERVICE_NAME="${CONSUL_SERVICE_NAME:-frontend}"
INSTANCE_ID="${INSTANCE_ID:-$(hostname)}"
SERVICE_ID="${CONSUL_SERVICE_ID:-${SERVICE_NAME}-${INSTANCE_ID}}"
SERVICE_ADDRESS="${SERVICE_ADDRESS:-frontend}"
SERVICE_PORT="${SERVICE_PORT:-80}"
HEALTH_URL="${HEALTH_CHECK_URL:-http://${SERVICE_ADDRESS}:${SERVICE_PORT}/healthz}"

deregister_service() {
    if [ -n "$CONSUL_ADDR" ]; then
        curl -fsS --connect-timeout 3 --max-time 5 -X PUT "${CONSUL_ADDR%/}/v1/agent/service/deregister/${SERVICE_ID}" >/dev/null 2>&1 || true
    fi
}

register_service() {
    if [ -z "$CONSUL_ADDR" ]; then
        return 0
    fi
    payload=$(cat <<EOF
{
  "ID": "${SERVICE_ID}",
  "Name": "${SERVICE_NAME}",
  "Address": "${SERVICE_ADDRESS}",
  "Port": ${SERVICE_PORT},
  "Tags": [
    "traefik.enable=true",
    "traefik.http.routers.frontend.rule=PathPrefix(\`/\`)",
    "traefik.http.routers.frontend.entrypoints=web",
    "traefik.http.routers.frontend.priority=10"
  ],
  "Meta": {"instance_id": "${INSTANCE_ID}"},
  "Check": {
    "HTTP": "${HEALTH_URL}",
    "Interval": "10s",
    "Timeout": "3s",
    "DeregisterCriticalServiceAfter": "1m"
  }
}
EOF
)
    attempt=1
    while [ "$attempt" -le 30 ]; do
        if curl -fsS --connect-timeout 3 --max-time 5 -X PUT -H "Content-Type: application/json" -d "$payload" "${CONSUL_ADDR%/}/v1/agent/service/register" >/dev/null 2>&1; then
            echo "Registered ${SERVICE_ID} (${SERVICE_ADDRESS}:${SERVICE_PORT}) in Consul"
            return 0
        fi
        echo "Waiting for Consul to register ${SERVICE_ID} (${attempt}/30)..."
        attempt=$((attempt + 1))
        sleep 2
    done
    echo "Failed to register ${SERVICE_ID} in Consul" >&2
    return 1
}

nginx -g "daemon off;" &
NGINX_PID=$!

trap 'deregister_service; kill -TERM "$NGINX_PID" 2>/dev/null || true; wait "$NGINX_PID" || true; exit 0' TERM INT

if [ "${CONSUL_ENABLED:-True}" = "True" ] || [ "${CONSUL_ENABLED:-True}" = "true" ]; then
    register_service
fi

wait "$NGINX_PID"
deregister_service
