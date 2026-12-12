# Rapport Technique — Architecture Microservices DepanneGo (Projet WAMS)

> **Export PDF :** Ce document Markdown (`docs/RAPPORT.md`) est prêt pour l'export PDF (via VS Code *Markdown PDF*, `pandoc docs/RAPPORT.md -o docs/RAPPORT.pdf --pdf-engine=xelatex` ou impression PDF depuis un lecteur Markdown supportant Mermaid).

---

## 1. Contexte, problématique et besoins métier

### 1.1 Contexte et justification du domaine choisi
En Algérie (et notamment dans les zones urbaines denses comme Alger), un automobiliste confronté à une panne mécanique, une crevaison ou un besoin de remorquage dépend généralement d'appels téléphoniques informels sans visibilité sur la disponibilité, la localisation, la tarification ni le délai d'arrivée du prestataire.

Le choix du domaine de **l'assistance routière et mécanique à la demande (DepanneGo)** se justifie par :
- **Des flux métier distincts et multi-acteurs** : quatre rôles aux droits stricts (*Driver*, *Depanneur*, *Mechanic*, *Admin*) avec validation préalable des professionnels par un administrateur.
- **Un besoin fort d'asynchronisme et de découplage** : la création d'une demande, l'évolution de son statut ou l'envoi d'un message doit notifier l'interlocuteur sans bloquer la transaction principale ni coupler le métier à la persistance des notifications.
- **Des exigences de sécurité et de haute disponibilité** : séparation entre identité/authentification et API métier répartie sur plusieurs instances derrière un reverse proxy.

### 1.2 Problématique propre à DepanneGo
> [!IMPORTANT]
> **À confirmer par l'étudiant avec l'enseignant :** La formulation exacte de la problématique ci-dessous et sa spécificité par rapport au sujet doivent être reconfirmées lors de la soutenance / validation pédagogique.

**Problématique :** *Comment faire évoluer une plateforme d'assistance routière (DepanneGo) d'un monolithe Django couplé vers une architecture distribuée à trois microservices autonomes (authentification asymétrique RS256, API métier haute disponibilité et notifications asynchrones par RabbitMQ), déployée sur quatre serveurs distincts derrière Traefik v3 et Consul, tout en conservant la continuité des données, l'isolation des bases PostgreSQL et la résilience aux pannes partielles ?*

**Ce qui distingue DepanneGo :**
- Double mode d'intervention (**Live Dispatch** pour les dépanneurs avec suivi GPS/OSRM et transitions `PENDING → ACCEPTED → EN_ROUTE → COMPLETED` vs **Mechanic Request** pour les garages avec `VEHICLE_PICKED_UP → AT_GARAGE → REPAIRING → COMPLETED` et notes de diagnostic).
- Validation administrative obligatoire (`approval_status`: `PENDING`, `APPROVED`, `REJECTED`, `SUSPENDED`) avant toute visibilité publique.
- Passage complet des URLs `/api/v1/*` existantes du frontend React sans rupture de contrat lors de la migration en microservices.

### 1.3 Utilisateurs cibles
1. **Conducteur (*Driver*)** : recherche un prestataire approuvé et en ligne sur carte/catalogue, soumet une demande géolocalisée, suit l'intervention, échange par chat, évalue le service et consulte ses notifications.
2. **Dépanneur (*Depanneur*)** : gère son statut en ligne/disponible, traite les demandes de remorquage, met à jour les statuts et sa position GPS, discute avec le conducteur.
3. **Mécanicien (*Mechanic*)** : gère son atelier, accepte ou refuse les demandes, met à jour le diagnostic et les étapes de réparation, discute avec le conducteur.
4. **Administrateur (*Admin*)** : supervise le tableau de bord analytique, gère le catalogue de services (`ServiceItem` CRUD), approuve/suspend les professionnels, modère les avis et active/désactive les comptes utilisateurs.

