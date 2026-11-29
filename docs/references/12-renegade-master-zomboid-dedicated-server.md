# Renegade-Master/zomboid-dedicated-server

| | |
|---|---|
| URL | https://github.com/Renegade-Master/zomboid-dedicated-server |
| Licence | **GPL-3.0** → idées seulement |
| Activité | 31 commits, dernier le 2024-06-06 (inactif) |
| Image | `renegademaster/zomboid-dedicated-server` |
| B42 | **Non** (ère B41) — remplacé par son fork Jefersonnnn |
| Podman | Non documenté |
| Sans Steam | Oui (`USE_STEAM=false`) |
| Verdict | **Obsolète** ; intérêt historique (ancêtre de Jefersonnnn) |

## Fichiers

`docker/zomboid-dedicated-server.Dockerfile`, `src/run_server.sh`, `src/edit_server_config.py`,
`src/install_server.scmd` (script SteamCMD), `docker-compose.yaml`, workflows.

## Fonctionnement

- Base `docker.io/renegademaster/steamcmd-minimal:2.0.0-root` (Ubuntu ancienne ; le Dockerfile remplace les sources apt par `old-releases.ubuntu.com` → distribution en fin de vie).
- Installe python et rcon ; démarre en root puis passe à l'utilisateur `steam`.
- Version du jeu : `sed "s/beta .* /beta $GAME_VERSION /"` dans le script SteamCMD.
- JVM : `sed` de `-Xmx` et du GC (`-XX:+Use<GC>`) dans `ProjectZomboid64.json`.
- `BIND_IP` = `hostname -I` (« PZ ne gère pas 0.0.0.0 »).
- Config ini via `edit_server_config.py`.
- Arrêt : `trap shutdown SIGTERM SIGINT` → si RCON activé, `rcon quit` ; sinon `pkill -P $$` (tue les **enfants directs**, c'est-à-dire `start-server.sh`, pas la JVM → même problème que F3), puis `wait` répété.

## Défauts

| Gravité | Défaut |
|---|---|
| Haute | Non maintenu, pas de B42, base Ubuntu EOL. |
| Moyenne | Sans RCON, arrêt par `pkill -P $$` → JVM orpheline. |
| Faible | Mot de passe RCON par défaut `changeme_rcon`. |

## Avantages (historiques)

- A introduit le choix du GC, l'arrêt via RCON, l'édition Python de l'ini — repris et corrigés par Jefersonnnn.

## À reprendre dans PZP

- Rien directement ; consulter la fiche Jefersonnnn.
