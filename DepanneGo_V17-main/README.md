# Dépanne Go — Web App Responsive (Version Finale Corrigée)

Application Web React + Vite responsive dédiée à l'assistance routière, au dépannage et à la mécanique en temps réel.

## Lancement rapide sous Windows (VS Code / Terminal)

1. Extraire le fichier **`DepanneGo_V16.zip`** dans un dossier (par exemple `C:\DepanneGo_FINAL_CORRIGE`).
2. Ouvrir ce dossier dans **VS Code** (`Fichier > Ouvrir le dossier`).
3. Ouvrir le terminal intégré (`Ctrl + ù` ou `Terminal > Nouveau terminal`) et exécuter :

```bash
npm install
npm run dev
```

4. Ouvrir dans votre navigateur l'adresse locale affichée par Vite :
   **`http://localhost:5173`**

## Fonctionnalités et espaces disponibles

- **Accueil & Onboarding (Pages 1 à 3)** : Écran d'initialisation, présentation des services et carte GPS d'introduction.
- **Authentification & Inscription (Pages 4 et 5)** : Connexion et création de compte avec sélection du rôle parmi les **4 profils** :
  1. **Conducteur**
  2. **Dépanneur**
  3. **Mécanicien**
  4. **Administrateur**
- **Espace Conducteur (Pages 6 à 15)** :
  - Accueil avec accès rapide aux dépanneurs, mécaniciens, demande d'assistance et carte GPS.
  - **Dépanneurs (Pages 7, 8, 9)** : Liste filtrable, profil détaillé (note, licence, services, itinéraire) et interface d'appel avec lien téléphonique (`tel:`).
  - **Mécaniciens (Pages 10 à 15)** : Carte interactive des ateliers/mécaniciens, demande de panne, suivi en temps réel en 7 étapes, messagerie instantanée et évaluation du service.
- **Espace Dépanneur & Mécanicien** : Tableau de bord professionnel, gestion de disponibilité en ligne/hors ligne, acceptation ou refus des demandes reçues, historique et profil.
- **Espace Administrateur (7 écrans)** : Tableau de bord statistique, gestion et recherche des employés, planning hebdomadaire détaillé, verrouillage de semaine, modification/suppression de compte et profil administrateur.

## Nouveautés V15 (refonte design)

- **Thème pro** (`src/theme-pro.css`, chargé après `styles.css`) : fond graphite neutre, un seul vert d'accent plein (plus de dégradés ni de fonds teintés en vert), titres en Plus Jakarta Sans, cartes et boutons plus nets.
- **Photos réelles** (`src/data/photos.js`) : portraits des dépanneurs/mécaniciens, photos de dépanneuses et d'ateliers (Unsplash, licence libre) sur l'accueil, l'onboarding, la connexion, le profil pro et l'espace pro. Sans Internet, l'appli revient automatiquement aux images locales.
- **Carte GPS corrigée** : Leaflet est maintenant installé via npm (plus de dépendance à unpkg), les marqueurs s'affichent dès l'ouverture (bug corrigé), fond de carte clair et net (bouton pour passer en sombre), marqueurs avec photo du professionnel, itinéraire animé.
- **Animations** : transition entre les pages, apparition des cartes en cascade, survols, chargement des images et de la carte en fondu. Désactivées automatiquement si l'utilisateur a choisi « réduire les animations ».

## Nouveautés V17

- **Position du conducteur** : barre de recherche « Ma position » (communes d'Alger + adresses précises via OpenStreetMap, ou GPS). Elle déplace le point bleu sur toutes les cartes, sert au calcul des temps de trajet et est envoyée avec la demande.
- **Ajout de professionnels** : un dépanneur / mécanicien créé à l'inscription ou par l'admin (« Ajouter un dépanneur / mécanicien ») apparaît dans la liste, sur la carte et dans les employés. Sans serveur, il est enregistré dans le navigateur (localStorage).
- **Pros en intervention** : « Appeler » et « Demander une intervention » sont désactivés.
- Bouton Google / Apple retiré (connexion par e-mail + « Créer un compte »).
- Nouvelles photos (accueil, suivi en temps réel, connexion), carte de l'accueil alignée sur les cartes de services, page « Demande de panne » plus aérée.

## Nouveautés V16

- **Carte OpenStreetMap + Leaflet** centrée sur Alger, avec des **véhicules qui roulent sur les vraies routes** (itinéraires calculés par OSRM), comme dans une appli de VTC.
- **Suivi d'intervention en direct** : le dépanneur se déplace sur la carte jusqu'à votre position, avec la distance et le temps restants mis à jour en continu.
- **Deux thèmes** : sombre (`/` ou `/v1`) et clair (`/v2`), avec un sélecteur en haut de l'écran.
- Correction : l'appli ne devient plus blanche quand on autorise la position GPS.

> Une connexion Internet est nécessaire pour la carte, les itinéraires et les photos.

## Carte GPS (Leaflet + OpenStreetMap)

- La carte interactive utilise **Leaflet** et **OpenStreetMap / CARTO** avec calcul d'itinéraire **OSRM**.
- Autorisez la géolocalisation dans votre navigateur pour centrer automatiquement la carte sur votre position réelle.
- En cas de refus ou d'indisponibilité du GPS, un message explicatif s'affiche et la carte se centre par défaut sur **Alger Centre / Boumerdès**.