### 1.4 Besoins fonctionnels et contraintes techniques
- **Besoins fonctionnels** : authentification multi-rôles, CRUD catalogue de services (`ServiceItem`), cycle de vie complet des demandes, suivi GPS & calcul d'ETA dynamique (OSRM + Haversine), messagerie bidirectionnelle, notation/avis, notifications événementielles, administration complète.
- **Contraintes techniques imposées** :
  - 3 microservices Django/DRF indépendants (`auth-service`, `api-service`, `notification-service`) avec bases PostgreSQL séparées non exposées sur le réseau.
  - Aucun import de code inter-services et aucune clé étrangère inter-bases (uniquement des `UUID`).
  - Asynchronisme via **RabbitMQ** (exchange topic durable, DLX/DLQ, outbox transactionnelle, idempotence).
  - Enregistrement et découverte de services via **Consul**, routage et répartition de charge via **Traefik v3** (`exposedByDefault=false`).
  - Déploiement multi-serveurs sur **4 VMs distinctes** ; aucune technologie hors périmètre (pas de Kubernetes, Kafka ni Celery).

---

## 2. Architecture cible et conception

### 2.1 Vue d'ensemble (4 serveurs / VMs)

```mermaid
flowchart LR
    Client["Navigateur Client (React/Vite)"] -->|"HTTP :80"| Traefik["VM1: Traefik v3 (exposedByDefault=false)"]
    Traefik -->|"/api/v1/auth et /media (prio 100)"| AuthWeb["VM2: auth-service (:8000)"]
    Traefik -->|"/api/v1/notifications (prio 100)"| NotifWeb["VM4: notification-service (:8004)"]
    Traefik -->|"/api/v1 (prio 50, LB X-Instance)"| Api1["VM3: api-service api-1 (:8001)"]
    Traefik -->|"/api/v1 (prio 50, LB X-Instance)"| Api2["VM3: api-service api-2 (:8002)"]
    Traefik -->|"/ (prio 10)"| Front["VM1: Frontend Nginx (:3000)"]

    AuthWeb --> AuthDB[("VM2: auth_db (PostgreSQL 17)")]
    Api1 --> ApiDB[("VM3: api_db (PostgreSQL 17)")]
    Api2 --> ApiDB
    NotifWeb --> NotifDB[("VM4: notification_db (PostgreSQL 17)")]

    AuthWeb -.->|"Register + HealthCheck"| Consul["VM1: Consul Server (:8500)"]
    Api1 -.->|"Register + HealthCheck"| Consul
    Api2 -.->|"Register + HealthCheck"| Consul
    NotifWeb -.->|"Register + HealthCheck"| Consul
    Front -.->|"Register + HealthCheck"| Consul
    Traefik -.->|"Consul Catalog Provider"| Consul
    Api1 -.->|"Découverte dynamique notification-service"| Consul

    Api1 -->|"GET /internal/notifications/stats/ (X-Internal-Secret)"| NotifWeb

    AuthWeb -->|"Outbox: user.registered / user.updated"| RMQ["VM1: RabbitMQ (:5672)"]
    Api1 -->|"Outbox: request.* / message.sent / user.status_changed"| RMQ
    RMQ -->|"depannego.auth.users"| AuthCons["VM2: auth-consumer"]
    RMQ -->|"depannego.api.users"| ApiCons["VM3: api-consumer"]
    RMQ -->|"depannego.notifications"| NotifCons["VM4: notification-consumer"]
    AuthCons --> AuthDB
    ApiCons --> ApiDB
    NotifCons --> NotifDB
```

### 2.2 Répartition des responsabilités et des données

| Composant | Serveur | Port exposé | Base dédiée | Responsabilité |
|---|---|---|---|---|
| **Traefik v3** | VM1 `infra` (`192.168.56.11`) | `80`, `8080` | — | Reverse proxy frontal, routage Consul Catalog, load balancing |
| **Consul Server** | VM1 `infra` | `8500` | — | Registre de services, health checks HTTP `/api/v1/health/`, découverte |
| **RabbitMQ + UI** | VM1 `infra` | `5672`, `15672` | — | Broker AMQP durable (`depannego.events`, `depannego.dlq`) |
| **Frontend Nginx** | VM1 `infra` | `3000` (interne → `/` via Traefik) | — | SPA React 18 compilée avec `VITE_API_BASE_URL=http://<IP_VM1>` |
| **`auth-service`** | VM2 `auth` (`192.168.56.12`) | `8000` | `auth_db` (locale) | Identités, hachage mots de passe, JWT RS256 + `kid`, JWKS, `/media/` |
| **`api-service` (×2 + consumer)** | VM3 `api` (`192.168.56.13`) | `8001`, `8002` | `api_db` (locale) | Profils, catalogue, demandes, suivi, chat, avis, administration |
| **`notification-service`** | VM4 `notification` (`192.168.56.14`) | `8004` | `notification_db` (locale) | Stockage notifications UUID-only, API `/api/v1/notifications/*`, stats internes |

