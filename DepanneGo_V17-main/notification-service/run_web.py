"""Production entrypoint for notification-service: migrations, Gunicorn, and Consul lifecycle."""
import logging
import os
import signal
import subprocess
import sys
import time

from apps.notifications.consul_support import deregister_from_consul, register_in_consul

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(message)s")
logger = logging.getLogger("notification-service.runner")


def _run_migrations_with_retry() -> None:
    for attempt in range(1, 20):
        proc = subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=False)
        if proc.returncode == 0:
            return
        logger.warning("Database not ready for migrations (attempt %s/20); retrying in 2s...", attempt)
        time.sleep(2)
    raise RuntimeError("Migrations failed after repeated attempts.")


def main() -> int:
    if os.getenv("RUN_MIGRATIONS", "True").lower() in ("1", "true", "yes"):
        _run_migrations_with_retry()

    port = os.getenv("SERVICE_PORT", "8004")
    workers = os.getenv("GUNICORN_WORKERS", "2")
    cmd = [
        "gunicorn",
        "config.wsgi:application",
        "--bind",
        f"0.0.0.0:{port}",
        "--workers",
        workers,
        "--forwarded-allow-ips",
        "*",
        "--access-logfile",
        "-",
        "--error-logfile",
        "-",
    ]
    proc = subprocess.Popen(cmd)
    service_id = None

    def _shutdown(signum, _frame):
        logger.info("Received signal %s; deregistering and stopping Gunicorn...", signum)
        deregister_from_consul(service_id)
        if proc.poll() is None:
            proc.terminate()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    try:
        if os.getenv("CONSUL_ENABLED", "True").lower() in ("1", "true", "yes"):
            service_id = register_in_consul()
        return proc.wait()
    finally:
        deregister_from_consul(service_id)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    sys.exit(main())
