# tamara-schmitz/zomboid-container

| | |
|---|---|
| URL | https://github.com/tamara-schmitz/zomboid-container |
| Licence | MIT (texte sans en-tête, « Copyright 2022 Tamara Schmitz ») |
| Activité | 22 commits, dernier le 2022-11-02 (inactif) |
| Image | `ghcr.io/tamara-schmitz/zomboid-container` |
| B42 | **Non** |
| Podman | **Oui**, commande `podman run` documentée |
| Sans Steam | Non |
| Verdict | **Obsolète**, minimaliste, plusieurs bugs ; seule idée retenue : `UPnP=false` |

## Fichiers

`Dockerfile`, `entrypoint.sh`, README, workflow de publication.

## Fonctionnement

- `FROM registry.opensuse.org/opensuse/tumbleweed` (distribution *rolling* : image non reproductible), `steamcmd` installé par zypper.
- Volumes `/game` et `/save`. Ports 16261/16262 (+ 8766 dans le README, port B41).
- `entrypoint.sh` (`set -xeuo` → **trace toutes les commandes, mot de passe compris**) :
  1. `nice -n19 steamcmd … app_update 380870 validate` à chaque démarrage.
  2. Si l'ini existe : `UPnP=true → false`, puis `sed` de `DefaultPort`, `UDPPort`, `SteamVAC`, `Password`.
  3. `./start-server.sh -Xms… -Xmx… -Duser.home=/save $JAVA_EXTRA_ARGS -- -servername … -adminpassword … -port … $@` **sans `exec`**.
- Tout en root.

## Bugs

1. **Regex mortes** : `sed "s/DefaultPort=[0-9]+/…/"` et `s/SteamVAC=.+/…/` sans `-E` : en regex basique `+` est littéral → **aucune substitution** (ports, VAC, mot de passe jamais appliqués). Seul `UPnP` fonctionne.
2. **Pas d'arrêt propre** : `entrypoint.sh` en PID 1, pas de trap, `start-server.sh` en avant-plan → SIGTERM ignoré puis SIGKILL.
3. `set -x` expose `ADMIN_PASSWORD` dans les logs.
4. Réglages appliqués seulement au 2ᵉ démarrage (l'ini n'existe pas au 1er) — documenté.
5. `-Duser.home` au lieu de `-cachedir` (méthode B41).

## Avantages

- Simplicité ; Podman cité explicitement.
- Force `UPnP=false` (le seul avec pepenotti).

## À reprendre dans PZP

- `UPnP=false` forcé.

## À éviter

- `sed` basique avec `+` ; `set -x` avec des secrets ; base *rolling*.
