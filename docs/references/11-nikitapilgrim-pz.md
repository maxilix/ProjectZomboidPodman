# nikitapilgrim/pz

| | |
|---|---|
| URL | https://github.com/nikitapilgrim/pz |
| Licence | MIT |
| Activité | 1 commit, 2026-11-05 |
| Image | `pz-viewpoint:local`, couche fine au-dessus de `sknnr/zomboid-dedicated-server:v1.1.1` (jsknnr) |
| B42 | Oui (vérifié sur VM Linux, B42.21.0) |
| Podman | Non documenté |
| Sans Steam | Non |
| Langue | Russe |
| Verdict | Pack de mods spécifique (Project Viewpoint) ; **utile pour ses correctifs de l'image jsknnr** |

## Fichiers

`Dockerfile`, `docker-compose.yml`, `server.env`, `mods.env`, `config/` (ini, SandboxVars, spawnregions,
kits), `scripts/{init,server,backup,restore,kit}.sh`, `scripts/config_editor.py` (remplace celui de jsknnr),
scripts Lua serveur (`pz_kits.lua`, `pz_map.lua`, `pz_heli.lua`), `kits.py`.

## Fonctionnement

### Compose (projet `pz`)
- Ancre `x-pz-common` (image, `platform: linux/amd64`, `env_file` multiples dont `.env` optionnel).
- **pz-init** (one-shot, `user: 0:0`) : droits des volumes, mots de passe générés et **persistés** (`/home/steam/zomboid_data/.pz-secrets.env`), configs, **pré-téléchargement des mods via SteamCMD** (le téléchargeur intégré du serveur est lent, ~100 Ko/s).
- **pz-server** : `depends_on: pz-init: service_completed_successfully` ; `stop_grace_period: 80s` (sous les 90 s par défaut de systemd) ; `mem_limit`, `memswap_limit`, `cpu_shares`, **`oom_score_adj: 500`** (le serveur de jeu est tué en premier en cas d'OOM, pas les autres services) ; `cap_drop: ALL`, `no-new-privileges` ; RCON non publié.
- **pz-backup / pz-restore / pz-kit** : profils `tools`, `docker compose run --rm …`.

### `scripts/server.sh`
- Charge les secrets persistés si absents de l'environnement.
- Bascule automatique d'un jeu de mods selon la version du mod Viewpoint détectée.
- `MODS_DISABLED` pour retirer temporairement des mods.
- Agent Java **ZombieBuddy** ajouté aux `vmArgs` (pas via `JAVA_TOOL_OPTIONS`, qui ferait planter la JVM auxiliaire du lanceur).
- Rappel périodique dans le chat via RCON (boucle en arrière-plan).
- `exec /home/steam/entrypoint.sh` (celui de jsknnr).

### Correctifs de `config_editor.py` (par rapport à jsknnr)
1. `-Xms` depuis `MIN_MEMORY` (au lieu de `-Xms=-Xmx` qui, avec ZGC, engage tout le heap en mémoire partagée).
2. `JVM_EXTRA_ARGS` (ex. `-XX:SoftMaxHeapSize=1600m`).
3. **Ajout d'une clé : ajoute un `\n` à la dernière ligne si elle n'en a pas** (B42 écrit l'ini sans saut de ligne final → corrige `ChatMessageSlowModeTime=3AntiCheatProtectionType21=false`).
4. `CONFIG_EDITOR_SKIP_KEYS` (défaut `AntiCheatProtectionType21`, absente de B42).
5. Lecture/écriture UTF-8 avec `surrogateescape`.

### Notes B42 du README (traduites)
- `_SandboxVars.lua` : sans modèle, l'image refait le « run de génération » ; `pz-init` dépose des modèles.
- Nouveaux volumes Docker appartenant à root alors que le serveur tourne en UID 10000 → `pz-init` corrige.

## Compatibilité Podman

- `service_completed_successfully`, `env_file` avec `required` : support variable selon podman-compose ; en Quadlet, `pz-init` devient une unité `Type=oneshot` avec `Requires=`/`After=`.
- `oom_score_adj` → `OomScoreAdj=` (Quadlet, selon version) ou `PodmanArgs=--oom-score-adj`.

## Avantages

- Correctifs précis et justifiés des bugs B42 de jsknnr.
- Secrets générés **et persistés**.
- Pré-téléchargement des mods, service d'init séparé.
- Bonnes limites ressources (`oom_score_adj`, `memswap_limit`).
- Outils en profils séparés (backup/restore/kit).

## Défauts

| Gravité | Défaut |
|---|---|
| Moyenne | Spécifique à un pack de mods ; un seul commit. |
| Moyenne | Hérite des autres défauts de jsknnr (MAJ + `validate` à chaque démarrage). |
| Faible | `user: 0:0` pour les services outils. Documentation en russe. |

## À reprendre dans PZP

- Les 5 correctifs de l'éditeur de config (intégrés au cahier des charges de `pzp_config.py`).
- Secrets persistés dans le volume de données.
- Étape d'init séparée (oneshot) + pré-téléchargement des mods.
- `oom_score_adj`, `memswap_limit`.
- Agents Java dans `vmArgs`, jamais dans `JAVA_TOOL_OPTIONS`.
