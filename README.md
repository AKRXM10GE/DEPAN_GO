# DepanneGo — Architecture Microservices (Projet WAMS)

Plateforme d'assistance routière, dépannage et mécanique en temps réel, migrée vers une architecture à **3 microservices Django/DRF** + **Frontend React/Vite** orchestrés par **Traefik v3**, **Consul** et **RabbitMQ** sur **4 serveurs (VMs)** distincts.

---

## Architecture

| Composant | Répertoire | Base PostgreSQL | Serveur cible |
|---|---|---|---|
| **Infra & Frontal** (Traefik v3, Consul, RabbitMQ, Nginx Frontend) | `DepanneGo_V17-main/deploy/infra/` | — | VM1 `infra` (`192.168.56.11`) |
| **`auth-service`** (Identité, JWT RS256 + `kid`, JWKS, `/media/`) | `DepanneGo_V17-main/auth-service/` | `auth_db` | VM2 `auth` (`192.168.56.12`) |
| **`api-service`** (Profils, catalogue, demandes, GPS, chat, avis, admin — ×2 instances + consumer) | `DepanneGo_V17-main/api-service/` | `api_db` | VM3 `api` (`192.168.56.13`) |
| **`notification-service`** (Notifications UUID-only, stats internes, consumer) | `DepanneGo_V17-main/notification-service/` | `notification_db` | VM4 `notification` (`192.168.56.14`) |
| **Frontend Web** (React 18 + Vite + Leaflet/OSRM) | `DepanneGo_V17-main/src/` | — | VM1 (Nginx `:3000` exposé `/` par Traefik) |

---

## Démarrage rapide (Mono-machine Docker Compose)

```bash
cd DepanneGo_V17-main
python3 scripts/generate_jwt_keys.py
docker compose -f docker-compose.local.yml up --build
```

- Application Web (Traefik) : `http://localhost`
- Interface Consul : `http://localhost:8500`
- Dashboard Traefik v3 : `http://localhost:8080`
- RabbitMQ Management : `http://localhost:15672`

---

## Déploiement multi-serveurs (4 VMs) et tests

1. Suivre le guide complet : [`DepanneGo_V17-main/docs/DEPLOIEMENT.md`](DepanneGo_V17-main/docs/DEPLOIEMENT.md).
2. Exécuter le smoke test complet via Traefik :
   ```bash
   cd DepanneGo_V17-main
   ADMIN_EMAIL=admin@depannego.dz ADMIN_PASSWORD='AdminStrongPass123!' ./scripts/smoke_test.sh http://<IP_VM1>
   ```

## Documentation & Livrables

- **Rapport technique complet (exportable PDF)** : [`DepanneGo_V17-main/docs/RAPPORT.md`](DepanneGo_V17-main/docs/RAPPORT.md)
- **Plan des diapositives & démo 10 minutes** : [`DepanneGo_V17-main/docs/PRESENTATION.md`](DepanneGo_V17-main/docs/PRESENTATION.md)
- **Guide de déploiement 4 VMs** : [`DepanneGo_V17-main/docs/DEPLOIEMENT.md`](DepanneGo_V17-main/docs/DEPLOIEMENT.md)
- **Scripts utilitaires** :
  - [`scripts/generate_jwt_keys.py`](DepanneGo_V17-main/scripts/generate_jwt_keys.py)
  - [`scripts/migrate_notifications_to_service.py`](DepanneGo_V17-main/scripts/migrate_notifications_to_service.py)
  - [`scripts/migrate_auth_users.py`](DepanneGo_V17-main/scripts/migrate_auth_users.py)
  - [`scripts/smoke_test.sh`](DepanneGo_V17-main/scripts/smoke_test.sh)
