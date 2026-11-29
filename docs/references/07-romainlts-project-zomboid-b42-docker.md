# romainlts/project-zomboid-b42-docker

| | |
|---|---|
| URL | https://github.com/romainlts/project-zomboid-b42-docker |
| Licence | MIT |
| Activité | 27 commits, dernier le 2026-08-22 |
| Image | Construite localement (`pz-b42-server:local`, `pz-b42-panel:local`) |
| B42 | Oui (nom du dépôt) |
| Podman | Non documenté |
| Sans Steam | Non |
| Langue | Docs FR + EN (`README.fr.md`, `DEBIAN-SETUP.fr.md`) |
| Verdict | Pile complète et bien commentée, mais **arrêt propre cassé** et service de sauvegarde fragile |

## Fichiers

`docker-compose.yml`, `server/Dockerfile`, `server/entrypoint.sh`, `server/start-server.sh`,
`server/backup-runner.sh`, `server/defaults/server.ini.template`, `scripts/{backup,rcon,install-snapshot}.sh`,
`caddy/Caddyfile`, sous-module `panel/upstream` (fork de fpsacha/zomboid-control-panel),
`.githooks/pre-push`, CI.

## Fonctionnement

### Services (compose `pz-b42`)
- **pz-server** : `debian:bookworm-slim` + SteamCMD + `rcon-cli` + `gosu rsync…`, utilisateur `pz` (UID/GID en argument de build), volumes `pz-install` (`/pz-server`) et `zomboid-data` (`/zomboid`). Ports 16261, 16262 **et 16263**/udp. `stdin_open`, `tty`. `stop_grace_period: 120s`. **Healthcheck RCON** (`rcon … players`), `start_period` 900 s.
- **panel** : Zomboid Control Panel (Node) construit depuis le sous-module ; accès en option au socket Docker (`PANEL_DOCKER_CONTROL`, avertissement « DANGER » très clair, `/dev/null` monté par défaut).
- **backup** : même image, `backup-runner.sh` quotidien (`BACKUP_AT=04:00`, `BACKUP_KEEP=7`), volume de données monté **en lecture seule**.
- **caddy** (profil `proxy`) : HTTPS + filtrage par IP (`PANEL_ALLOWED_IPS`).

### `entrypoint.sh` (root → gosu)
- `groupmod/usermod` selon `PUID/PGID`, puis **`chown -R` de l'installation (~7 Go), des données et de SteamCMD à chaque démarrage**, puis `exec gosu pz`.
- `install_or_update` si binaire absent **ou `UPDATE_ON_START=true` (défaut)** ; `validate` ; code retour ignoré, succès = présence de `ProjectZomboid64` ; sinon `fatal` avec message (branches connues, « Missing configuration » = branche inexistante) **et pause `FATAL_DELAY=60` s** pour éviter la boucle de redémarrage.
- Journalise le buildid de l'`appmanifest`.
- Documente que `download_depot` est impossible en anonyme (« missing license for depot ») → **snapshot du volume** (`install-snapshot.sh`, buildid dans le nom) pour figer une version.

### `start-server.sh` (le leur)
- `seed_ini` : installe un modèle d'ini au premier lancement, puis les réglages sont pilotés par le panel ; `PZ_FORCE_INI_KEYS` force la réapplication de certaines clés depuis `.env` ; `write_ini` (sed ou `printf >>`).
- JVM : `-Xmx=-Xms=SERVER_MEMORY`, `PZ_JVM_EXTRA_ARGS` (défaut `-XX:+AlwaysPreTouch`) insérés après la ligne `-Xmx` par `sed`.
- Lance `JAVA_TOOL_OPTIONS="" ./start-server.sh …` (celui **du jeu**) en arrière-plan, `PZ_PID=$!`.
- `trap term_handler SIGTERM SIGINT` → `kill -TERM "$PZ_PID"` puis `wait`.

## Bugs confirmés

1. **Arrêt sans sauvegarde** (mécanisme reproduit) : `PZ_PID` est le `start-server.sh` du jeu, qui ne fait pas `exec` (CLAUDE.md F2). SIGTERM tue ce bash, la JVM continue orpheline, le script parent sort, le conteneur s'arrête et la JVM est tuée → pas de `quit`, perte depuis la dernière sauvegarde (`SaveWorldEveryMinutes=0` par défaut !). Le healthcheck RCON montre pourtant que RCON est disponible : il suffisait d'envoyer `quit`.
2. **Service de sauvegarde qui meurt** (reproduit) : `backup-runner.sh` est en `set -euo pipefail` ; `tar …; rc=$?` dans une fonction appelée hors condition → si `tar` renvoie 1 (« file changed as we read it », fréquent sur un monde en cours d'écriture), le script sort avant `rc=$?`, laisse un `.part`, saute la rotation ; le conteneur redémarre et attend le lendemain.
3. **Collage de lignes** (reproduit) : `write_ini` ajoute avec `>>` (ini sans saut de ligne final).

## Compatibilité Podman

- Root + `chown -R` : fonctionne en rootless mais lent à chaque démarrage.
- Socket Docker : avec Podman → socket utilisateur `podman.socket` ; même risque (contrôle total des conteneurs de l'utilisateur).
- `stdin_open`/`tty` inutiles.
- Port 16263/udp publié sans usage documenté.

## Avantages

- **Healthcheck RCON** (prouve que la JVM traite des commandes, pas seulement qu'elle existe), mot de passe résolu dans le conteneur (absent de `inspect`).
- `FATAL_DELAY` contre les boucles de redémarrage.
- Snapshot d'installation pour la reproductibilité (seule méthode valable en anonyme).
- Sécurité du panel documentée honnêtement (socket, IP autorisées, Caddy).
- Bilingue FR/EN, guide d'installation Debian.

## Défauts

| Gravité | Défaut |
|---|---|
| **Critique** | Arrêt sans sauvegarde (bug 1). |
| Haute | Service de sauvegarde fragile (bug 2). |
| Moyenne | `UPDATE_ON_START=true` + `validate` par défaut. |
| Moyenne | `chown -R` de ~7 Go à chaque démarrage. |
| Moyenne | Collage de lignes ini. |
| Faible | `-Xms=-Xmx` + `AlwaysPreTouch` : toute la mémoire engagée au démarrage (choix assumé, mais coûteux). |
| Faible | Panel externe en sous-module (maintenance d'un fork). |

## À reprendre dans PZP

- Healthcheck RCON `players`.
- `FATAL_DELAY`.
- `install-snapshot.sh` (buildid dans le nom de l'archive) + doc sur l'impossibilité de `download_depot`.
- Conteneur de sauvegarde séparé avec données en **lecture seule**.
- Documentation bilingue et avertissements de sécurité explicites.

## À éviter

- `kill` sur le wrapper du jeu ; `set -e` autour de `tar` sans gestion explicite du code 1.