### 2.3 Choix d'architecture et compromis assumés

1. **Réplica local `User` sans mot de passe dans `api-service` vs `StatelessUser` dans `notification-service`** :
   - *Choix* : `api-service` conserve `accounts_user` (avec `set_unusable_password()` et mêmes UUID que `auth_db`) synchronisé via `user.registered` / `user.updated` et création paresseuse (`ReplicaStatelessJWTAuthentication`). `notification-service`, lui, n'a aucune table utilisateur (`StatelessJWTAuthentication` + `UUIDField`).
   - *Compromis* : préserve l'intégrité référentielle PostgreSQL des nombreuses tables métier d'`api-service` sans import ni accès à `auth_db`, en échange d'une cohérence à terme (*eventual consistency*) lors des modifications de profil.
2. **Séparation des clés RS256 et propagation des désactivations** :
   - *Choix* : la clé privée RSA reste **uniquement sur VM2 (`auth-service`)**. `api-service` et `notification-service` ne possèdent que la clé publique.
   - *Compromis* : en cas de désactivation d'un utilisateur par l'admin (`PATCH /api/v1/admin/users/<id>/status/`), `api-service` rejette immédiatement le compte localement et publie `user.status_changed` vers `auth-service` (qui bloque login/refresh et révoque les refresh tokens). En revanche, `notification-service`, strictement stateless sans base utilisateur, continue d'accepter un *access token* déjà émis jusqu'à son expiration (`30 min`).
3. **Statistiques de notifications pour l'admin via HTTP + Consul** :
   - `api-service` interroge Consul (`/v1/health/service/notification-service?passing=true`) pour appeler `GET /internal/notifications/stats/` (timeout court `1.5s`, secret partagé `X-Internal-Secret`) avec valeur de repli (`available: false`) si `notification-service` est arrêté, évitant ainsi de bloquer le tableau de bord admin.

---

## 3. Sécurité

```mermaid
sequenceDiagram
    participant C as Client Web
    participant T as Traefik (VM1)
    participant A as auth-service (VM2)
    participant API as api-service (VM3)
    participant N as notification-service (VM4)

    C->>T: POST /api/v1/auth/login/
    T->>A: Proxy /api/v1/auth
    A-->>C: Access + Refresh JWT (RS256, header kid, claims role/sub/iss/aud)
    C->>T: GET /api/v1/driver/requests/ (Bearer RS256)
    T->>API: Proxy /api/v1 (X-Instance: api-1 ou api-2)
    API->>API: Vérifie signature RS256 + kid + iss + aud (clé publique) + replica.is_active
    API-->>C: 200 OK
    C->>T: GET /api/v1/notifications/ (Bearer RS256)
    T->>N: Proxy /api/v1/notifications
    N->>N: StatelessJWTAuthentication (clé publique seule, zéro DB User)
    N-->>C: 200 OK
```

- **Asymétrie RS256 avec `kid` et rotation** : tokens signés en `RS256` avec `kid` (`depannego-key-1`), claims complets (`sub`, `user_id`, `role`, `email`, `full_name`, `phone`, `iss`, `aud`, `iat`, `exp`, `jti`), endpoint JWKS `/.well-known/jwks.json`, rejet strict des tokens `HS256` (`401 Unauthorized`).
- **Fail-fast en production** : `config/settings/prod.py` refuse de démarrer (`RuntimeError`) si la clé privée (VM2) ou publique (VM3/VM4) est absente, empêchant toute dérive de paire éphémère.
- **Endpoint interne protégé** : `/internal/notifications/stats/` sur `notification-service` n'est pas routé par Traefik (`PathPrefix('/api/v1/notifications')` uniquement) et exige l'en-tête `X-Internal-Secret`.
- **Isolation réseau et secrets** : aucun port PostgreSQL `5432` publié sur VM2/VM3/VM4 ; pare-feu `ufw` activé sur les 4 VMs ; identifiants RabbitMQ non par défaut ; aucun secret ni clé `.pem` dans Git.

---

## 4. Flux asynchrones RabbitMQ

