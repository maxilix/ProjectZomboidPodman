# ARCHA1E/PZ-SM (Project Zomboid Server Manager)

| | |
|---|---|
| URL | https://github.com/ARCHA1E/PZ-SM |
| Licence | MIT |
| Activité | 12 commits, dernier le 2026-11-12 (très actif) |
| Image | Construite localement (`pzsm:latest`), aussi installable en LXC Proxmox natif |
| B42 | Oui (testé 42.21 et 42.22.2, build Steam 26486687) |
| Podman | Non documenté ; un seul conteneur, compatible |
| Sans Steam | Non |
| Verdict | Panel + superviseur tout-en-un, **lancement Java direct** et arrêt propre ; root puis gosu |

## Fichiers clés

`docker/Dockerfile` (multi-étapes), `docker/entrypoint.sh`, `docker-compose.yml`,
`apps/server/src/services/{supervisor,steam,workshopDownloader,backups,mods,rcon,scheduler,buildAnalyzer}.ts`,
`apps/web/` (front), `packages/pz-formats/`, `install/lxc-install.sh`, `install/pve-create-lxc.sh`.

## Fonctionnement

### Image
- Étape build : `node:22-bookworm-slim` + pnpm → serveur Node + front compilés.
- Étape runtime : `debian:bookworm-slim` + `tini gosu curl lib32gcc-s1 lib32stdc++6 libsdl2-2.0-0:i386 locales procps`, binaire `node` copié, SteamCMD amorcé, utilisateur `pzsm` UID 1000.
- `ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]`, `STOPSIGNAL SIGTERM`, healthcheck HTTP `/healthz`.
- Un seul volume `/data` : `server/` (jeu + workshop), `zomboid/` (cachedir), `manager/` (SQLite), `backups/`, `steam/` (état SteamCMD).

### Entrypoint
- En root : ajuste UID/GID de `pzsm` selon `PUID`/`PGID`, crée les dossiers, **lie `~/Steam` vers `/data/steam`** (les manifests SteamCMD survivent à la recréation → MAJ en delta), `chown -R` **seulement si le propriétaire diffère** (le jeu fait ~7 Go), puis `exec gosu pzsm`.

### Superviseur (`supervisor.ts`)
- Lit `ProjectZomboid64.json` (`mainClass`, `classpath`, `vmArgs`), retire `-Xmx/-Xms`, ajoute les siens, `-Drconlo=true`, `-Ddeployment.user.cachedir=…`, arguments JVM supplémentaires.
- **Lance `java` directement** (`jre64/bin/java … -cp … zombie.network.GameServer -cachedir=… -servername …`), `LD_LIBRARY_PATH` reconstruit — **sans `LD_PRELOAD=libjsig.so`** [?].
- `-adminusername/-adminpassword` **seulement si la base du monde n'existe pas** (mot de passe aléatoire mémorisé et affiché dans le panel).
- Mot de passe RCON généré, RCON lié à 127.0.0.1 (`-Drconlo=true`), jamais publié.
- Détection de « prêt » et de motifs fatals dans la sortie.
- Arrêt : `save`, `quit` (RCON, sinon stdin), 120 s, puis SIGTERM au process Java, 30 s, SIGKILL.

### Fonctions du panel (résumé)
Options serveur/sandbox **lues depuis le jar du jeu** (types, bornes, défauts), `changeoption` à chaud,
navigateur Workshop (collections, dépendances transitives, respect du rate-limit Steam),
résolution des dossiers de version B42 (`42/`, `42.13/`, `common/`), détection mods B41-only,
téléchargements Workshop **reprenables** (session SteamCMD relancée sur « No Connection »),
sauvegardes/restauration planifiées, tâches cron, rôles B42, sélecteur de branche Steam,
analyse du build et diff après MAJ, journal d'audit.

### Branche Steam
- `steam.ts` passe **toujours** `-beta <branche|public>` : « sans `-beta public`, SteamCMD reste sur la dernière branche choisie » (contredit Danixu, voir CLAUDE.md F26).

## Compatibilité Podman

- Un conteneur, un volume : simple à passer en Quadlet.
- Root puis gosu : mêmes remarques que Danixu (subuid) ; `PUID`/`PGID` inutiles avec `keep-id` mais l'image exige de démarrer en root pour le `usermod`.
- `ulimits nofile 65536` → `Ulimit=nofile=65536:65536`.
- Panel HTTP 8080 en clair : à mettre derrière un proxy TLS.

## Avantages

- Lancement Java direct + arrêt `save`/`quit` correct.
- Admin password seulement au premier démarrage (corrige F17).
- RCON localhost + mot de passe généré.
- État SteamCMD persistant (MAJ delta), `chown` conditionnel.
- Gestion des mods B42 la plus avancée (versions de dossiers, dépendances, reprise).
- Options découvertes depuis le jeu lui-même → pas de liste codée en dur à maintenir.

## Défauts

| Gravité | Défaut |
|---|---|
| Moyenne | Pas de `LD_PRELOAD=libjsig.so` en lançant Java directement : le chaînage des signaux JVM/natifs pourrait différer de `start-server.sh` [?]. |
| Moyenne | Démarrage en root, `usermod` à l'exécution. |
| Moyenne | Panel exposé en HTTP ; surface d'attaque plus large (Node + web). |
| Faible | Jeune (12 commits). Pas de mode sans Steam. |

## À reprendre dans PZP

- `-adminpassword` seulement si `db/` absent ; secret généré et persisté.
- `-Drconlo=true` (à vérifier) + RCON non publié.
- Lien `~/Steam` → volume persistant.
- `chown` conditionnel (si jamais un chown est nécessaire).
- Reprise des téléchargements Workshop ; résolution `42.x/` > `42/` > `common/`.
- Lecture de `ProjectZomboid64.json` plutôt que modification par `sed`.

## À éviter

- Omettre `libjsig.so` sans l'avoir vérifié.
