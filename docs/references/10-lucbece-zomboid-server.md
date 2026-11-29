# lucbece/zomboid-server

| | |
|---|---|
| URL | https://github.com/lucbece/zomboid-server |
| Licence | MIT |
| Activité | 125 commits, dernier le 2026-09-18 |
| Image | **Aucune propre** : utilise `danixu86/project-zomboid-dedicated-server@sha256:…` |
| B42 | Oui (buildid 24909836, 42.20.4) |
| Podman | Non (Docker CE, systemd, `docker compose`) |
| Sans Steam | Non |
| Langue | Espagnol (README EN/ES, CLI i18n) |
| Verdict | **Couche d'exploitation** (ops) très complète au-dessus de Danixu ; source d'idées pour la phase 2 |

## Fichiers (extrait)

`docker-compose.yml`, `Makefile` (~50 cibles), `scripts/` (`backup`, `restore`, `stop`, `restart`,
`update`, `watchdog`, `mod-updater`, `idle-shutdown`, `render-config`, `rcon`, `doctor`, `deploy`,
`autorepair`…), `infra/systemd/*.service|*.timer`, `infra/terraform/` (Oracle Cloud), `infra/cloud-init*.yaml`,
`config/*.tpl`, `docs/{architecture,runbook,mods,self-healing,on-demand,discord,panel,windows}.md`,
`CLAUDE.md`.

## Fonctionnement

### Conteneur
- Image Danixu **épinglée par digest** : seul `docker compose pull` change la version (reproductible).
- `SELF_MANAGED_MODS=1` : l'entrypoint de Danixu ne touche que `RCONPassword`/`UDPPort` ; tout le reste de l'ini est **rendu depuis des modèles versionnés** (`scripts/render-config.sh` : `config/*.tpl` + `.env` → `data/zomboid/Server/`).
- `FORCEUPDATE=false` (sinon le pinning est cassé), `MODFOLDERS` non défini (« 42.20.4 rejette `-modfolders` »), `SERVERPRESET` vide (sinon SandboxVars peut être écrasé).
- RCON publié **seulement sur 127.0.0.1**. `stop_grace_period: 120s`.

### Arrêt
- **Jamais `docker stop`** : `scripts/stop.sh` avertit les joueurs (compte à rebours), `save` puis `quit` par RCON, attend la sortie du conteneur.
- Unité systemd `zomboid.service` (`Type=oneshot`, `RemainAfterExit`) dont `ExecStop` appelle `stop.sh` ; `TimeoutStopSec=200` > avertissement + `SHUTDOWN_TIMEOUT`.

### Automatisation (timers systemd sur la VM)
- **watchdog** (2 min) : état unité/conteneur, boucle de crash (`RestartCount`), RCON, motifs fatals dans le log (avec liste de motifs à ignorer), disque/mémoire → playbook fixe (redémarrer, nettoyer) + notification Discord ; escalade optionnelle vers Claude Code headless (désactivée par défaut).
- **mod-updater** (5 min) : compare `time_updated` (API Steam publique) au `timeupdated` de `appworkshop_108600.acf` ; si un mod est en retard → avertit et redémarre (immédiat si personne, compte à rebours sinon). Raison : le serveur ne télécharge les mods qu'au démarrage, les clients mis à jour ne peuvent plus entrer.
- **backup** : `save` RCON, attente (sauvegarde asynchrone), `tar` de `Saves/Multiplayer/<name>`, `Server/`, `db/` ; envoi optionnel vers Object Storage (rclone).
- **idle-shutdown** : 0 joueur pendant N minutes → arrêt propre + backup + arrêt de la VM (économie cloud).
- Verrou partagé (`/var/tmp/zomboid-ops.lock`) entre watchdog et mod-updater.

### Cloud
- Terraform/OpenTofu Oracle Cloud (VCN, NSG UDP 16261-16262, IP réservée, bucket, budget), cloud-init, bot Discord sur instance gratuite pour démarrer/arrêter la VM.

## Compatibilité Podman

- Tout est écrit pour `docker` (CLI, `docker.service`, `RestartCount`). Portable vers Podman/Quadlet mais à réécrire (`podman inspect`, `systemctl --user`).

## Avantages

- Discipline d'exploitation : version figée, arrêt jamais brutal, config versionnée et rendue.
- Le **mod-updater** répond à un vrai problème B42 (clients bloqués après MAJ d'un mod).
- Watchdog déterministe avec motifs fatals/ignorés.
- Scripts testables (`DRY_RUN=1`, commandes trouvées par `PATH` pour pouvoir les remplacer par des stubs).
- Faits utiles : `-modfolders` rejeté en 42.20.4, sauvegarde RCON asynchrone.

## Défauts

| Gravité | Défaut |
|---|---|
| Moyenne | Hérite des défauts de l'image Danixu (root, image lourde, bug `IP` si utilisé). |
| Moyenne | Très lié à Oracle Cloud / Ubuntu / Docker CE. |
| Faible | Complexité élevée pour un usage domestique ; espagnol majoritaire. |
| Faible | Escalade automatique vers un agent IA (désactivée par défaut, mais surface de risque). |

## À reprendre dans PZP (phase 2)

- Script d'arrêt avec avertissement + `save` + `quit` ; ne jamais compter sur le simple SIGTERM pour un arrêt planifié.
- **Vérificateur de MAJ des mods** (API Steam vs `appworkshop_108600.acf`) en timer Quadlet.
- Watchdog à motifs (`patterns-fatal.txt` / `patterns-ignore.txt`).
- `DRY_RUN` et stubs par `PATH` pour tester les scripts.
- Rendu de config depuis des modèles versionnés (option « config as code »).
