# CLAUDE.md — PZP (Project Zomboid Podman)

Ce fichier guide Claude Code (et tout contributeur) sur le projet **PZP** : un serveur dédié
**Project Zomboid Build 42** conçu d'abord pour **Podman rootless + Quadlet/systemd**, qui reprend
les bonnes idées de 15 dépôts existants et corrige leurs défauts.

Les fiches détaillées des dépôts étudiés sont dans `docs/references/`. Lis la fiche concernée
avant de reprendre une idée ou du code d'un dépôt.

Création de mods Project Zomboid (structure B42, `mod.info`, Workshop, outils) : voir `mods/CLAUDE.md`.

---

## 1. Objectif

Fournir une image OCI et des unités Quadlet qui permettent de :

- installer et faire tourner un serveur dédié PZ B42 (app Steam `380870`, connexion anonyme) ;
- en mode **Steam** (par défaut) ou **sans Steam** (`-nosteam`) ;
- sous **Podman rootless** sans `sudo`, avec des fichiers de données lisibles par l'utilisateur hôte ;
- **sans jamais perdre le monde** à l'arrêt (arrêt propre garanti et testé) ;
- avec des mises à jour **contrôlées** (jamais de mise à jour surprise au redémarrage) ;
- avec sauvegardes, restauration et gestion des mods B42.

### Hors périmètre (pour l'instant)

