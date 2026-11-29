# meshi-team/project-zomboid-server

| | |
|---|---|
| URL | https://github.com/meshi-team/project-zomboid-server |
| Licence | MIT |
| Activité | 43 commits, dernier le 2026-08-30 |
| Image | `ghcr.io/meshi-team/project-zomboid-server` (une release par buildid Steam, vérification toutes les 6 h) |
| B42 | Oui (branche publique) ; pas de gestion du `\` des mods |
| Podman | Non documenté ; s'exécute en root dans le conteneur |
| Sans Steam | Oui : `NO_STEAM=1` |
| Verdict | Bonne chaîne de publication et gestion Workshop ; **aucun arrêt propre** |

## Fichiers

`zomboid-server/Dockerfile`, `zomboid-server/scripts/{entrypoint,init-server,server-base-variables}.sh`,
`zomboid-server/scripts/config/` (Python ~1400 lignes : `main.py`, `server_manager.py`,
`workshop_manager.py`, `collection_resolver.py`, `workshop_manifest.py`, `utils.py`),
`zomboid-server/scripts/build/` (`install-admin-console.sh`, `admin-console.sh`, `find_build_id.sh`,
`generate-defaults.sh`), `defaults/`, workflows (`check-updates.yml`), `docs/`.

## Fonctionnement

### Image
- `FROM ghcr.io/steamcmd/steamcmd:ubuntu-22`, `python3`.
- **Jeu installé au build** (`ARG STEAM_REFRESH` pour invalider le cache), buildid écrit dans `/PZ_BUILD_ID` et en label OCI (`com.projectzomboid.buildId`, `…version`, `…steamBranch`).
- `rcon-cli` + script `admin-console` (console RCON interactive).
- `VOLUME` : workshop (`/root/.local/share/Steam/steamapps/workshop`) et cachedir (`/root/Zomboid`).
- Tout tourne **en root**.

### Publication
- `check-updates.yml` toutes les 6 h : lit les buildids `public` et `unstable` via `app_info_print`, compare aux labels des images publiées, publie si nouveau. Gère proprement la disparition de `unstable`.

### Démarrage
1. `entrypoint.sh` : si des arguments sont fournis, `exec "$@"` ; sinon charge `server-base-variables.sh` (défauts), `mkdir mods`, **`chmod -R 777` du cachedir**, lance `config/main.py` (refuse de démarrer si la config échoue), `sleep 5`, `exec init-server.sh`.
2. `config/main.py` :
   - **Workshop** : lit `WORKSHOP_ITEMS`, `MODS`, `WORKSHOP_COLLECTIONS` ; **développe les collections** (API Steam) et déduit les IDs de mod des descriptions ; télécharge, met à l'écart (« stash ») les items obsolètes et les restaure en cas d'échec ; crée des liens vers le dossier workshop du serveur ; découvre les cartes et génère `spawnpoints`.
   - **Config** : crée l'ini/SandboxVars si absents (depuis `defaults/` ou preset), puis remplace chaque clé dont le nom « aplati » (snake/kebab/camel insensible à la casse) correspond à une variable d'environnement → n'importe quelle clé ini peut être réglée par variable.
3. `init-server.sh` : construit les arguments (`-Xmx/-Xms` avant `--`, puis `-modfolders`, `-coop`, `-nosteam`, `-cachedir`, `-debug`, admin, `-servername` (espaces → tirets), `-ip`, `-port`, `-steamvac`, `-steamport1/2`), `LD_LIBRARY_PATH` += `jre64/lib`, puis **`exec start-server.sh`**.

### Arrêt
- PID 1 = bash `start-server.sh` (du jeu), **sans trap** → SIGTERM ignoré (PID 1 sans gestionnaire) → SIGKILL après le délai → JVM tuée **sans sauvegarde**.

## Défauts

| Gravité | Défaut |
|---|---|
| **Critique** | Aucun arrêt propre (voir ci-dessus). |
| Haute | Défauts dangereux : `ADMIN_PASSWORD=admin`, `RCON_PASSWORD=admin`, et le compose **publie 27015/tcp** sur l'hôte. |
| Moyenne | `chmod -R 777` du cachedir à chaque démarrage. |
| Moyenne | Pas de `\` B42 : `is_mod_active` compare l'`id` de `mod.info` (sans `\`) avec `MODS` ; si l'utilisateur écrit le format B42 `\id`, rien ne correspond ; les mods déduits des collections sont écrits sans `\` [probable, à tester]. |
| Moyenne | Tout en root ; image lourde (jeu inclus). |
| Faible | Remplacement « aplati » des clés : collisions possibles entre variables d'environnement sans rapport et clés ini (ex. `PORT`, `DEBUG`) [à vérifier]. |
| Faible | `sleep 5` arbitraire. |

## Compatibilité Podman

- Root dans le conteneur = votre utilisateur en rootless → **fichiers hôte vous appartenant**, sans subuid : pratique.
- `VOLUME` sous `/root` : à remapper en Quadlet.
- Ajouter `--stop-timeout` ne sert à rien tant que l'arrêt n'est pas corrigé.

## Avantages

- Image **étiquetée par buildid** avec labels OCI, publication automatique fiable.
- Expansion des **collections Workshop**, stash/restore des mods, liens, génération des spawnpoints.
- Toute clé ini réglable par variable.
- Refus de démarrer si la config échoue (pas de démarrage dans un état partiel).
- `admin-console` RCON pratique.

## À reprendre dans PZP

- Labels OCI de version (`org.opencontainers.image.*`) et buildid exposé.
- Expansion des collections + stash/restore lors de la MAJ des mods (phase 2).
- Échec dur si la config ne s'applique pas.
- Surcharges ini génériques — mais avec un **préfixe explicite** (`PZ_INI_<Clé>`) pour éviter les collisions.

## À éviter

- `exec start-server.sh` en PID 1 ; `chmod 777` ; mots de passe par défaut ; RCON publié.
