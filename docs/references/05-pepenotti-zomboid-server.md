# pepenotti/zomboid-server

| | |
|---|---|
| URL | https://github.com/pepenotti/zomboid-server |
| Licence | MIT |
| Activité | 3 commits, dernier le 2026-09-24 (gros commits, projet planifié par jalons M1…M13) |
| Images | `zomboid/pz:local`, `zomboid/panel:local`, `zomboid/caddy:local` (construites localement) |
| B42 | Oui, **le seul à mesurer** le comportement réel (journal de vérification) |
| Podman | Non testé (Docker Desktop Windows) ; hardening compatible |
| Sans Steam | Non |
| Verdict | **Meilleure conception et meilleure source de faits B42** ; complexe et jeune |

## Fichiers clés

`compose.yaml`, `docker/pz/Dockerfile`, `docker/panel/Dockerfile`, `docker/caddy/`,
`packages/agent/src/*.ts` (superviseur Node), `packages/panel/`, `packages/pz-formats/` (parseurs
ini/sandbox/log), `fixtures/b42/` (vrais fichiers B42), `tools/fake-pz` (faux serveur),
`docs/verification-log.md`, `docs/runbook-linux.md`, `docs/runbook-windows.md`, `docs/security.md`.

## Fonctionnement

### Architecture (3 conteneurs + 1 optionnel)
- **pz** : `node:24-trixie-slim` + SteamCMD + **agent** Node (`/app/agent.mjs`) sous `tini`, `USER node` (UID 1000). Le jeu est installé à l'exécution dans le volume `pz-install` (`/opt/pz`), données dans `pz-data` (`/data`), état Steam dans `steam-home`. API agent sur 8081 (réseau interne `backend` uniquement).
- **panel** : interface web, `read_only: true`, `tmpfs /tmp`, parle à l'agent avec `AGENT_TOKEN`.
- **caddy** : HTTPS (CA interne longue durée ou Let's Encrypt via DuckDNS DNS-01).
- **duckdns** (profil) : mise à jour DNS dynamique.
- Ancre YAML `x-hardening` : `cap_drop: [ALL]`, `no-new-privileges`, rotation des logs, `restart: unless-stopped`. `mem_limit` par service.
- RCON et API agent jamais publiés.

### Agent (superviseur)
- Lance le serveur avec `spawn(..., { detached: true })` → **nouveau groupe de processus** ; les signaux sont envoyés au groupe (`process.kill(-pid, sig)`).
- Arrêt : `quit` (stdin/RCON) → attente → SIGTERM groupe → SIGKILL.
- Toute sortie non demandée = crash (car `start-server.sh` renvoie toujours 0) ; watchdog avec détection de boucle de crash (arrêt après N échecs).
- Échec rapide si le serveur demande un mot de passe admin sur stdin (`Enter new administrator password`).
- Passe `-Duser.language=en -Duser.country=US`.
- Force dans l'ini : `RCONPort`, `RCONPassword`, `DefaultPort`, `UDPPort`, `UPnP=false`, `Mods`, `WorkshopItems`, `Map`.
- SteamCMD : retry de « Missing configuration », suppression des codes ANSI `ESC[0m`.
- Sauvegardes à chaud de la base du panel via `VACUUM INTO`.

### Journal de vérification (le plus précieux)
Faits mesurés (Windows natif 42.20.4 puis Docker Desktop) repris dans CLAUDE.md §2 :
ligne `SERVER STARTED` (~76 s), `quit` = code 0 en ~9 s, ini sans saut de ligne final et réécrit
au démarrage (clés inconnues supprimées), `UPnP=true` et `SaveWorldEveryMinutes=0` par défaut,
SandboxVars réécrit à chaque démarrage, `start-server.sh` sans `exec` et `exit 0`, vmArgs par
défaut, « Missing configuration » à la première installation, buildid public 24909836 (sept. 2026),
installation 6,9 Go, format `mod.info` (`require=\A,\B,`), `-adminpassword` réappliqué à chaque
démarrage. Questions restées ouvertes : précédence `-Xmx`, IP sources vues à travers Docker,
chemins Workshop, effet de SIGTERM direct sur la sauvegarde.

## Compatibilité Podman

- `cap_drop: ALL`, `no-new-privileges`, `read_only`, réseaux internes : supportés par Podman.
- Caddy a besoin de `cap_add: NET_BIND_SERVICE` (capacité de fichier du binaire officiel) — noté par l'auteur.
- Volume partagé vide : le premier conteneur qui le monte fixe le propriétaire (problème EACCES rencontré et corrigé) — même piège sous Podman.
- 4 services + ancres YAML + profils : préférer `docker compose` sur socket Podman ou des Quadlets (un `.container` par service + `.network`).

## Avantages

- Supervision correcte (groupe de processus, crash vs arrêt, boucle de crash).
- Sécurité : moindre privilège partout, rien d'inutile publié, secrets générés par `scripts/init-env.mjs`.
- **Faits B42 mesurés** et fixtures réelles → tests fiables.
- Faux serveur `tools/fake-pz` pour tester l'agent sans Steam.
- Panel bilingue (EN/ES), HTTPS soigné.

## Défauts

| Gravité | Défaut |
|---|---|
| Moyenne | Très jeune (3 commits), validé surtout sur Windows/Docker Desktop. |
| Moyenne | Lourd : Node 24 dans le conteneur de jeu, 3–4 conteneurs, chaîne de build npm. |
| Faible | Pas de mode sans Steam. |
| Faible | Plusieurs questions B42 encore ouvertes (voir plus haut). |

## À reprendre dans PZP

- **Le journal de vérification** comme méthode (tableau de faits sourcés, cf. CLAUDE.md §2).
- Groupe de processus dédié + signaux au groupe.
- Détection de crash indépendante du code retour ; arrêt après boucle de crash.
- Échec rapide sur l'invite de mot de passe admin.
- `-Duser.language=en`.
- Faux serveur pour les tests.
- Ancre de hardening (`cap_drop ALL`, `no-new-privileges`) → `DropCapability=all`, `NoNewPrivileges=true` en Quadlet.

## À éviter

- Embarquer un runtime Node dans le conteneur de jeu pour PZP (bash + python suffisent au MVP).
