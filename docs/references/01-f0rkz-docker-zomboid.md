# f0rkz/docker-zomboid

| | |
|---|---|
| URL | https://github.com/f0rkz/docker-zomboid |
| Licence | MIT (réutilisable avec attribution) |
| Activité | 17 commits, dernier le 2026-07-25 |
| Image | `ghcr.io/f0rkz/docker-zomboid` (release sémantique automatique) |
| B42 | Oui (branche `public` par défaut = B42 aujourd'hui) — README périmé |
| Podman | Non documenté, mais compatible (non-root, UID 1000, un seul volume) |
| Sans Steam | Indirect : arguments supplémentaires transmis au serveur (`-nosteam` possible) |
| Verdict | **Meilleure base minimaliste** pour PZP |

## Fichiers

`Dockerfile`, `entrypoint.sh` (~200 lignes), `docker-compose.yml`, `Makefile`, `tests/entrypoint.sh`
(tests unitaires bash), `tests/integration.sh`, `AGENTS.md`, CI (`ci.yml`, `release.yml`,
`semantic-pr.yml`, dependabot).

## Fonctionnement

### Image
- `FROM ghcr.io/f0rkz/docker-steamcmd:2` (image SteamCMD du même auteur, utilisateur `steam` UID 1000).
- Ajoute uniquement l'entrypoint. `VOLUME ["/data"]`, `EXPOSE 16261/udp 16262/udp`.
- La CI vérifie un « contrat d'exécution » : `id -u` = 1000, `/data` inscriptible, `bash -n` sur l'entrypoint.

### Arborescence des données
- `/data/zomboid` : installation du jeu (`ZOMBOID_INSTALL_DIR`).
- `/data/server` : `-cachedir` (`Server/`, `Saves/`, `db/`…) (`ZOMBOID_DATA_DIR`).
- `/data/server/mods` créé.

### Démarrage
1. Validation stricte : `SERVER_NAME` (`^[A-Za-z0-9_-]+$`), `STEAMCMD_RETRIES` entier, `STEAMCMD_VALIDATE` et `STEAM_VAC` booléens, `SERVER_MEMORY` (`^[1-9][0-9]*[mMgG]$`), IDs Workshop numériques.
2. Mot de passe admin : `ADMIN_PASSWORD_FILE` > `ADMIN_PASSWORD` > `ADMINPASSWORD` > `changeme` (avertissement si défaut).
3. SteamCMD : `app_info_update` puis `app_update 380870` (+ `-beta`/`-betapassword` si `STEAM_BRANCH`, + `validate` si demandé), **à chaque démarrage**, retries avec backoff linéaire (`attempt*5` s).
4. `configure_server` : seulement si `WORKSHOP_ITEMS`, `MOD_IDS` ou `MAPS` sont définis ; normalise les listes (virgules → `;`, espaces supprimés), réécrit l'ini **ligne par ligne dans un fichier temporaire** puis `mv` (`upsert_server_option`) → robuste au fichier sans saut de ligne final.
5. `configure_memory` : `sed` de `-Xmx…` dans `ProjectZomboid64.json` (fichier temporaire + `mv`).
6. Lancement : `./ProjectZomboid64 -cachedir=/data/server -servername … -adminpassword … -steamvac … "$@" <&3 &` avec `LD_LIBRARY_PATH` et `LD_PRELOAD=jre64/lib/libjsig.so` (si présent). **Pas de `start-server.sh`.**

### Arrêt
- FIFO créée dans un `mktemp -d`, ouverte en lecture/écriture (`exec 3<>`), branchée sur stdin du serveur.
- `trap shutdown_server SIGINT SIGTERM` → écrit `save\nquit\n` sur la FIFO (une seule fois).
- Boucle `wait` tant que le PID existe (un `wait` interrompu par un signal est relancé), puis sortie avec le code du serveur.
- Compose : `init: true`, `stop_grace_period: 2m`.

### Tests
- `tests/integration.sh` : construit l'image, lance un vrai serveur, attend `SERVER STARTED`, `docker stop --timeout 120`, exige état `exited 0` **et** les lignes `saving the world` + `World saved`. C'est le seul dépôt qui **prouve** l'arrêt propre automatiquement.

## Compatibilité Podman

- Fonctionne tel quel en rootless avec un volume nommé (`podman volume create`).
- Bind mount : le dossier doit appartenir à l'UID 1000 *dans* le namespace → `podman unshare chown 1000:1000 dossier` ou `--userns=keep-id:uid=1000,gid=1000`.
- `init: true` → `--init` (catatonit) sous Podman ; sans init, le trap de bash en PID 1 fonctionne aussi (un signal avec gestionnaire est délivré au PID 1).
- `stop_grace_period` doit devenir `--stop-timeout 120` / `StopTimeout=120` en Quadlet.
- Les tests utilisent `docker` en dur : à adapter (`CONTAINER_ENGINE=podman`).

## Avantages

- Code court, lisible, défensif (`set -Eeuo pipefail`, validations, écritures atomiques).
- Arrêt propre correct **et testé**.
- Lancement direct du binaire (évite le piège `start-server.sh`, voir CLAUDE.md F2/F3).
- Non-root dès l'image, aucun `chown` à l'exécution.
- Secret par fichier (`ADMIN_PASSWORD_FILE`) → compatible Podman secrets.
- CI propre : actions épinglées par SHA, release sémantique, dependabot.
- `AGENTS.md` présent (projet pensé pour être travaillé avec des agents).

## Défauts

| Gravité | Défaut |
|---|---|
| Moyenne | Mise à jour SteamCMD **à chaque démarrage**, aucun moyen de figer la version hormis une branche (`42.19`). |
| Moyenne | README périmé : « public = Build 41 », exemple `STEAM_BRANCH: "42.19"` pour avoir B42. |
| Moyenne | Aucune génération initiale de la config : les variables mods/maps sont écrites dans un `.ini` créé vide (`touch`) avant le premier démarrage — le serveur complétera le fichier, mais aucun réglage serveur (mot de passe, MaxPlayers, RCON…) n'est géré. |
| Moyenne | `UPnP` non forcé à `false`. |
| Faible | Pas de normalisation du `\` des mods B42 (`MOD_IDS` passés tels quels). |
| Faible | `-adminpassword` sur la ligne de commande à chaque démarrage (visible dans `ps`, réappliqué). |
| Faible | `LD_LIBRARY_PATH` contient `jre64/lib/amd64` (chemin B41, inoffensif). |
| Faible | Pas de RCON, pas de sauvegarde, pas de healthcheck. |
| Faible | `save` puis `quit` sans attendre `World saved` entre les deux (sans conséquence : `quit` sauvegarde aussi). |

## À reprendre dans PZP

- La structure de l'entrypoint (validation → secrets → steamcmd → config → lancement direct → FIFO).
- `upsert_server_option` (réécriture ligne à ligne) comme base de l'éditeur ini.
- `*_FILE` pour tous les secrets.
- Le test d'intégration (critère « World saved » + `exited 0`), porté sur Podman.
- Le contrat d'exécution vérifié en CI.

## À éviter

- La mise à jour systématique au démarrage.
- Laisser la doc diverger du comportement réel.
