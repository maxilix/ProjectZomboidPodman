# Jefersonnnn/zomboid-dedicated-server

| | |
|---|---|
| URL | https://github.com/Jefersonnnn/zomboid-dedicated-server |
| Licence | **GPL-3.0** (hérité de Renegade-Master) → idées seulement pour PZP (MIT) |
| Activité | 38 commits, dernier le 2026-11-13 (fork de Renegade-Master, réécrit en 2026) |
| Image | Construite localement (`zomboid-dedicated-server:local`) |
| B42 | Oui, spécifiquement (testé build 26486687 d'après ses logs) |
| Podman | Non documenté ; compatible (gère le démarrage déjà non privilégié) |
| Sans Steam | Oui : `USE_STEAM=false` → `-nosteam` |
| Verdict | **Le plus soigné côté B42** ; très jeune, orienté Dokploy, docs en portugais |

## Fichiers

`docker/zomboid-dedicated-server.Dockerfile`, `src/entrypoint.sh` (correction des droits),
`src/run_server.sh` (cycle de vie), `src/pzconfig.py` (édition ini/json), `src/pz-console`,
`scripts/pz-backup`, `tests/test_pzconfig.py`, `docs/operacao.md`, `docker-compose.yaml`,
`.env.example`.

## Fonctionnement

### Image
- `FROM docker.io/steamcmd/steamcmd:ubuntu-24` (base maintenue, reconstruite quotidiennement en amont).
- Installe `python3 tzdata`, supprime l'utilisateur `ubuntu` (UID 1000) pour créer `steam` en UID 1000.
- Amorce SteamCMD en tant que `steam`, crée `~/.steam/sdk32|sdk64` → vérifie `steamclient.so`.
- Repasse `USER root` : l'entrypoint démarre en root uniquement pour corriger les droits des volumes puis abandonne ses privilèges (`setpriv`) ; s'il démarre déjà non privilégié, il continue directement.
- FIFO console dans `/home/steam/.run/console.fifo` (pas `/tmp` : `fs.protected_fifos` empêcherait même root d'écrire dans la FIFO d'un autre utilisateur dans un dossier sticky).

### Volumes (compose)
- `${PZ_SERVER_DIR:-/srv/zomboid/server}` → `/home/steam/ZomboidDedicatedServer` (jeu + mods, reconstructible).
- Volume nommé `pz_data` = bind (`driver_opts type=none,o=bind`) vers `/srv/zomboid/data` → `/home/steam/Zomboid` (à sauvegarder ; visible par les sauvegardes de volumes Dokploy).
- `mem_limit` (défaut 6g), `cpus` 1.5, `cpu_shares` 512, rotation des logs.

### Cycle de vie (`run_server.sh`)
1. `load_settings` : défauts, `ADMIN_PASSWORD` obligatoire, `BIND_IP` = première IP de `hostname -I` si vide/0.0.0.0.
2. `install_or_update` : installe si `start-server.sh` absent ; met à jour **seulement** si `UPDATE_ON_START=true` ; SteamCMD ×3, le code retour est ignoré, le succès = fichier présent ; log du buildid lu dans `appmanifest_380870.acf`. Toujours `-beta "$GAME_VERSION"` (défaut `public`) + `validate`.
3. `generate_initial_config` : si `<name>.ini` ou `<name>_SandboxVars.lua` absent, lance le serveur et attend leur apparition (jusqu'à `FIRST_RUN_TIMEOUT=900` s), puis `stop_server`.
4. `apply_settings` : table `VARIABLE:CléIni` appliquée **seulement si la variable est définie** (`${!var+set}`) via `pzconfig.py ini-set` ; puis `pzconfig.py jvm --heap --gc` (réappliqué car `validate` restaure le JSON).
5. `start_server` : `start-server.sh -cachedir=… -adminusername … -adminpassword … -ip … -port … -servername … -steamvac … [-nosteam] <&3 &`.
6. `trap on_signal SIGTERM SIGINT` → `stop_server` : `quit` sur la FIFO, attente `SHUTDOWN_TIMEOUT=90` s, puis SIGTERM au PID, 15 s, SIGKILL.

### Variables principales
`ADMIN_PASSWORD` (oblig.), `SERVER_NAME`, `ADMIN_USERNAME`, `MAX_RAM=4g`, `JVM_GC=G1GC|ZGC`,
`GAME_VERSION=public`, `UPDATE_ON_START=false`, `USE_STEAM`, `STEAM_VAC`, `BIND_IP`,
surcharges ini : `SERVER_DISPLAY_NAME→PublicName`, `SERVER_PASSWORD→Password`, `MAX_PLAYERS`,
`PUBLIC_SERVER→Open`, `LIST_IN_BROWSER→Public`, `PAUSE_ON_EMPTY`, `AUTOSAVE_INTERVAL→SaveWorldEveryMinutes`,
`MOD_NAMES→Mods`, `MOD_WORKSHOP_IDS→WorkshopItems`, `MAP_NAMES→Map`, `DEFAULT_PORT`, `UDP_PORT`,
`FIRST_RUN_TIMEOUT`, `SHUTDOWN_TIMEOUT`.

### Outils
- `pz-console` : envoie une commande au serveur via la FIFO (sans RCON).
- `scripts/pz-backup` : sauvegarde/restauration.
- `pzconfig.py` : écritures atomiques, refuse d'ajouter une clé inconnue, testé (pytest).

## Compatibilité Podman

- Démarrage en root (= utilisateur hôte en rootless) puis passage en UID 1000 → les fichiers hôte appartiennent à un subuid (ex. 100999) ; utiliser `podman unshare` pour les éditer.
- Mieux : `--userns=keep-id:uid=1000,gid=1000` → le conteneur démarre directement en UID 1000 = votre utilisateur ; l'entrypoint détecte qu'il n'est pas root et continue.
- `driver_opts type=none,o=bind` : supporté par `podman volume create --opt …`.
- `env_file` avec `required: false` (Compose 2.24+) : risque avec podman-compose ; préférer `docker compose` sur le socket Podman ou Quadlet.
- `hostname -I` sous pasta renvoie l'IP copiée de l'hôte : OK.

## Avantages

- Documentation B42 la plus juste : `\` obligatoire devant chaque mod, guillemets simples pour préserver les `\`, ZGC vs G1GC expliqué.
- MAJ **opt-in** (aucune surprise au redémarrage), buildid journalisé.
- Variables appliquées seulement si définies → l'`.ini` reste éditable à la main.
- `pzconfig.py` testé, atomique, n'invente pas de clés.
- Génération initiale de la config avec attente réelle des fichiers (pas un `sleep`).
- Limites mémoire/CPU raisonnées dans le compose.
- `pz-console` sans RCON.

## Défauts

| Gravité | Défaut |
|---|---|
| Moyenne | Le repli SIGTERM vise le PID de `start-server.sh` → JVM orpheline (voir CLAUDE.md F3). N'arrive que si `quit` ne répond pas en 90 s. |
| Moyenne | Lance `start-server.sh` (wrapper qui renvoie toujours 0) : un crash n'est pas distinguable d'un arrêt normal. |
| Moyenne | Licence GPL-3.0 : pas de copie de code dans un projet MIT. |
| Faible | Très récent (une semaine d'existence au 14/11/2026), une seule personne. |
| Faible | Fichiers `__pycache__` commités. |
| Faible | Docs en portugais, fuseau `America/Sao_Paulo` par défaut, orienté Dokploy. |
| Faible | `-beta public` + `validate` systématiques à chaque MAJ (effet de `-beta public` contesté, voir F26). |
| Faible | Pas de RCON, pas de healthcheck, `-adminpassword` en clair dans `ps`. |
| Faible | `UPnP` non forcé à `false`. |

## À reprendre dans PZP (en réécrivant)

- `UPDATE_ON_START=false` par défaut + journalisation du buildid.
- « Appliquer seulement si défini » et refus des clés inconnues.
- Génération initiale avec attente des fichiers + timeout.
- G1GC par défaut, ZGC optionnel.
- FIFO hors de `/tmp`, `pz-console`.
- Compatibilité « déjà non privilégié » (indispensable pour `keep-id`).

## À éviter

- SIGTERM sur le wrapper `start-server.sh`.
