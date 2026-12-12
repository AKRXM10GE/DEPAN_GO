# Dépanne Go — Plateforme Microservices (React 18 + Django + RabbitMQ + Consul + Traefik)

Application web d'assistance routière et mécanique en temps réel reposant sur une architecture microservices découplée :

- **`auth-service/`** (`auth_db`) : authentification, gestion des rôles (`DRIVER`, `DEPANNEUR`, `MECHANIC`, `ADMIN`), émission/rotation JWT **RS256 + `kid`**, JWKS `/.well-known/jwks.json`, `/media/`, synchro asynchrone `user.status_changed`.
- **`api-service/`** (`api_db`) : profils, catalogue CRUD (`ServiceItem`), demandes d'assistance (`LIVE_DISPATCH` & `MECHANIC_REQUEST`), suivi GPS, messagerie bidirectionnelle, avis, administration ; réplicas `User` sans mot de passe ; 2 instances (`8001` et `8002`) avec en-tête `X-Instance`.
- **`notification-service/`** (`notification_db`) : endpoints `/api/v1/notifications/*`, authentification stateless RS256 sans base utilisateur, consumer RabbitMQ `depannego.notifications`, endpoint interne `/internal/notifications/stats/` découvert via Consul.
- **`src/`** : frontend React 18 + Vite + Leaflet/OSRM construit avec `VITE_API_BASE_URL=http://<IP_VM1>` et servi via Nginx derrière Traefik v3.

## Documentation

- [Rapport technique (exportable PDF)](docs/RAPPORT.md)
- [Plan de présentation & démo 10 min](docs/PRESENTATION.md)
- [Guide de déploiement multi-serveurs (4 VMs)](docs/DEPLOIEMENT.md)
- [README racine du dépôt](../README.md)

## Tests unitaires et build local

```bash
# Clés RSA (hors Git)
python scripts/generate_jwt_keys.py

# Tests des 3 microservices (PostgreSQL 17)
(cd auth-service && python manage.py test --noinput -v 2)
(cd api-service && python manage.py test --noinput -v 2)
(cd notification-service && python manage.py test --noinput -v 2)

# Build Frontend
VITE_API_BASE_URL=http://localhost npm run build
```

## Déploiement

- **Mono-PC** : `docker compose -f docker-compose.local.yml up --build`
- **Multi-serveurs (4 VMs)** : dossiers `deploy/{infra,auth,api,notification}/` + [`scripts/smoke_test.sh`](scripts/smoke_test.sh) (voir [`docs/DEPLOIEMENT.md`](docs/DEPLOIEMENT.md)).
