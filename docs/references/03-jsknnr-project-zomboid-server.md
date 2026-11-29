# jsknnr/project-zomboid-server

| | |
|---|---|
| URL | https://github.com/jsknnr/project-zomboid-server |
| Licence | MIT |
| Activité | 34 commits, dernier le 2026-02-06 (« updates for running b42 ») — antérieur au passage en stable |
| Image | `docker.io/sknnr/zomboid-dedicated-server` (+ chart Helm) |
| B42 | Partiel (adapté pendant la bêta ; bugs B42 identifiés par nikitapilgrim) |
| Podman | **Oui, documenté** : Makefile buildah/podman, section Podman du README |
| Sans Steam | Non |
| Verdict | Le plus « Podman natif », mais bugs de config B42 et MAJ à chaque démarrage |

## Fichiers

`container/Containerfile`, `container/entrypoint.sh`, `container/config_editor.py`,
`helm/` (Deployment, PVC, Service), `makefile` (buildah + podman), `util/mods_list.py`
(génère les listes d'IDs depuis un YAML), workflows de publication image/chart.

## Fonctionnement

### Image
- `FROM debian:12-slim`. Utilisateur `steam` **UID/GID 10000** (fixe, par principe : éviter les collisions avec les UID de l'hôte ; l'auteur refuse de le rendre configurable).
- Paquets : `ca-certificates curl lib32gcc-s1 python3 locales vim`.
- `rcon-cli` gorcon 0.10.3 téléchargé depuis GitHub (**sans vérification de somme**).
- SteamCMD installé et amorcé au build ; `steamclient.so` copié dans `~/.steam/sdk64`.
- `USER steam` : jamais root.
- `JAVA_HOME=/home/steam/zomboid/jre64` (JRE fournie par le jeu).
- Beaucoup de variables avec valeurs par défaut dans l'image (`PUBLIC=true`, `PVP=true`, `ADMIN_PASSWORD=AdminPleaseChangeMe`…).

### Volumes
- `/home/steam/zomboid` (jeu) et `/home/steam/zomboid_data` (`-cachedir`).

### Démarrage (`entrypoint.sh`)
1. `SERVER_IP` = `hostname -i` si vide ou `0.0.0.0` (« PZ ne se lie pas à 0.0.0.0 »).
2. `MAX_MEMORY` obligatoire.
3. SteamCMD `app_update 380870 [-beta $BETA_BRANCH] validate` **à chaque démarrage** ; en cas d'échec, supprime `appmanifest_380870.acf` et réessaie une fois.
4. `trap 'shutdown' TERM`.
5. `init_server` : si pas d'ini ou de SandboxVars → lance le serveur, **`sleep $INIT_TIMEOUT` (60 s)**, puis arrêt (SIGTERM direct au binaire), `sleep 10`.
6. `modify_jvm_config` : retire `-Xmx`/`-Xms` et ajoute `-Xmx=-Xms=MAX_MEMORY`.
7. `modify_server_config` : écrit ~15 clés à chaque démarrage (SaveWorldEveryMinutes, BackupsCount, BackupsPeriod, UDPPort, DefaultPort, Map, MaxPlayers, PauseEmpty, PingLimit, PVP, Public, PublicName, SteamVAC, **AntiCheatProtectionType21**, + mods/RCON/mot de passe si définis).
8. Lancement direct : `LD_PRELOAD=…libjsig.so ProjectZomboid64 -cachedir=… -ip … -port … -adminusername … -adminpassword … -servername …` en arrière-plan, puis `wait` + `tail --pid`.

### Arrêt
- Si `RCON_PASSWORD` et `RCON_PORT` définis : `rcon … quit`. Sinon `kill -15` sur le PID de `ProjectZomboid64` (le binaire lui-même, pas le wrapper).
- `tail --pid=$pid -f /dev/null` garde le conteneur vivant jusqu'à la sortie réelle.

## Bugs confirmés

1. **Collage de lignes dans l'ini** (reproduit) : `config_editor.py` ajoute `clé=valeur\n` à la fin d'un fichier sans saut de ligne final → `ChatMessageSlowModeTime=3AntiCheatProtectionType21=true`. Le serveur journalise une erreur de parsing et ignore la valeur (CLAUDE.md F5/F6).
2. **Clé obsolète** : `AntiCheatProtectionType21` n'existe plus en B42 → déclenche systématiquement le bug 1 au premier démarrage.
3. **`-Xms = -Xmx` avec ZGC** : réserve tout le heap en mémoire partagée au démarrage.

(Les trois sont corrigés dans le `config_editor.py` de nikitapilgrim.)

## Compatibilité Podman

- Pensé pour : volumes nommés, `podman run` documenté, Makefile buildah.
- Bind mount : UID 10000 → `podman unshare chown 10000:10000 dossier` ou `--userns=keep-id:uid=10000,gid=10000`.
- `hostname -i` : fonctionne sous pasta et slirp4netns.
- Le délai d'arrêt n'est pas documenté (Podman = 10 s par défaut, insuffisant).

## Avantages

- Non-root strict, UID élevé, image Debian slim.
- Lancement direct du binaire, arrêt RCON ou SIGTERM au bon PID.
- Chart Helm (Kubernetes).
- Utilitaire YAML → listes `WorkshopItems`/`Mods` dans l'ordre de chargement.
- Retry SteamCMD avec suppression du manifest (contourne « Missing configuration »).

## Défauts

| Gravité | Défaut |
|---|---|
| Haute | Bugs ini 1 et 2 ci-dessus. |
| Moyenne | `validate` + MAJ à chaque démarrage (lent, imprévisible). |
| Moyenne | Premier lancement basé sur `sleep 60` : trop court sur une machine lente (génération du monde), sans vérification. |
| Moyenne | Écrase ~15 clés à chaque démarrage avec des défauts d'image (`PUBLIC=true`, `PVP=true`) : impossible d'éditer ces clés à la main. |
| Moyenne | `-Xms=-Xmx` imposé (ZGC). |
| Faible | Pas de mode sans Steam, pas de `\` B42, pas de `UPnP=false`. |
| Faible | Bloc « Set our variables » dupliqué dans l'entrypoint. |
| Faible | `rcon-cli` téléchargé sans checksum ; `vim` dans l'image. |
| Faible | Dernière MAJ avant B42 stable. |

## À reprendre dans PZP

- Makefile buildah/podman, section Podman, chart Helm (plus tard).
- Arrêt via RCON `quit` avec repli SIGTERM sur le **binaire**.
- Idée de l'outil YAML pour l'ordre des mods.

## À éviter

- Ajout de clé en fin de fichier sans saut de ligne ; écrire des clés non vérifiées pour B42.
- Imposer des valeurs d'image à chaque démarrage.