- Panel web (voir PZ-SM, pepenotti, romainlts pour plus tard).
- Bot Discord, déploiement cloud/Terraform (voir lucbece).
- ARM64 (pas de binaires serveur ARM officiels ; l'émulation FEX d'EthanHand n'est pas un objectif).
- Docker : doit fonctionner, mais n'est pas la cible de conception ni de test principale.

---

## 2. Faits B42 établis (base de conception)

Niveau de confiance : **[M]** mesuré par un dépôt sur un vrai serveur, **[R]** reproduit par nous,
**[C]** convergent dans plusieurs dépôts, **[?]** à vérifier avant de s'appuyer dessus.

| # | Fait | Source |
|---|---|---|
| F1 | B42 est la branche Steam `public` depuis le 29/07/2026. `unstable` n'existe plus (elle revient lors des cycles bêta). Branches connues : `legacy41`, `42.19`. | [C] Danixu, romainlts, meshi, Jefersonnnn |
| F2 | `start-server.sh` du jeu **ne fait pas `exec`** : il lance `./ProjectZomboid64 "$@"` sous `LD_PRELOAD=libjsig.so` puis fait **toujours `exit 0`**. | [M] pepenotti |
| F3 | Envoyer SIGTERM au PID de `start-server.sh` tue bash et laisse la JVM orpheline ; elle sera tuée par SIGKILL avec le conteneur → **pas de sauvegarde**. | [R] reproduit avec un script équivalent |
| F4 | `quit` (stdin ou RCON) sauvegarde et quitte avec le code 0 en ~9 s sur un petit monde. `save` affiche `World saved`. | [M] pepenotti, test d'intégration f0rkz |
| F5 | Le `.ini` serveur n'a **pas de saut de ligne final**. Ajouter une clé avec `>>` la colle à la dernière ligne (`ChatMessageSlowModeTime=3AntiCheatProtectionType21=true`). | [M] pepenotti (Windows), nikitapilgrim (Linux B42.21) ; [R] bug reproduit sur Danixu, romainlts, jsknnr |
| F6 | Le serveur **réécrit tout le `.ini`** au démarrage, sur `changeoption` et `reloadoptions` : clés inconnues et commentaires utilisateur supprimés. Une valeur mal formée est journalisée (`IntegerConfigOption.parse()`) et ignorée. | [M] pepenotti |
| F7 | `UPnP=true` par défaut (à forcer à `false` en conteneur). `SaveWorldEveryMinutes=0` par défaut. `BackupsOnStart=true`. | [M] pepenotti |
| F8 | `AntiCheatProtectionType21` n'existe plus en B42 (remplacé par `AntiCheatSafety`, `AntiCheatSpeed`…). | [C] nikitapilgrim |
| F9 | `Mods=` en B42 exige un **antislash devant chaque ID** : `Mods=\damnlib;\autremod`. Sans `\`, rien ne se charge, sans erreur. Dans `mod.info`, `require=\A,\B,`. | [C] Jefersonnnn, Danixu, pepenotti |
| F10 | Mods B42 : dossiers par version (`42/`, `42.13/`, `common/`), parfois `mod.info` seulement dans `common/`. | [C] ARCHA1E |
| F11 | Le serveur ne télécharge les mods Workshop **qu'au démarrage**. Si un auteur publie une MAJ, les clients (mis à jour par Steam) ne peuvent plus entrer → redémarrage nécessaire. Le téléchargeur intégré est lent (~100 Ko/s). | [C] lucbece, nikitapilgrim |
| F12 | `vmArgs` par défaut de `ProjectZomboid64.json` : `-Djava.awt.headless=true -Xmx8g -Dzomboid.steam=1 -Dzomboid.znetlog=1 -Djava.library.path=linux64/ -Djava.security.egd=file:/dev/urandom -XX:+UseZGC -XX:-OmitStackTraceInFastThrow`. Pas de `-Xms`. | [M] pepenotti |
| F13 | ZGC avec `-Xms = -Xmx` réserve tout le heap d'un coup (mémoire partagée). G1GC fait grandir le heap à la demande. | [C] Jefersonnnn, nikitapilgrim |
| F14 | `steamcmd app_update` validate **réécrit** `ProjectZomboid64.json` → les réglages JVM doivent être réappliqués à chaque démarrage. | [C] jsknnr, Jefersonnnn, nikitapilgrim |
| F15 | Première installation : `ERROR! Failed to install app '380870' (Missing configuration)` puis succès au 2ᵉ essai. Code retour SteamCMD non fiable → vérifier la présence des fichiers. Branche inexistante → aussi `Missing configuration`. | [M] pepenotti ; [C] Danixu, romainlts, Jefersonnnn |
| F16 | Pas de pinning de build exact en anonyme : `download_depot` échoue (« missing license for depot »). Seule solution reproductible : snapshot du volume d'installation. | [C] romainlts |
| F17 | Sans `-adminpassword`, un monde neuf **bloque sur stdin** (`Enter new administrator password`). Avec, le mot de passe est **réappliqué à chaque démarrage** et visible dans `ps`. | [M] pepenotti |
| F18 | Ligne « prêt » : `*** SERVER STARTED ***` (~76 s à froid), suivie de `RCON: listening on port 27015` si `RCONPassword` est non vide. Les marqueurs de log restent en anglais. | [M] pepenotti |
| F19 | `-Duser.language=en -Duser.country=US` met les commentaires `.ini`/sandbox en anglais. | [M] pepenotti |
| F20 | Ports : UDP 16261 (Steam) et UDP 16262 (RakNet/connexion directe). Publier le **même numéro dedans et dehors** (le serveur annonce son propre port). | [C] pepenotti, ARCHA1E, Jefersonnnn |
| F21 | `<name>_SandboxVars.lua` est lu puis réécrit à chaque démarrage ; une valeur modifiée à l'arrêt survit. | [M] pepenotti |
| F22 | `-modfolders` est rejeté par 42.20.4 (« unknown option ») : bruit dans le log. | [C] lucbece — [?] impact exact |
| F23 | Le lanceur `ProjectZomboid64` accepte des options JVM avant `--` et les options jeu après (`start-server.sh -Xmx4g -- -servername x`). | [C] meshi, zicstardust, tamara — [?] précédence face au JSON |
| F24 | `-Drconlo=true` lie RCON à 127.0.0.1. | [C] ARCHA1E — [?] |
| F25 | « PZ ne peut pas se lier à 0.0.0.0 » d'après Renegade/jsknnr/Jefersonnnn, mais f0rkz ne passe pas `-ip` et son test d'intégration passe. | [?] |
| F26 | `-beta public` : Danixu dit que ça ne fait rien, ARCHA1E dit qu'il faut le passer pour revenir de force à la branche publique. | [?] |

Avant d'ajouter un fait à ce tableau : le mesurer (log, test) et noter comment.

---

## 3. Défauts récurrents à NE PAS reproduire

1. **SIGTERM vers `start-server.sh`** (romainlts ; repli de Jefersonnnn/Renegade) → JVM orpheline, monde perdu.
2. **bash comme PID 1 sans `trap`** (meshi, zicstardust, tamara) → SIGTERM ignoré, puis SIGKILL.
3. **Ajout de clé `.ini` avec `>>`** sans gérer l'absence de saut de ligne final (Danixu, romainlts, jsknnr).
4. **`set -e` + `tar` qui renvoie 1** (« fichier modifié pendant la lecture ») → le service de sauvegarde meurt (romainlts, reproduit).
5. **Mise à jour du jeu à chaque démarrage** par défaut (f0rkz, romainlts, jsknnr avec `validate`).
6. **`chown -R` du jeu (~7 Go) à chaque démarrage** (Danixu, romainlts, zicstardust) ; `chmod -R 777` (meshi).
7. **Délai d'arrêt de 10 s** laissé par défaut (Podman/Docker) ; `TimeoutStopSec` systemd trop court.
8. **Healthcheck sans valeur** : `nc -z -u` sur UDP (Danixu).
9. **Mots de passe par défaut** (`admin`/`admin`, RCON publié sur l'hôte — meshi) ; mot de passe aléatoire jamais affiché (zicstardust).
10. **Boucle SteamCMD infinie** sur erreur (zicstardust).
11. **Clés B41 obsolètes** écrites dans l'`.ini` (jsknnr : `AntiCheatProtectionType21`).
12. **Regex `sed` basiques avec `+`** qui ne matchent jamais (tamara : `[0-9]+` sans `-E`).
13. **Mods sans `\`** en B42 (meshi, jsknnr ne normalisent pas).
14. **Binaires téléchargés sans somme de contrôle** (rcon-cli, steamcmd, Zulu JRE « dernière version »).
15. **Variables ignorées en silence** (zicstardust : `server.ini` en dur malgré `SERVER_NAME`).
16. **README périmés** sur la branche par défaut (f0rkz : « public = B41 »).

---

## 4. Architecture cible

```
pzp/
├── CLAUDE.md
├── README.md                 # utilisateur final (FR), démarrage rapide Quadlet
├── LICENSE                   # MIT (voir §8)
├── NOTICE                    # attributions : code adapté, binaires livrés
├── Containerfile
├── .containerignore          # liste blanche : seul container/ part au build
├── .hadolint.yaml            # règles hadolint ignorées (justifiées)
├── container/
│   ├── entrypoint.sh         # PID 1 : supervision, signaux, cycle de vie
│   ├── lib/                  # fonctions bash sourcées (log, steamcmd, mods…)
│   ├── pzp_config.py         # édition .ini / SandboxVars / ProjectZomboid64.json
│   ├── pzp-console           # envoie une commande sur la FIFO console
│   ├── pzp-backup            # sauvegarde à chaud (save → tar → rotation)
│   ├── pzp-restore
│   └── pzp-mods              # téléchargement/normalisation des mods
├── quadlet/
│   ├── pzp.container
│   ├── pzp-data.volume
│   ├── pzp-install.volume
│   ├── pzp-backup.container + pzp-backup.timer
│   └── pzp-modcheck.container + pzp-modcheck.timer   (phase 2)
├── compose.yaml              # alternative podman-compose / docker compose
├── tests/
│   ├── Containerfile.dev     # image d'outils : shellcheck, hadolint, ruff, mypy, bats, pytest
│   ├── lint.sh / run-tests.sh  # lancés par make lint / make test dans l'image d'outils
│   ├── unit/                 # bats (bash) + pytest (python)
│   ├── fake-pz/              # faux serveur qui simule logs, stdin, quit (idée pepenotti)
│   └── integration.sh        # vrai téléchargement Steam (idée f0rkz), manuel/CI nightly
├── docs/
│   ├── references/           # une fiche par dépôt étudié
│   ├── podman.md             # rootless, UID, SELinux, réseau pasta
│   └── operations.md         # MAJ, sauvegarde, restauration, mods
└── Makefile
```

### 4.1 Image

- Base : `debian:trixie-slim` **épinglée par digest**. Paquets : `ca-certificates lib32gcc-s1 lib32stdc++6 python3 tini locales procps tzdata`.
- SteamCMD : tarball Valve, amorcé au build (`steamcmd.sh +quit`), lien `~/.steam/sdk64/steamclient.so`.
- `rcon-cli` (gorcon) **avec vérification SHA256**.
- Utilisateur `pzp` **UID/GID 1000 fixe**, `USER 1000:1000` (forme numérique) dans l'image : le conteneur ne démarre **jamais en root**.
- Le jeu n'est **pas** dans l'image : il est installé dans un volume (`/opt/pz`). Image petite, MAJ du jeu indépendante de l'image.
- `STOPSIGNAL SIGTERM`, `ENTRYPOINT ["/usr/bin/tini", "--", "/opt/pzp/entrypoint.sh"]` — **sans `-g`** : la JVM est dans son propre groupe (donc `-g` ne l'atteint pas) et `-g` tuerait les auxiliaires de l'entrypoint (ex. le lecteur de log qui attend `World saved`). Transmission de SIGTERM par tini vérifiée (M0.3) ; scénario complet à tester en M1.

### 4.2 Volumes et chemins

| Chemin conteneur | Volume | Contenu | Sauvegarder ? |
|---|---|---|---|
| `/opt/pz` | `pzp-install` | jeu + `steamapps/workshop` | Non (reconstructible ; snapshot optionnel F16) |
| `/data` | `pzp-data` | `-cachedir` : `Server/`, `Saves/`, `db/`, `Logs/`, `backups/` | **Oui** |
| `/home/pzp/Steam` | dans `pzp-install` (lien) | état SteamCMD (manifests → MAJ en delta, idée ARCHA1E) | Non |
| `/backups` | bind optionnel | archives | — |

### 4.3 Cycle de vie (entrypoint)

1. **Validation** des variables (format, plages ; idée f0rkz) — échec = message clair + `sleep FATAL_DELAY` avant `exit 1` pour éviter la boucle de redémarrage (idée romainlts).
2. **Mots de passe** (décision mainteneur) : **PZP n'en stocke ni n'en affiche aucun** ; par défaut, un seul
   endroit par mot de passe. Fournis par **secret Podman** `type=env` (`Secret=pzp-admin,type=env,target=ADMIN_PASSWORD`,
   masqué dans `podman inspect`, mesuré Podman 6.2.0) ; pas de `*_FILE`. Le code ne lit que la variable (un `-e` en clair
   marche aussi, indiscernable : seul le secret est documenté).
   - `ADMIN_PASSWORD` : **obligatoire à la création du monde** (sinon `fatal`), passé en `-adminpassword` à ce
     seul lancement (`ps`, F17 ; idée ARCHA1E). Monde existant : variable ignorée avec un message ; changement en jeu.
     `env.sh` refuse les caractères de contrôle.
   - Mot de passe joueurs : **pas de variable dédiée**. Le `.ini` (`Password=`) fait foi, sauf si
     `PZ_INI_Password` est fourni (écrasement explicite à chaque démarrage, étape 5). `Password=` vide →
     avertissement à **chaque** démarrage (`server has no password: anyone can join`).
   - RCON : **pas de variable dédiée**. `PZ_INI_RCONPassword` fourni → écrasement explicite ; sinon `RCONPassword=`
     vide (défaut du jeu, F18) → généré et écrit dans le `.ini`, jamais affiché ; changement dans le `.ini` ;
     vidé → régénéré (RCON indispensable : santé, sauvegarde).
3. **Installation / MAJ** :
   - jeu absent → installer (retry ×3 avec backoff, succès = présence de `ProjectZomboid64` + manifest ; F15) ;
   - `UPDATE_ON_START=false` par défaut (idée Jefersonnnn) ; `validate` seulement si `STEAMCMD_VALIDATE=true` ;
   - journaliser le **buildid installé** (idée romainlts/Jefersonnnn).
4. **Premier lancement** (pas de `.ini` ni de SandboxVars) : lancer le serveur, attendre que les fichiers existent **et** `SERVER STARTED` (timeout `FIRST_RUN_TIMEOUT=900`), puis `quit` propre (idée Jefersonnnn ; pas de `sleep 60` fixe comme jsknnr).
5. **Configuration** (`pzp_config.py`) :
   - `.ini` : écriture atomique (tmp + rename), sans perte de saut de ligne, conserve CRLF/LF d'origine ;
   - n'applique **que les variables définies** (idée Jefersonnnn) ; refuse une clé absente du `.ini` sauf `PZP_INI_ALLOW_NEW=true` ;
   - forcés : `UPnP=false`, `RCONPort`, `DefaultPort`, `UDPPort` ; `RCONPassword` seulement s'il est vide (généré, étape 2) ;
   - **`PZ_INI_<Clé>` = le seul moyen d'imposer une valeur du `.ini`** (décision mainteneur) : le nom dit
     clairement que la clé est **écrasée à chaque démarrage** ; sans `PZ_INI_<Clé>`, le `.ini` fait foi.
     Clés réservées refusées avec un message qui donne la bonne variable (un seul nom par réglage) :
     `DefaultPort` (`GAME_PORT`), `UDPPort` (`UDP_PORT`), `RCONPort` (`RCON_PORT`), `UPnP` (forcé) ;
     valeur avec caractère de contrôle refusée ; valeur jamais journalisée pour une clé contenant `Password` ;
   - `SaveWorldEveryMinutes=60` si la valeur est `0` (défaut du jeu, F7 : aucune sauvegarde périodique) et que `PZ_INI_SaveWorldEveryMinutes` n'est pas défini : au pire, un crash perd la dernière heure (décision mainteneur) ;
   - `Mods=` : ajoute le `\` manquant (F9) et avertit ;
   - `WorkshopItems=` : valide les IDs numériques (idée f0rkz) ;
   - `ProjectZomboid64.json` : `-Xmx`, `-Xms` optionnel, GC (`G1GC` par défaut, `ZGC` au choix), `JVM_EXTRA_ARGS`, `-Duser.language=en` ; réappliqué à chaque démarrage (F14).
6. **Lancement** : `ProjectZomboid64` **directement** (pas `start-server.sh`, F2), avec l'environnement de `start-server.sh` (`LD_LIBRARY_PATH`, `LD_PRELOAD=jre64/lib/libjsig.so`), dans **son propre groupe de processus**, stdin relié à une **FIFO** gardée ouverte (`exec 3<>fifo`, idée Danixu/f0rkz) ; FIFO hors de `/tmp` (`fs.protected_fifos`, remarque Jefersonnnn).
7. **Arrêt** (SIGTERM/SIGINT) — idempotent, un 2ᵉ signal ne relance pas la séquence :
   1. `servermsg` d'avertissement si `SHUTDOWN_WARN_SECONDS>0` et joueurs connectés ;
   2. `save`, attendre `World saved` (timeout court) ;
   3. `quit`, attendre la sortie jusqu'à `SHUTDOWN_TIMEOUT` (défaut 120 s) ;
   4. sinon SIGTERM **au groupe** de la JVM, 15 s, puis SIGKILL au groupe ;
      jamais d'attente illimitée (même sans `World saved`) : sinon systemd tue tout à `TimeoutStopSec` sans rien journaliser — l'escalade reste la nôtre, journalisée (décision mainteneur) ;
   5. code de sortie = celui de la JVM ; une sortie non demandée = crash (F2 : ne pas se fier à `exit 0`).
8. **Santé** : `pzp-health` = processus vivant + `SERVER STARTED` vu + réponse RCON `players` (idée romainlts). `HealthStartPeriod` long (900 s).

### 4.4 Variables d'environnement (noms de référence)

`SERVER_NAME=servertest` (regex `^[A-Za-z0-9_-]+$`), `ADMIN_USERNAME=admin` (même regex),
`ADMIN_PASSWORD` (obligatoire à la création du monde, §4.3.2), `RCON_PORT=27015`, `GAME_PORT=16261`,
`UDP_PORT=16262`, `BIND_IP` (vide = pas de `-ip`, F25), `STEAM_BRANCH` (vide = public),
`STEAM_BRANCH_PASSWORD`, `UPDATE_ON_START=false`, `STEAMCMD_VALIDATE=false`,
`USE_STEAM=true`, `STEAM_VAC=true`, `MAX_MEMORY` (obligatoire, ex. `6g`), `MIN_MEMORY`,
`JVM_GC=G1GC`, `JVM_EXTRA_ARGS`, `WORKSHOP_ITEMS`, `MODS`, `MAPS`, `MODS_PREDOWNLOAD=true`,
`SHUTDOWN_TIMEOUT=120`, `SHUTDOWN_WARN_SECONDS=0`, `FIRST_RUN_TIMEOUT=900`, `FATAL_DELAY=60`, `TZ` (zone tzdata, vérifiée),
`LOG_LEVEL=info` (`debug`, `info`, `warn`, `error` ; logs `[pzp]` uniquement, pas ceux du jeu).
Surcharges `.ini` génériques : `PZ_INI_<Clé>=valeur` (ex. `PZ_INI_MaxPlayers=8`, `PZ_INI_Password` par secret
Podman), écrasement à chaque démarrage, règles en §4.3.5.

Défauts et règles de validation : `container/lib/env.sh` (source de vérité) ; une valeur vide = défaut ;
**toute variable lue par le code de `container/` doit avoir une ligne `_env_default` dans `env_defaults`**,
précédée d'au moins une ligne de commentaire qui la décrit (la valeur elle-même reste active, pas en commentaire) ;
`tests/unit/env.bats` vérifie la présence du défaut, pas celle de la description (relecture). La règle porte sur
le code, pas sur le `.env` de l'utilisateur : une variable inconnue dans son `.env` n'est pas signalée (choix assumé) ;
ports 1024–65535 (l'utilisateur `pzp` ne peut pas lier en dessous), `GAME_PORT` ≠ `UDP_PORT`, booléens `true`/`false` stricts.

Ne pas multiplier les alias (Danixu a `SERVERNAME`/`SERVER_NAME`…) : un seul nom par réglage.

### 4.5 Mods

- **Mode Steam** : pré-téléchargement optionnel des items via `steamcmd +workshop_download_item 108600 <id>` dans `/opt/pz/steamapps/workshop` (plus rapide que le téléchargeur du serveur, F11), reprise en cas de « No Connection » (idée ARCHA1E).
- **Mode sans Steam** : même téléchargement, puis copie des dossiers `mods/*` vers `/data/mods` (idée zicstardust, corrigée : pas de `rm -rf` total à chaque démarrage, pas de nom d'ini en dur).
- Résolution B42 : `42.x/` > `42/` > `common/` (F10).
- Phase 2 : expansion des collections (meshi), dépendances `require` (ARCHA1E), vérificateur de MAJ des mods via l'API Steam + redémarrage avec compte à rebours (lucbece, F11).

### 4.6 Podman

- Quadlet : `UserNS=keep-id:uid=1000,gid=1000` **uniquement** pour un bind mount ; avec des volumes nommés, inutile.
- `StopTimeout=` ≥ `SHUTDOWN_TIMEOUT + 30` ; `[Service] TimeoutStopSec=` ≥ `StopTimeout + 30`.
- `PublishPort=16261:16261/udp` et `16262:16262/udp` ; **RCON jamais publié**.
- SELinux : `:Z` sur les bind mounts (seul Pommaq le documentait).
- Réseau rootless : pasta (Podman 5 par défaut) — **[?]** vérifier que l'IP source des joueurs est préservée (bans IP).
- `loginctl enable-linger` documenté pour un service sans session.
- `podman auto-update` possible pour l'**image** (label `io.containers.autoupdate=registry`) — sans effet sur la version du jeu (volume).

---

## 5. Matrice « idée → source »

| Idée retenue | Repris de |
|---|---|
| Lancer `ProjectZomboid64` directement + FIFO `save`/`quit` | f0rkz, jsknnr, ARCHA1E (java direct), Danixu (FIFO) |
| Superviser le groupe de processus, faux serveur pour les tests | pepenotti |
| MAJ opt-in, application des variables seulement si définies, G1GC, `\` documenté, `pz-console` | Jefersonnnn |
| Validation stricte des entrées, test d'intégration arrêt/« World saved » | f0rkz |
| Healthcheck RCON, buildid au démarrage, snapshot du volume d'installation, `FATAL_DELAY` | romainlts |
| État SteamCMD persistant (delta), reprise des téléchargements Workshop, `-Drconlo`, `-adminpassword` seulement au 1er démarrage | ARCHA1E |
| Image versionnée par buildid Steam (CI toutes les 6 h) — à adapter pour l'image PZP | meshi, Danixu |
| Collections Workshop, liens Workshop | meshi |
| Mods pour serveur sans Steam | zicstardust |
| Vérificateur de MAJ des mods, arrêt avec avertissement, watchdog | lucbece |
| Corrections du config_editor (saut de ligne, clés B41, `-Xms` séparé, `JVM_EXTRA_ARGS`) | nikitapilgrim |
| Podman/buildah dans le Makefile, UID ≥ 10000 discuté | jsknnr |
| `:Z`, unité systemd, wrapper qui envoie `quit` | Pommaq |
| `UPnP=false` forcé | tamara, pepenotti |

---

## 6. Plan de travail (jalons) et état d'avancement

**Mettre à jour cette section à la fin de chaque étape** (statut + ligne « Prochaine étape ») :
c'est elle qui permet de reprendre dans une nouvelle session. Légende : ✅ fait, 🔄 en cours, ⏳ à faire.

**Prochaine étape : M1.5 — `lib/steamcmd.sh` (install ×3, succès = fichiers présents, buildid, MAJ opt-in).**

1. ✅ **M0 — Squelette** (pas de CI : dépôt local pour l'instant ; `make lint`/`make test` dans l'image d'outils).
   - ✅ M0.1 `.gitignore`, `NOTICE`
   - ✅ M0.2 `tests/Containerfile.dev`, `Makefile`, `tests/lint.sh`, `tests/run-tests.sh` (+ mypy, hadolint)
   - ✅ M0.3 `Containerfile` (SteamCMD amorcé, rcon-cli, tini sans `-g`, `USER 1000:1000`), `.containerignore`, `entrypoint.sh` provisoire
2. 🔄 **M1 — Cycle de vie**. Critère : tous les scénarios d'arrêt passent contre le faux serveur.
   - ✅ M1.1 `lib/log.sh` (préfixe `[pzp]`, niveau, horodatage ISO, sur stderr, filtre `LOG_LEVEL`) + `tests/unit/log.bats`
   - ✅ M1.2 `tests/fake-pz/ProjectZomboid64` (SERVER STARTED, `save`/`World saved`, `quit` ; `FAKE_PZ_CRASH_AFTER`, `FAKE_PZ_QUIT=hang`, `FAKE_PZ_SIGTERM=ignore`, invite mot de passe admin, fichiers 1er lancement) + `tests/unit/fake-pz.bats`
   - ✅ M1.3 `lib/env.sh` (défauts + validation, toutes les erreurs d'un coup), `fatal()` + `FATAL_DELAY` dans `log.sh`, entrypoint provisoire qui valide ; `tests/unit/env.bats` ; vérifié dans l'image (tzdata, SIGTERM pendant la pause)
   - ✅ M1.4 mots de passe : design §4.3.2 (un seul endroit, secrets Podman `type=env`, rien de stocké ni affiché par PZP) ; dans `env.sh` : `ADMIN_PASSWORD` déclaré, caractères de contrôle refusés sans afficher la valeur ; `tests/unit/env.bats`. Le reste est réparti en M1.8 et M2
   - ⏳ M1.5 `lib/steamcmd.sh` (install ×3, succès = fichiers présents, buildid, MAJ opt-in ; faux `steamcmd` en test)
   - ⏳ M1.6 lancement direct, groupe de processus, FIFO, `-nosteam` si `USE_STEAM=false`
   - ⏳ M1.7 arrêt propre `save` → `quit` → SIGTERM groupe → SIGKILL (idempotent) + tests bats par scénario
   - ⏳ M1.8 premier lancement (fichiers + `SERVER STARTED`, puis `quit`) ; détecter « monde existant » ; `ADMIN_PASSWORD` obligatoire si le monde n'existe pas, `-adminusername`/`-adminpassword` à ce seul lancement ; monde existant : `ADMIN_PASSWORD` ignoré avec un message (§4.3.2)
   - ⏳ M1.9 `pzp-console`
3. ⏳ **M1b — Essai réel anticipé** (on teste le plus tôt possible) : lancement manuel du vrai serveur pour trancher `tini`, F25 (bind sans `-ip`), F20 (port publié différent du port interne → échec de connexion ?), `-nosteam` vs `-Dzomboid.steam=0`, IP source avec pasta ; **récupérer les fixtures `.ini`/SandboxVars** (aucun fichier existant disponible).
4. ⏳ **M2 — Config** : `pzp_config.py` (ini/json/sandbox) avec tests sur les fixtures de M1b ; ajouter un `ruff.toml` (choix de règles explicite) avec le premier fichier Python ; `SaveWorldEveryMinutes=60` par défaut (§4.3.5) ; mots de passe (§4.3.2) : avertissement si `Password=` vide, `RCONPassword` généré s'il est vide (sans l'afficher) ; règles `PZ_INI_*` (§4.3.5 : clés réservées, contrôle, masquage `Password`) ; **discuter avec le mainteneur avant de coder** : les `PZ_INI_*` doivent-ils passer par `env.sh` (défaut, validation) ou rester hors de `env_defaults` (noms dynamiques) ?
5. ⏳ **M3 — Quadlet** : `.container`/`.volume`, doc rootless ; test réel : `systemctl --user stop pzp` → `World saved` dans le log ; connexion Steam **et** `-nosteam` ; `quadlet/pzp.env.example` (toutes les variables commentées, pour `EnvironmentFile=`/`env_file:`) + test : chaque variable de `env_defaults` y figure.
6. ⏳ **M4 — Sauvegarde/restauration** : `pzp-backup` (RCON `save`, attente, `tar` tolérant au code 1, `.part` puis rename, rotation), timer Quadlet, `pzp-restore`.
7. ⏳ **M5 — Mods** : pré-téléchargement, normalisation `\`, mode sans Steam (copie vers `/data/mods`, mods à installer à la main par les joueurs).
8. ⏳ **M6 — Vérification des faits [?]** restants du §2 et mise à jour du tableau.
9. ⏳ **Phase 2** : collections, MAJ des mods, watchdog, éventuellement panel ; **plusieurs mondes simultanés
   sur une seule installation** (à rediscuter avec le mainteneur, qui n'en voit pas encore l'enjeu) : course sur
   `ProjectZomboid64.json` (→ options JVM en ligne de commande, F23), MAJ du jeu pendant qu'un autre tourne
   (→ MAJ explicite, tous serveurs arrêtés), SteamCMD Workshop concurrent ; dès M1/M2, ne pas fermer cette porte
   (ne pas écrire dans `/opt/pz` au démarrage si possible).

### Notes de reprise (points ouverts à ne pas oublier)

- Faux serveur : `quit` n'affiche **pas** `World saved` (l'entrypoint doit se fier au code de sortie) ; il ne réécrit pas le `.ini` (F6) ; à compléter en M1.7 si besoin (ex. `save` sans réponse).
- M1.6 : un processus lancé avec `&` par un bash non interactif ignore SIGINT/SIGQUIT → en tenir compte pour le lancement de la JVM (groupe dédié via `setsid`).
- **Documentation utilisateur (README / `docs/operations.md`) — à rappeler au mainteneur dès la fin de M1** :
  expliquer clairement `ADMIN_PASSWORD` et `ps` (`-adminpassword` lisible dans `ps` → passé seulement
  à la création du monde ; conséquence : le changer ensuite dans la variable est sans effet) ; les trois
  mots de passe (§4.3.2) : où chacun vit, comment le changer, secret Podman ; serveur public = `Password=` vide ;
  `PZ_INI_<Clé>` = écrasement à chaque démarrage, sinon le `.ini` fait foi.
  Source du texte : commentaire d'`ADMIN_PASSWORD` dans `container/lib/env.sh`.
- M3 (exemples Quadlet/compose) : montrer **seulement** les secrets Podman (`Secret=pzp-admin,type=env,target=ADMIN_PASSWORD`) ;
  compose : pas de `*_FILE` → `environment:` en clair, le signaler dans la doc.
- **M4 — rappeler au mainteneur au début de M4** : `<name>.ini` (`Password=`, `RCONPassword=` en clair,
  dans `/data/Server/`) part dans les archives de sauvegarde. Rediscuter alors du stockage des
  mots de passe (exclusion de l'archive ?) ; à défaut, archives en mode 600 + doc.
- M1.6 : les mots de passe sont dans l'environnement → hérités par la JVM (`/proc/<pid>/environ`, lisible seulement par le même UID, contrairement à `ps`) ; les retirer de l'environnement de la JVM.
- M1b : vérifier qu'un monde existant démarre sans `-adminpassword` sans rien demander sur stdin, et la commande en jeu qui change le mot de passe admin.
- `rcon -p <mot de passe>` rend le secret visible dans `ps` : utiliser un fichier de config ou une variable d'environnement pour le healthcheck/backup (à vérifier dans `rcon --help`).
- La mise à jour automatique de SteamCMD (~42 Mo au build) ne peut pas être vérifiée par checksum : seul le tarball initial l'est.

---

## 7. Conventions

- **Langue** : échanges avec Claude Code en **français** ; **tout le code et tous les commentaires** en **anglais**, ainsi qu'identifiants, messages de log et commits.
- **Bash** : `#!/usr/bin/env bash`, `set -Eeuo pipefail`, tout passe `shellcheck` ; variables entre guillemets ; tableaux pour les arguments ; aucune commande dont le code retour est attendu ≠ 0 hors d'un `if`/`||` (cf. défaut 4).
- **Python** : stdlib uniquement (python3 de Debian), typé, testé avec pytest, `ruff`.
- **Écriture de fichiers** : toujours atomique (fichier temporaire dans le même dossier + `mv`).
- **Aucun `chown -R`/`chmod -R`** à l'exécution. Si un droit manque : message explicite avec la commande `podman unshare chown …` à lancer.
- **Logs** : préfixe `[pzp]`, niveau, horodatage ISO ; ne jamais afficher un mot de passe, même dans un message d'erreur.
- **Pas de téléchargement sans checksum** au build ; versions épinglées (`ARG`).
- Commits : Conventional Commits (`feat:`, `fix:`, `docs:`…), **une seule ligne de quelques mots**, sans corps.

## 8. Licences et réutilisation de code

- PZP est sous licence **MIT** (décision confirmée).
- Code copiable **avec attribution** (MIT) : f0rkz, jsknnr, meshi, pepenotti, ARCHA1E, romainlts, lucbece, nikitapilgrim, tamara.
- **GPL-3.0** (Danixu, Jefersonnnn, Renegade-Master) : **idées seulement**, réécrire — copier du code imposerait la GPL à PZP.
- **Sans licence** (zicstardust, Pommaq, EthanHand) : tous droits réservés → idées seulement.
- Toute reprise de code : commentaire `# Adapted from <repo>/<fichier> (MIT)` + mention dans `NOTICE`.

## 9. Comment travailler sur ce dépôt (consignes pour Claude Code)

- **Règle absolue : expliquer CHAQUE ligne de code écrite.** Le mainteneur veut comprendre tout le
  code du projet. Pour tout code créé ou modifié (bash, Python, Containerfile, Quadlet, Makefile,
  YAML, tests…), l'explication en français dans la réponse doit couvrir **chaque ligne** : ce
  qu'elle fait et pourquoi elle est là (fait §2 ou défaut §3 concerné le cas échéant). Les lignes
  triviales et répétitives peuvent être regroupées, mais aucune ne doit être passée sous silence.
  Avancer par petits morceaux pour que l'explication reste lisible ; ne pas livrer un gros fichier
  d'un coup sans explication.
- Avant de modifier l'entrypoint ou la config, relire §2 (faits) et §3 (défauts).
- Toute affirmation sur le comportement du jeu non marquée [M]/[R] doit être vérifiée ou marquée [?] dans le code (commentaire `# UNVERIFIED:`).
- Ajouter un test pour chaque défaut corrigé (un test qui aurait échoué sur le dépôt d'origine).
- Ne pas lancer de téléchargement Steam dans les tests unitaires ; utiliser `tests/fake-pz`.
- Commandes utiles : `make lint`, `make test`, `make image`, `make run` (Podman rootless), `make integration` (télécharge ~7 Go).
- Ne jamais commiter de secrets, de `__pycache__`, ni de données de monde.
