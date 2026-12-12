# Plan de Présentation & Démo Live (10 minutes) — DepanneGo Microservices

> Aligné sur le barème WAMS : **Conception (25 %)**, **Implémentation (30 %)**, **Déploiement multi-serveurs (20 %)**, **Asynchrone & Sécurité (15 %)**, **Présentation & Documentation (10 %)**.

---

## 1. Plan des diapositives (11 slides — ~5 min de présentation)

| Slide | Titre | Points clés à présenter | Temps |
|---|---|---|---|
| **1** | **Page de garde** | DepanneGo — Migration vers une architecture microservices (Projet WAMS) | 20 s |
| **2** | **Contexte, utilisateurs & problématique** | Assistance routière en Algérie (4 rôles : Driver, Depanneur, Mechanic, Admin), problématique métier et distinction (double workflow Live Dispatch / Garage, validation admin) | 40 s |
| **3** | **État initial & limites du monolithe** | Backend Django couplé, JWT HS256 sans rôle, notifications synchrones en base, FKs directes vers `accounts_user`, absence de Docker/Consul/Traefik | 30 s |
| **4** | **Architecture cible (3 microservices, 4 serveurs)** | Schéma global VM1 (`infra`), VM2 (`auth`), VM3 (`api` ×2), VM4 (`notification`), bases isolées sans FK inter-bases | 45 s |
| **5** | **Décisions de conception & compromis** | Réplica local sans mot de passe (`api-service`) vs purement stateless (`notification-service`), stats internes via Consul + repli | 45 s |
| **6** | **Sécurité : JWT RS256, JWKS & isolation** | Clé privée uniquement sur VM2, `kid` + JWKS, rejet HS256, endpoint `/internal/*` caché de Traefik + `X-Internal-Secret`, pare-feu `ufw` & délai de révocation 30 min | 45 s |
| **7** | **Asynchronisme & tolérance aux pannes (RabbitMQ)** | Exchange topic `depannego.events`, Outbox transactionnelle, messages autonomes, ack manuel + 3 retries + `depannego.dlq`, idempotence `ProcessedEvent` | 45 s |
| **8** | **Consul & Traefik v3** | Enregistrement avec retry/deregister, health checks `/api/v1/health/` (DB + heartbeat consumer), `exposedByDefault=false`, load balancing `api-1`/`api-2` (`X-Instance`) | 40 s |
| **9** | **Déploiement multi-serveurs (4 VMs)** | 4 VMs Ubuntu 24.04 (`192.168.56.11..14`), Docker Compose dédiés, `ip a`, `docker ps`, identifiants RabbitMQ sécurisés | 30 s |
| **10** | **Tests & Validation** | 66 tests unitaires PostgreSQL 17 (`9 auth` + `52 api` + `5 notif`), build Vite, `smoke_test.sh`, scénarios de panne validés | 30 s |
| **11** | **Limites & Perspectives** | VM1 SPOF (cluster Consul/RabbitMQ, 2 Traefik en prod), délai access token sur `notification-service`, ouverture mobile/paiement | 20 s |

---

## 2. Déroulé de la démonstration live (10 minutes)

### Minute 0:00 – 2:00 | Topologie multi-serveurs & découverte dynamique
- Montrer `ip a` et `docker compose ps` sur les 4 terminaux SSH (VM1 `.11`, VM2 `.12`, VM3 `.13`, VM4 `.14`).
- Ouvrir **Consul UI** (`http://192.168.56.11:8500/ui/`) : montrer les 5 instances vertes (`auth-service`, `api-service` ×2, `notification-service`, `frontend`).
- Ouvrir **Traefik Dashboard** (`http://192.168.56.11:8080/dashboard/`) : montrer `exposedByDefault=false` et les 4 routeurs HTTP actifs.

### Minute 2:00 – 4:30 | Parcours applicatif & sécurité RS256 via Traefik
- Ouvrir **DepanneGo Web** (`http://192.168.56.11/`) servi par Traefik → Frontend Nginx.
- Inscrire/connecter un **Conducteur**, montrer dans l'inspecteur réseau que le JWT émis par VM2 (`auth-service`) est signé **RS256** avec `kid`.
- Créer une demande d'assistance envers un dépanneur approuvé, faire évoluer le statut jusqu'à `COMPLETED`, envoyer un message de chat et publier un avis 5 étoiles.
- Vérifier l'arrivée de la notification côté utilisateur via `notification-service` (`VM4`).

### Minute 4:30 – 7:00 | Scénario 1 — Asynchronisme & résilience RabbitMQ
1. Sur **VM4**, arrêter le consumer :
   ```bash
   docker compose stop notification-consumer
   ```
2. Déclencher une nouvelle demande d'assistance dans l'application (la requête API répond immédiatement `201 Created`).
3. Ouvrir **RabbitMQ Management** (`http://192.168.56.11:15672/`) → montrer **1 message en attente** dans `depannego.notifications`, puis `GET /api/v1/health/` sur VM4 montrant l'état consumer dégradé.
4. Sur **VM4**, relancer le consumer :
   ```bash
   docker compose start notification-consumer
   ```
5. Montrer dans RabbitMQ que la file repasse à `0` et que la notification apparaît aussitôt dans l'application.

### Minute 7:00 – 9:00 | Scénario 2 — Load Balancing & tolérance aux pannes API (VM3)
1. Lancer une boucle `curl` sur `http://192.168.56.11/api/v1/services/` et montrer l'alternance `X-Instance: api-1` / `X-Instance: api-2` :
   ```bash
   for i in 1 2 3 4; do curl -sI http://192.168.56.11/api/v1/services/ | grep -i X-Instance; done
   ```
2. Sur **VM3**, arrêter une instance :
   ```bash
   docker compose stop api-web-2
   ```
3. Relancer la boucle `curl` : toutes les requêtes restent en `200 OK` servies par `api-1`, puis redémarrer `api-web-2`.

### Minute 9:00 – 10:00 | Vérification automatisée & questions
- Rappeler `./scripts/smoke_test.sh http://192.168.56.11` (ou lancer rapidement) et conclure sur l'isolation des bases, le compromis `notification-service` stateless (`30 min`) et le SPOF VM1.
