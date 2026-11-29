# zicstardust/project-zomboid-dedicated-server

| | |
|---|---|
| URL | https://github.com/zicstardust/project-zomboid-dedicated-server |
| Licence | **Aucune** (tous droits réservés) → idées seulement |
| Activité | 187 commits, dernier le 2026-10-26 |
| Image | Docker Hub + GHCR |
| B42 | Oui (`BUILD=stable|42|42.19|unstable|41`) |
| Podman | Non documenté |
| Sans Steam | **Oui, spécialité** : téléchargement des mods Workshop pour serveur `-nosteam` |
| Verdict | Seule source pour les mods en mode sans Steam ; nombreux défauts de robustesse |

## Fichiers

`Dockerfile`, `entrypoint.sh`, `src/{run,download_server,configure_server,mods_downloader,steamcmd,cache}.sh`,
`docker-compose.yml`, `.env_exemple`, workflows de publication.

## Fonctionnement

### Image
- `FROM debian:13.7-slim` ; `apt-get upgrade` au build ; `gosu wget curl jq locales lib32gcc-s1` ; SteamCMD dans `/opt/steamcmd` ; utilisateur `pzserver` UID 1000. `VOLUME /data`. Jeu installé dans `/app` (couche du conteneur) à chaque démarrage.

### `entrypoint.sh` (root)
- `groupmod/usermod` selon `PUID`/`PGID`, puis **`chown -R` de `/app` (jeu), `/data`, `/home/pzserver`, `/opt/steamcmd`, `/cache` à chaque démarrage**, `exec gosu pzserver run.sh`.

### `run.sh`
1. `download_server.sh` : mappe `BUILD` vers une branche (`stable/42→public`, `42.19`, `unstable`, `41→legacy41`) ; si `/cache` est un point de montage, restaure une **archive tar de SteamCMD et du jeu** (`app_<BUILD>.tar.gz`), `app_update … validate -beta <branche>`, puis ré-archive tout.
2. `configure_server.sh` : `sed Xmx8g → Xmx$MAX_RAM` dans le JSON ; si `STEAM=false`, `-Dzomboid.steam=1 → 0` dans le JSON ; `UPDATE_JRE=true` → télécharge la **dernière** JRE Zulu (17 ou 25) via l'API Azul et remplace `jre64` ; si sans Steam et `DISABLE_MOD_DOWNLOADER=false` → `mods_downloader.sh`.
3. `mods_downloader.sh` : lit `WorkshopItems` dans `/data/Zomboid/Server/server.ini`, **vide** le dossier workshop SteamCMD et `/data/Zomboid/mods`, télécharge chaque item (`+workshop_download_item 108600 <id>`), copie tous les dossiers `*/mods/*` dans `/data/Zomboid/mods`.
4. Lance `/app/start-server.sh -Duser.language=… -Ddeployment.user.cachedir=/data -- -servername … -adminusername … -adminpassword ${ADMIN_PASSWORD:-<aléatoire>}` **au premier plan, sans `exec` ni trap**.

### `steamcmd.sh`
- Boucle `while true` qui relance SteamCMD **indéfiniment** tant que le code retour n'est pas 0.

## Défauts

| Gravité | Défaut |
|---|---|
| **Critique** | Aucun arrêt propre : PID 1 = bash `run.sh` sans trap → SIGTERM ignoré → SIGKILL, pas de sauvegarde. |
| Haute | Boucle SteamCMD infinie (branche inexistante, réseau coupé → martèle Steam sans fin). |
| Haute | Mot de passe admin aléatoire **jamais affiché ni stocké** ; arguments non quotés. |
| Moyenne | `mods_downloader.sh` lit `server.ini` en dur : ignore `SERVER_NAME` ≠ `server` (aucun mod téléchargé, en silence). |
| Moyenne | Supprime et retélécharge **tous** les mods à chaque démarrage. |
| Moyenne | `chown -R` du jeu à chaque démarrage ; jeu dans la couche du conteneur (re-téléchargé ou restauré depuis un tar de ~7 Go). |
| Moyenne | Port 16262 (connexion directe) commenté dans le compose ; RCON 27015 publié. |
| Faible | `UPDATE_JRE` installe une JRE non testée par le jeu, sans checksum. |
| Faible | Pas de licence. |

## Compatibilité Podman

- Root + `chown -R` : fonctionne en rootless mais lent.
- Le cache tar suppose un bind `/cache` ; en Podman, un volume nommé suffit, mais l'idée même du cache est inutile si le jeu est dans un volume.

## Avantages

- **Seul dépôt qui gère les mods Workshop pour un serveur sans Steam** (`-Dzomboid.steam=0` + mods copiés dans `Zomboid/mods`).
- Sélection simple de la build (`BUILD=41/42/42.19`).
- Activité soutenue (187 commits), images multi-registres.

## À reprendre dans PZP

- Le principe du mode sans Steam : télécharger avec SteamCMD (`workshop_download_item 108600`) puis copier `*/mods/*` dans le dossier `mods` du cachedir.
- Variante JSON `-Dzomboid.steam=0` à comparer avec `-nosteam` [?] (lequel est nécessaire/suffisant).

## À éviter

- Boucle infinie ; secrets générés et perdus ; nom d'ini en dur ; suppression complète des mods à chaque démarrage ; JRE « dernière version ».
