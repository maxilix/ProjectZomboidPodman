# Pommaq/project-zomboid-container

| | |
|---|---|
| URL | https://github.com/Pommaq/project-zomboid-container |
| Licence | **Aucune** → idées seulement |
| Activité | 21 commits, dernier le 2023-06-10 (inactif) |
| Image | Construite localement |
| B42 | **Non testé** (ère B41), probablement cassé |
| Podman | **Oui** : volumes `:Z` (SELinux), exemple d'unité systemd |
| Sans Steam | Via `CUSTOM_SERVER_PARAMETERS` |
| Verdict | Obsolète ; bonne idée de wrapper qui garantit `quit` |

## Fichiers

`Dockerfile`, `docker-compose.yml`, `tools/entrypoint.sh`, `tools/runner/` (programme **Rust** :
`main.rs`, `services/zomboid/{bootstrap,handlers,mod}.rs`, `patched-start-server.sh`), README.

## Fonctionnement

- Étape 1 : compile un wrapper Rust (`rust:1-alpine`).
- Étape 2 : `FROM docker.io/steamcmd/steamcmd:centos` (**CentOS, fin de vie**). Tout en root. Sauvegardes dans `/root/Zomboid` (lien `/saves`).
- `entrypoint.sh` : `steamcmd … app_update 380870` (sans `validate`) puis `exec runner /install_dir/start-server.sh`.
- `runner` :
  - **Patch** de `start-server.sh` si le fichier ne contient pas `exec` : le remplace par une version embarquée qui fait `exec ./ProjectZomboid64` (pour que les signaux atteignent la JVM).
  - Installe un gestionnaire de signal qui envoie **`quit\n` sur le stdin** du serveur ; attend jusqu'à `EXIT_TIMEOUT=900` s avant SIGKILL.
  - Paramètres serveur via `CUSTOM_SERVER_PARAMETERS` séparés par des virgules.
- Compose : `./game_files:/install_dir:Z`, `./saves:/root/Zomboid:Z`, `./logs:/root/Steam/logs:Z`.
- README : exemple d'unité systemd qui appelle le runner.

## Défauts

| Gravité | Défaut |
|---|---|
| Haute | Le patch remplace le `start-server.sh` de B42 (qui ne contient pas `exec`, F2) par une version **B41** : `LD_LIBRARY_PATH` avec `jre64/lib/amd64`, détection Java 32/64 bits obsolète → risque d'échec en B42. |
| Haute | Base CentOS EOL, non maintenu. |
| Moyenne | Root ; mot de passe admin par défaut `CHANGEME`. |
| Faible | Paramètres séparés par virgules (impossible d'avoir une virgule dans une valeur). |

## Avantages

- Seul dépôt utilisant `:Z` (indispensable sur Fedora/RHEL avec SELinux).
- Wrapper dédié qui garantit `quit` avec un long délai.
- Analyse correcte, dès 2023, du problème « `start-server.sh` ne propage pas les signaux ».

## À reprendre dans PZP

- `:Z` pour les bind mounts dans la doc Podman.
- L'idée du wrapper qui envoie `quit` ; mais **ne jamais réécrire les fichiers du jeu** : lancer le binaire directement.
