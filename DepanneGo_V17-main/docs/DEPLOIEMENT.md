# Guide de déploiement multi-serveurs — DepanneGo (4 VMs)

Ce guide décrit le déploiement de l'architecture **DepanneGo** sur **4 machines virtuelles Ubuntu 24.04 LTS** reliées sur un même réseau privé (Multipass ou VirtualBox Host-Only / Bridged), conformément à l'ordre d'exécution exigé par le sujet WAMS.

---

## 1. Topologie réseau (4 VMs)

| VM | Rôle | Services exécutés | IP exemple (Host-Only) | Base de données |
|---|---|---|---|---|
| **VM1** `infra` | Infrastructure & frontal | Traefik v3 (`:80`, `:8080`), Consul Server (`:8500`), RabbitMQ (`:5672`, `:15672`), Frontend Nginx (`:3000` interne → exposé `/` via Traefik `:80`) | `192.168.56.11` | — |
| **VM2** `auth` | Identité & JWT RS256 | `auth-web` (`:8000`), `auth-consumer`, `auth-db` (interne uniquement) | `192.168.56.12` | PostgreSQL 17 (`auth_db`) |
| **VM3** `api` | API métier (HA ×2) | `api-web-1` (`:8001`), `api-web-2` (`:8002`), `api-consumer`, `api-db` (interne uniquement) | `192.168.56.13` | PostgreSQL 17 (`api_db`) |
| **VM4** `notification` | Notifications asynchrones | `notification-web` (`:8004`), `notification-consumer`, `notification-db` (interne uniquement) | `192.168.56.14` | PostgreSQL 17 (`notification_db`) |

> **Isolation stricte des données :** Aucun port PostgreSQL (`5432`) n'est publié vers l'extérieur dans `deploy/{auth,api,notification}/docker-compose.yml`. La clé privée RSA (`jwt-private.pem`) réside **uniquement sur VM2** (`auth-service`). `VM3` et `VM4` ne reçoivent que `jwt-public.pem`.

---

## 2. Étape 1 — Préparation des serveurs

### A. Création des 4 VMs (exemple Multipass ou VirtualBox)

