"""Consul registration, deregistration, and service discovery utility for api-service."""
import json
import logging
import os
import random
import socket
import time
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)


def _consul_base_url() -> str:
    return os.getenv("CONSUL_HTTP_ADDR", "").strip().rstrip("/")


def build_consul_registration() -> dict:
    service_name = os.getenv("CONSUL_SERVICE_NAME", "api-service").strip() or "api-service"
    instance_id = os.getenv("INSTANCE_ID", "").strip() or socket.gethostname()
    service_id = os.getenv("CONSUL_SERVICE_ID", f"{service_name}-{instance_id}").strip()
    service_address = os.getenv("SERVICE_ADDRESS", "127.0.0.1").strip()
    service_port = int(os.getenv("SERVICE_PORT", "8001"))
    health_check_url = (
        os.getenv("HEALTH_CHECK_URL", "").strip()
        or f"http://{service_address}:{service_port}/api/v1/health/"
    )

    raw_tags = os.getenv("TRAEFIK_TAGS", "").strip()
    if raw_tags:
        tags = [t.strip() for t in raw_tags.split("|") if t.strip()]
    else:
        tags = [
            "traefik.enable=true",
            "traefik.http.routers.api-service.rule=PathPrefix(`/api/v1`)",
            "traefik.http.routers.api-service.entrypoints=web",
            "traefik.http.routers.api-service.priority=50",
        ]

    return {
        "ID": service_id,
        "Name": service_name,
        "Address": service_address,
        "Port": service_port,
        "Tags": tags,
        "Meta": {"instance_id": instance_id},
        "Check": {
            "HTTP": health_check_url,
            "Interval": os.getenv("CONSUL_CHECK_INTERVAL", "10s"),
            "Timeout": os.getenv("CONSUL_CHECK_TIMEOUT", "3s"),
            "DeregisterCriticalServiceAfter": "1m",
        },
    }


def register_in_consul(*, max_attempts: int = 30, retry_delay: float = 2.0) -> str | None:
    consul_url = _consul_base_url()
    if not consul_url:
        return None

    payload = build_consul_registration()
    data = json.dumps(payload).encode("utf-8")
    url = f"{consul_url}/v1/agent/service/register"

    for attempt in range(1, max_attempts + 1):
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="PUT",
        )
        try:
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                if 200 <= resp.status < 300:
                    logger.info(
                        "Registered %s (%s:%s) in Consul",
                        payload["ID"],
                        payload["Address"],
                        payload["Port"],
                    )
                    return payload["ID"]
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.warning(
                "Consul registration attempt %s/%s failed (%s)",
                attempt,
                max_attempts,
                exc,
            )
        if attempt < max_attempts:
            time.sleep(retry_delay)

    raise RuntimeError(f"Failed to register service {payload['ID']} in Consul at {consul_url}.")


def deregister_from_consul(service_id: str | None) -> None:
    consul_url = _consul_base_url()
    if not consul_url or not service_id:
        return
    url = f"{consul_url}/v1/agent/service/deregister/{service_id}"
    req = urllib.request.Request(url, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=3.0):
            logger.info("Deregistered %s from Consul", service_id)
    except Exception as exc:
        logger.warning("Consul deregistration failed for %s: %s", service_id, exc)


def discover_service_url(service_name: str, *, timeout: float = 1.0) -> str | None:
    """Resolve a healthy passing instance URL from Consul without hardcoded IPs."""
    consul_url = _consul_base_url()
    if not consul_url:
        return None

    url = f"{consul_url}/v1/health/service/{service_name}?passing=true"
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            entries = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        logger.warning("Consul lookup failed for %s: %s", service_name, exc)
        return None

    candidates = []
    for entry in entries or []:
        svc = entry.get("Service") or {}
        node = entry.get("Node") or {}
        address = (svc.get("Address") or node.get("Address") or "").strip()
        port = svc.get("Port")
        if address and port:
            candidates.append(f"http://{address}:{port}")

    if not candidates:
        return None
    return random.choice(candidates)