```mermaid
flowchart LR
    Tx["Transaction Django (api-service / auth-service)"] -->|"Même atomic()"| DB[("PostgreSQL local")]
    Tx -->|"Même atomic()"| Outbox[("OutboxEvent (PENDING)")]
    Outbox -->|"on_commit / relay publish_outbox"| Ex["Exchange topic durable: depannego.events"]
    Ex -->|"request.* / message.sent"| QNotif["Queue durable: depannego.notifications"]
    Ex -->|"user.registered / user.updated"| QApi["Queue durable: depannego.api.users"]
    Ex -->|"user.status_changed"| QAuth["Queue durable: depannego.auth.users"]
    QNotif -->|"Ack manuel / 3 retries puis nack"| DLX["depannego.dlx -> depannego.dlq"]
    QApi -->|"Ack manuel / 3 retries puis nack"| DLX
    QAuth -->|"Ack manuel / 3 retries puis nack"| DLX
```

- **Outbox transactionnelle** : si RabbitMQ est indisponible lors d'une requête HTTP, la transaction métier aboutit et l'événement reste en `PENDING` dans `events_outbox_event`, puis est rejoué par `publish_outbox` avec backoff.
- **Événements autonomes & sans fuite sensible** : les payloads transportent `event_id`, `event_type`, `occurred_at` et les identifiants/libellés nécessaires sans mots de passe ni données superflues (`issue_description` et corps de chat `content` exclus des événements de notification).
- **Idempotence et ordonnancement** : chaque consumer vérifie `ProcessedEvent(event_id)` avant traitement ; la réplication utilisateur vérifie en plus `event_version` / `updated_at` pour ignorer tout événement plus ancien que l'état local.
- **Supervision des consumers** : chaque consumer maintient une connexion `heartbeat=30`, redémarre automatiquement (`supervise_*_consumer`) avec backoff exponentiel (`2..15s`) et écrit un battement `ConsumerHeartbeat` exposé dans `/api/v1/health/`.

---

## 5. Déploiement multi-serveurs et vérifications exécutées

Les manifests dédiés se trouvent dans `deploy/{infra,auth,api,notification}/` et la procédure complète dans [`docs/DEPLOIEMENT.md`](DEPLOIEMENT.md).

### 5.1 Résultats des tests unitaires et build (exécutés sur PostgreSQL 17 et Vite)
- **`auth-service` (`auth_db`)** : `python manage.py test --noinput -v 2` → **9/9 OK** (`4.559s`).
- **`api-service` (`api_db`)** : `python manage.py test --noinput -v 2` → **52/52 OK** (`60.180s`).
- **`notification-service` (`notification_db`)** : `python manage.py test --noinput -v 2` → **5/5 OK** (`0.597s`).
- **Frontend React/Vite** : `VITE_API_BASE_URL=http://localhost npm run build` → **OK** (`2.31s`).

### 5.2 Déploiement réel et tests sur 4 VMs VirtualBox Ubuntu 24.04
Exécuté sur `vm1-infra` (`192.168.56.11`), `vm2-auth` (`192.168.56.12`), `vm3-api` (`192.168.56.13`) et `vm4-notification` (`192.168.56.14`) :
- Tous les services enregistrés et verts dans Consul : `{"auth-service": 1, "api-service": 2, "notification-service": 1, "frontend": 1}`.
- Routeurs Traefik v3 actifs via Consul Catalog (`exposedByDefault=false`).
- **`./scripts/smoke_test.sh http://192.168.56.11`** : **PASS** (inscription, synchro RabbitMQ, approbation admin, cycle complet demande `DG-YTA2`, chat, avis 5 étoiles, 3 notifications sur VM4, stats admin via Consul `total_notifications=5`, alternance `X-Instance: api-2` / `api-1`).
- **Scénario de panne RabbitMQ** : arrêt de `notification-consumer` (VM4), création de `DG-H32L` (`201`), `depannego.notifications = 1` dans RabbitMQ (VM1), redémarrage → notification livrée (`REQUEST_CREATED`) et file retombée à `0`.
- **Scénario de panne API** : arrêt de `api-web-2` (VM3) → continuité `200 OK` sur `X-Instance=api-1`, puis reprise de `api-web-2`.