Avec **VirtualBox**, créez 4 VMs Ubuntu Server 24.04 avec deux interfaces réseau chacune (NAT pour l'accès Internet/paquets + **Host-Only Adapter** sur `192.168.56.0/24` avec IP fixes `.11`, `.12`, `.13`, `.14`).

Avec **Multipass** (sur réseau bridgé/commun) :

```bash
multipass launch 24.04 --name infra --cpus 2 --memory 2G --disk 15G
multipass launch 24.04 --name auth --cpus 1 --memory 1536M --disk 12G
multipass launch 24.04 --name api --cpus 2 --memory 2G --disk 15G
multipass launch 24.04 --name notification --cpus 1 --memory 1536M --disk 12G
multipass list
```

### B. Installation de Docker Engine & Compose sur chaque VM

À exécuter sur **VM1, VM2, VM3 et VM4** :

```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl git ufw python3
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
newgrp docker
docker --version && docker compose version
```

Clonez le dépôt sur chaque VM sur la branche `microservices` :

```bash
git clone -b microservices https://github.com/AKRXM10GE/DEPAN_GO.git
cd DEPAN_GO/DepanneGo_V17-main
```

### C. Génération et distribution des clés RSA (RS256)

Sur un poste sécurisé ou sur **VM2 (`auth`)** :

```bash
python3 scripts/generate_jwt_keys.py
```

Cela crée `.keys/jwt-private.pem` et `.keys/jwt-public.pem` (hors Git).
Copiez **uniquement** `.keys/jwt-public.pem` vers **VM3** et **VM4** (jamais `jwt-private.pem` !) :

```bash
scp .keys/jwt-public.pem ubuntu@192.168.56.13:~/DEPAN_GO/DepanneGo_V17-main/.keys/jwt-public.pem
scp .keys/jwt-public.pem ubuntu@192.168.56.14:~/DEPAN_GO/DepanneGo_V17-main/.keys/jwt-public.pem
```

### D. Règles de pare-feu (`ufw`) par VM

#### Sur VM1 (`infra` — `192.168.56.11`)
```bash
sudo ufw default deny incoming
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp                                      # Traefik HTTP frontal (public/client)
sudo ufw allow 8080/tcp                                    # Dashboard Traefik (démo/admin)
sudo ufw allow from 192.168.56.0/24 to any port 8500       # Consul HTTP (VM2/VM3/VM4 + UI démo)
sudo ufw allow from 192.168.56.0/24 to any port 8300:8302 proto tcp  # Consul Serf/RPC TCP
sudo ufw allow from 192.168.56.0/24 to any port 8300:8302 proto udp  # Consul Serf UDP
sudo ufw allow from 192.168.56.0/24 to any port 5672       # RabbitMQ AMQP (VM2/VM3/VM4)
sudo ufw allow from 192.168.56.0/24 to any port 15672      # RabbitMQ Management UI (admin)
sudo ufw allow from 192.168.56.11 to any port 3000               # Frontend interne pour Traefik VM1
sudo ufw allow from 172.16.0.0/12 to any port 3000               # Health check Consul -> Frontend via bridge Docker VM1
sudo ufw allow from 172.16.0.0/12 to any port 8500               # Consul HTTP depuis conteneurs locaux VM1
sudo ufw enable
```

#### Sur VM2 (`auth` — `192.168.56.12`)
```bash
sudo ufw default deny incoming
sudo ufw allow 22/tcp
sudo ufw allow from 192.168.56.11 to any port 8000       # Trafic depuis Traefik + health check Consul (VM1)
sudo ufw enable
```

#### Sur VM3 (`api` — `192.168.56.13`)
```bash
sudo ufw default deny incoming
sudo ufw allow 22/tcp
sudo ufw allow from 192.168.56.11 to any port 8001       # Instance api-1 (Traefik + Consul VM1)
sudo ufw allow from 192.168.56.11 to any port 8002       # Instance api-2 (Traefik + Consul VM1)
sudo ufw enable
```

#### Sur VM4 (`notification` — `192.168.56.14`)
```bash
sudo ufw default deny incoming
sudo ufw allow 22/tcp
sudo ufw allow from 192.168.56.11 to any port 8004       # Trafic depuis Traefik + health check Consul (VM1)
sudo ufw allow from 192.168.56.13 to any port 8004       # Appel interne stats depuis api-service (VM3)
sudo ufw enable
```

---

## 3. Étape 2 — Démarrage du Broker (RabbitMQ) et du Registry (Consul) sur VM1

Sur **VM1 (`infra`)**, créez `deploy/infra/.env` à partir de `deploy/infra/.env.example` et **changez impérativement les identifiants RabbitMQ par défaut (`guest/guest`)** :

```bash
cd ~/DEPAN_GO/DepanneGo_V17-main/deploy/infra
cp .env.example .env
nano .env   # Définir IP_VM1, RABBITMQ_USER et RABBITMQ_PASSWORD fort
```

Démarrez d'abord **Consul** et **RabbitMQ** :

```bash
docker compose up -d consul rabbitmq
docker compose ps
```

Vérifiez que Consul (`http://<IP_VM1>:8500`) et RabbitMQ Management (`http://<IP_VM1>:15672`) répondent avec le nouveau couple `RABBITMQ_USER` / `RABBITMQ_PASSWORD`.

---

## 4. Étape 3 — Démarrage des trois microservices (VM2, VM3, VM4)

### A. VM2 — `auth-service` (`auth_db`)

```bash
cd ~/DEPAN_GO/DepanneGo_V17-main/deploy/auth
cp .env.example .env
nano .env   # IP_VM1, IP_VM2, SECRET_KEY, DB_PASSWORD, RABBITMQ_USER, RABBITMQ_PASSWORD
docker compose up -d --build
```

Créez le premier compte administrateur (commande idempotente sur `auth-service`) :

```bash
docker compose exec auth-web python manage.py create_initial_admin \
  --email admin@depannego.dz \
  --password 'AdminStrongPass123!' \
  --full-name 'Admin DepanneGo'
```

### B. VM3 — `api-service` (2 instances web `:8001` & `:8002` + consumer + `api_db`)

```bash
cd ~/DEPAN_GO/DepanneGo_V17-main/deploy/api
cp .env.example .env
nano .env   # IP_VM1, IP_VM3, SECRET_KEY, DB_PASSWORD, RABBITMQ_*, INTERNAL_SERVICE_SECRET
docker compose up -d --build
```

### C. VM4 — `notification-service` (`notification_db`)

```bash
cd ~/DEPAN_GO/DepanneGo_V17-main/deploy/notification
cp .env.example .env
nano .env   # IP_VM1, IP_VM3, IP_VM4, SECRET_KEY, DB_PASSWORD, RABBITMQ_*, INTERNAL_SERVICE_SECRET
docker compose up -d --build
```

---

## 5. Étape 4 — Reverse proxy Traefik v3 et Frontend Nginx sur VM1

Sur **VM1 (`infra`)**, lancez maintenant **Traefik** et le **Frontend** (construit avec `VITE_API_BASE_URL=http://<IP_VM1>`) :

```bash
cd ~/DEPAN_GO/DepanneGo_V17-main/deploy/infra
docker compose up -d --build traefik frontend
docker compose ps
```

Vérifiez dans l'interface Consul (`http://<IP_VM1>:8500`) que tous les services (`auth-service`, `api-service` ×2, `notification-service`, `frontend`) sont en statut **passing (vert)**, puis dans le dashboard Traefik (`http://<IP_VM1>:8080`) que les 4 routeurs sont actifs.

---

## 6. Étape 5 — Tests asynchrones & Scénarios de démonstration

### A. Test bout-en-bout automatisé via Traefik

```bash
chmod +x scripts/smoke_test.sh
ADMIN_EMAIL=admin@depannego.dz ADMIN_PASSWORD='AdminStrongPass123!' \
  ./scripts/smoke_test.sh http://192.168.56.11
```

Le script passe 100 % par Traefik et valide : santé, JWKS, inscription, synchro RabbitMQ vers `api-service`, approbation admin, demande d'assistance, transitions de statut, message, avis, notification reçue via `notification-service`, découverte Consul des stats admin, et alternance `X-Instance: api-1` / `api-2`.

### B. Scénario 1 — Tolérance aux pannes RabbitMQ (arrêt/reprise du consumer)

1. Sur **VM4 (`notification`)**, arrêtez le consumer :
   ```bash
   docker compose stop notification-consumer
   ```
2. Créez une nouvelle demande d'assistance depuis l'application web (`http://<IP_VM1>`) ou par API. La requête HTTP réussit immédiatement (`201 Created`).
3. Ouvrez l'interface RabbitMQ (`http://<IP_VM1>:15672` → onglet **Queues** → `depannego.notifications`) : le message est visible en statut **Ready (1 message en attente)**, preuve de la durabilité de la file et du broker. De plus, `GET http://<IP_VM1>:8004/api/v1/health/` indique que le consumer n'émet plus de heartbeat frais.
4. Sur **VM4**, relancez le consumer :
   ```bash
   docker compose start notification-consumer
   ```
5. Vérifiez dans RabbitMQ que la file repasse à `0`, et dans l'UI web (ou `GET /api/v1/notifications/`) que la notification a bien été créée et livrée sans perte.

### C. Scénario 2 — Haute disponibilité & Load Balancing (arrêt d'une instance API)

1. Exécutez plusieurs requêtes et observez l'alternance `api-1` / `api-2` :
   ```bash
   for i in 1 2 3 4; do curl -sI http://192.168.56.11/api/v1/services/ | grep -i X-Instance; done
   ```
2. Sur **VM3 (`api`)**, arrêtez `api-web-2` :
   ```bash
   docker compose stop api-web-2
   ```
   `run_web.py` désenregistre `api-service-api-2` de Consul (ou Consul détecte la panne en 10s).
3. Relancez la boucle `curl` : **100 % des requêtes continuent de répondre `200 OK` via `X-Instance: api-1`** sans interruption de service.
4. Redémarrez `api-web-2` :
   ```bash
   docker compose start api-web-2
   ```
   Consul repasse l'instance au vert et Traefik reprend automatiquement la répartition entre `api-1` et `api-2`.

---

## 7. Liste des preuves à capturer pour le rendu et la soutenance

Capturez (captures d'écran nettes ou sorties texte horodatées) les éléments suivants lors de votre déploiement sur les 4 VMs :

1. **`ip a` sur chacune des 4 VMs** (VM1 `infra`, VM2 `auth`, VM3 `api`, VM4 `notification`) montrant les 4 adresses IP distinctes sur le réseau commun.
2. **`docker ps` sur chacune des 4 VMs** montrant les conteneurs démarrés et leurs états `healthy` / ports.
3. **Interface web Consul (`http://<IP_VM1>:8500`)** : vue **Services** avec les 5 instances enregistrées et leurs health checks verts (`auth-service`, `api-service` ×2, `notification-service`, `frontend`).
4. **Tableau de bord Traefik v3 (`http://<IP_VM1>:8080`)** : vue **HTTP Routers** & **Services** prouvant le routage `/api/v1/auth`, `/media`, `/api/v1/notifications`, `/api/v1`, `/` et les 2 serveurs sur `api-service`.
5. **Interface RabbitMQ Management (`http://<IP_VM1>:15672`)** :
   - Vue **Exchanges** (`depannego.events`, `depannego.dlx`).
   - Vue **Queues** (`depannego.notifications`, `depannego.api.users`, `depannego.auth.users`, `depannego.dlq`), dont une capture avec **1 message en attente** pendant l'arrêt du consumer puis **0 message** après reprise.
6. **Preuve de répartition de charge et du smoke test** : sortie du terminal exécutant `./scripts/smoke_test.sh http://<IP_VM1>` montrant l'alternance `X-Instance: api-1` / `X-Instance: api-2` et la continuité lors de l'arrêt d'une instance.
