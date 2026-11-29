# EthanHand/project-zomboid-docker-arm64 (branche `build42`)

| | |
|---|---|
| URL | https://github.com/EthanHand/project-zomboid-docker-arm64/tree/build42 |
| Licence | **Aucune** → idées seulement |
| Activité | 140 commits, dernier le 2026-07-29 (« Updating to Build 42.20.0 stable ») |
| Image | `docker.io/etheth888/project-zomboid-arm64` |
| B42 | Oui (branche `build42`) |
| Podman | `podman pull` documenté |
| Sans Steam | Non |
| Verdict | **Niche ARM64** par émulation x86 (FEX) ; pas un serveur clé en main |

## Fichiers

`Dockerfile` (2 étapes), `README.md`, `.gitignore`.

## Fonctionnement

- Étape builder `arm64v8/ubuntu:25.04` : compile **FEX-Emu** (émulateur x86-64 → ARM64) avec clang/LTO.
- Étape runtime `arm64v8/ubuntu:25.04` : binaires FEX, `libsdl3`, `squashfuse`, `tmux`, `vim`, `nano`, `sudo`…
- Utilisateur `steam` avec **`sudo` sans mot de passe** (`NOPASSWD: ALL`).
- `FEXRootFSFetcher` télécharge un rootfs Ubuntu x86 ; SteamCMD et le jeu installés **au build** via `FEX steamcmd.sh … +@sSteamCmdForcePlatformType linux … app_update 380870 validate`.
- `EXPOSE 16261/udp 16262/udp 27015/tcp`, `ENTRYPOINT ["/bin/bash"]` : l'utilisateur lance le serveur **à la main** (`docker run -it`).

## Défauts

| Gravité | Défaut |
|---|---|
| Haute | Aucun démarrage automatique, aucun arrêt propre, aucune config. |
| Haute | `sudo` sans mot de passe dans l'image. |
| Moyenne | Émulation : coût CPU important, Ubuntu 25.04 (non LTS). |
| Moyenne | Jeu dans l'image ; pas de licence. |

## Avantages

- Seule option ARM64 (Raspberry Pi 5, Ampere/Oracle ARM).

## À reprendre dans PZP

- Rien pour le MVP. Si l'ARM64 devient un objectif : variante d'image FEX documentée comme expérimentale (sans `sudo`).