### 5.3 Preuves capturées sur le cluster 4 VMs (`docs/captures/`)
- Journaux `ip a` et `docker ps` des 4 VMs : [`docs/captures/00_ip_a_and_docker_ps_4vms.txt`](captures/00_ip_a_and_docker_ps_4vms.txt)
- **Consul UI (`http://192.168.56.11:8500/ui/`)** : ![Consul Services](captures/01_consul_services.png)
- **Traefik v3 — Routeurs HTTP (`http://192.168.56.11:8080/dashboard/`)** : ![Traefik Routers](captures/02_traefik_routers.png)
- **Traefik v3 — Load Balancing `api-service` (`192.168.56.13:8001` & `:8002`)** : ![Traefik Load Balancing](captures/05_traefik_api_service_lb.png)
- **RabbitMQ Management — Queues durables (`http://192.168.56.11:15672/`)** : ![RabbitMQ Queues](captures/03_rabbitmq_queues.png)
- **Application Frontend React via Traefik (`http://192.168.56.11/`)** : ![Frontend UI](captures/04_frontend_ui.png)

---

## 6. Limites identifiées et perspectives

1. **Point unique de défaillance sur VM1 (`infra`)** : VM1 héberge simultanément Traefik, Consul, RabbitMQ et Nginx. Sa perte rend le frontal et le broker injoignables.
   - *Piste d'évolution* : cluster Consul de 3 nœuds, cluster RabbitMQ avec *Quorum Queues*, double frontal Traefik derrière une VIP Keepalived ou un DNS redondant.
2. **Délai de révocation sur `notification-service`** : sans base utilisateur locale, un *access token* déjà émis reste accepté par `notification-service` jusqu'à son expiration (`30 min`), tandis que `api-service` et `auth-service` bloquent le compte après synchro ou immédiatement côté API.
3. **Environnement Docker Desktop local sur le poste hôte Windows** : WSL2 et Docker Desktop n'étant pas activés (droit admin + reboot requis), `docker-compose.local.yml` n'a pas été exécuté via Docker Desktop Windows ; en revanche, la stack complète conteneurisée a été exécutée et validée dans **4 VMs Ubuntu Linux sous VirtualBox**.
4. **Preuves visuelles de soutenance** : les captures d'écran des 4 interfaces web et les sorties `ip a` / `docker ps` des 4 VMs sont enregistrées dans [`docs/captures/`](captures/). L'export PDF final (`pandoc` ou impression Markdown) reste à générer au format PDF pour le dépôt final.

---

## 7. Matrice de conformité finale

| Exigence du sujet | Fichiers clés | Commande / Preuve | Statut |
|---|---|---|---|
| 1. Application REST métier CRUD + métier | `api-service/apps/{service_catalog,service_requests,tracking,messaging,reviews,administration}/` | `python manage.py test --noinput -v 2` (`52/52 OK`) | **Vérifié** |
| 2. Service d'authentification dédié (JWT RS256, rôles) | `auth-service/apps/accounts/{models,tokens,views,keys,serializers}.py` | `python manage.py test --noinput -v 2` (`9/9 OK`) + `/.well-known/jwks.json` | **Vérifié** |
| 3. Application web React consommateur d'API | `DepanneGo_V17-main/src/`, `Dockerfile.frontend`, `deploy/infra/nginx.conf` | `npm run build` (`2.31s`) + `GET http://192.168.56.11/` (`200`) | **Vérifié** |
| 4. Communication asynchrone RabbitMQ (Outbox, DLQ, idempotence) | `*/apps/events/{broker,publisher,consumer,handlers}.py`, `notification-service/` | `smoke_test.sh` + arrêt/reprise `notification-consumer` sur 4 VMs (`1 -> 0`) | **Vérifié** |
| 5. Consul enregistrement & découverte | `*/consul_support.py`, `api-service/apps/administration/services.py` | Consul `:8500` (`passing` sur 5 instances) + stats dashboard admin | **Vérifié** |
| 6. Traefik v3 frontal (routage + load balancing `X-Instance`) | `deploy/infra/docker-compose.yml`, `api-service/apps/common/middleware.py` | `./scripts/smoke_test.sh http://192.168.56.11` (`api-1`/`api-2`) + arrêt `api-web-2` | **Vérifié** |
| 7. Chaque microservice sur un serveur distinct | `deploy/{infra,auth,api,notification}/{docker-compose.yml,.env.example}`, `docs/DEPLOIEMENT.md` | 4 VMs VirtualBox Ubuntu (`192.168.56.11..14`) déployées et testées | **Vérifié** |
| Livrables (code Git, rapport, slides, captures) | `docs/{RAPPORT,PRESENTATION,DEPLOIEMENT}.md`, `docs/captures/*`, `README.md` | Dépôt `microservices` à jour avec captures ; **export PDF de `RAPPORT.md` et merge `main` à valider** | **Vérifié (export PDF à générer)** |
