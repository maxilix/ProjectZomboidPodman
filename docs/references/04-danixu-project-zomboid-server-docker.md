# Danixu/project-zomboid-server-docker

| | |
|---|---|
| URL | https://github.com/Danixu/project-zomboid-server-docker |
| Licence | **GPL-3.0** → idées seulement |
| Activité | 153 commits, dernier le 2026-10-25 — le plus mûr et le plus utilisé |
| Image | `danixu86/project-zomboid-dedicated-server` (tags par version, CI toutes les 6 h) |
| B42 | Oui (branche publique) |
| Podman | Non documenté ; fonctionne (root puis `runuser`) |
| Sans Steam | Oui : `NOSTEAM=true` |
| Verdict | Référence populaire, riche en options ; image lourde et plusieurs bugs |

## Fichiers

`Dockerfile`, `scripts/entry.sh` (421 lignes), `scripts/get_updates.sh` (CI de détection de
version, 315 lignes), `scripts/search_folder.sh` (détection des cartes de mods),
`docker-compose.yml`, `.env.template`, workflow `docker-image.yml`.

## Fonctionnement

### Image
- `FROM cm2network/steamcmd:root` ; installe `dos2unix netcat-traditional`, génère des locales supplémentaires (`EXTRA_LOCALES`, défaut `es_ES.UTF-8`).
- **Le jeu est installé au build** dans `${HOMEDIR}/pz-dedicated` (branche `STEAMAPPBRANCH`, `validate`, 3 essais pour contourner « Missing configuration »). Image d'environ 10 Go (chiffre cité par lucbece).
- `HEALTHCHECK nc -z -u -w 2 127.0.0.1 16261`.
- `EXPOSE 16261-16262/udp 27015/tcp`.

### Publication
- Workflow toutes les 6 h : `get_updates.sh` compare la version Steam aux tags Docker Hub, publie un tag par version (+ numéro de révision si le Dockerfile/les scripts changent).
- Permet de **figer par tag ou digest** (lucbece épingle `@sha256:…`).

### Volumes (compose)
- `./data` → `/home/steam/Zomboid` (cachedir par défaut).
- `./workshop-mods` → `/home/steam/pz-dedicated/steamapps/workshop`.
- Le dossier du jeu n'est **pas** un volume.

### Démarrage (`entry.sh`, exécuté en root)
1. `FORCEUPDATE=true` → `app_update … validate` au démarrage (écrit dans la couche du conteneur).
2. Construit `ARGS` : `-Xms/-Xmx` (`MEMORY` ou `MIN_MEMORY`/`MAX_MEMORY`), `-coop`, `-nosteam`, `-cachedir`, `-modfolders`, `-debug`, `-adminusername/-adminpassword`, `-servername`, `-ip`, `-port`, `-steamvac`, `-steamport1/2`…
3. Génère/édite l'ini via `set_ini_option` (sed si la clé existe, sinon `printf … >>`) : `Password`, `RCONPassword`, `Public`, `PublicName`, `Mods`, `WorkshopItems`, `Map` (détection automatique des cartes de mods via `search_folder.sh`), `UDPPort`… `SELF_MANAGED_MODS=true` laisse `Mods`/`WorkshopItems` intacts.
4. `SERVERPRESET` → copie d'un preset SandboxVars (`SERVERPRESETREPLACE` pour écraser).
5. Avertit si `LANG` n'est pas une locale générée.
6. `LD_LIBRARY_PATH` += `jre64/lib` (contournement du `libjsig.so` non préchargé).
7. `chown -R steam:steam workshop Zomboid` + `chmod 755 Zomboid` **à chaque démarrage**.
8. FIFO `/tmp/pz-console`, ouverte en `exec {CONSOLE_FD}<>` ; `runuser -u steam -- ./start-server.sh "${ARGS[@]}" <fifo &`.

### Arrêt
- `trap shutdown_server TERM INT` → `quit` sur la FIFO, boucle `wait` robuste aux signaux répétés (n'abandonne pas une sauvegarde en cours sur un 2ᵉ Ctrl+C).
- `stop_grace_period: 120s` dans le compose.
- Fonctionne car `quit` arrive sur le stdin hérité par la JVM (le wrapper `start-server.sh` n'est pas visé par un signal).

## Bugs confirmés / probables

1. **`IP`** : `ARGS+=("${IP}" "-ip" "${IP}")` → l'IP est passée une fois de trop comme argument positionnel parasite.
2. **Collage de lignes** (reproduit) : `set_ini_option` ajoute avec `>>` ; si la clé est absente d'un ini sans saut de ligne final, elle est collée à la dernière ligne.
3. **Healthcheck sans valeur** : `nc -z -u` ne peut pas tester un port UDP (pas de poignée de main) → toujours « healthy ».
4. **`-modfolders`** passé par défaut (`MODFOLDERS=workshop,steam,mods`) alors que 42.20.4 le rejette (« unknown option », d'après lucbece).
5. **`FORCEUPDATE`** met à jour dans la couche éphémère : perdu à la recréation du conteneur.

## Compatibilité Podman

- Rootless : root du conteneur = votre utilisateur ; `runuser` vers UID 1000 = subuid hôte. Les fichiers de `./data` deviennent illisibles sans `podman unshare`.
- Le `chown -R` à chaque démarrage fonctionne en rootless (dans le namespace) mais est lent.
- `stop_grace_period` → `--stop-timeout`.
- Image très lourde à tirer (~10 Go).

## Avantages

- Le plus complet en options (coop, presets sandbox, cartes de mods détectées, locales, `SELF_MANAGED_MODS`).
- `NOSTEAM` supporté.
- Arrêt propre par FIFO, gestion soignée des signaux répétés.
- Images versionnées par build → reproductibilité réelle (tag/digest).
- Commentaires abondants expliquant chaque contournement.
- Documente le format B42 `\mod1;\mod2`.

## Défauts

| Gravité | Défaut |
|---|---|
| Haute | Bug `IP` (argument parasite). |
| Moyenne | Collage de lignes ini ; healthcheck inopérant ; `-modfolders` obsolète. |
| Moyenne | Démarre en root, `chown -R` à chaque démarrage. |
| Moyenne | Image énorme ; MAJ runtime éphémère. |
| Faible | Nombreux alias de variables (`SERVERNAME`, etc.) ; licence GPL. |
| Faible | Port RCON 27015/tcp publié par défaut dans le compose. |

## À reprendre dans PZP (en réécrivant)

- FIFO + boucle `wait` robuste aux signaux multiples.
- Détection des cartes dans les mods (`search_folder.sh`), presets SandboxVars.
- CI qui compare le buildid Steam à ce qui est publié (pour l'image PZP : déclencher les tests sur nouveau build).
- Avertissement de locale non générée.

## À éviter

- Jeu dans l'image ; `chown -R` à chaque démarrage ; healthcheck UDP par `nc`.
