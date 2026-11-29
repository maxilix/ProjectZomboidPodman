# Dépôts de référence étudiés pour PZP

Analyse faite le 13–14/11/2026 sur les dépôts clonés (lecture complète du code conteneur ; pour
les panels web, lecture ciblée du superviseur, de SteamCMD et de l'arrêt). Les bugs marqués
« reproduit » ont été exécutés hors du jeu (fonctions extraites et testées sur des fichiers B42 types).

| # | Fiche | B42 | Podman doc. | Sans Steam | Arrêt propre | Licence | Statut |
|---|---|---|---|---|---|---|---|
| 01 | [f0rkz/docker-zomboid](01-f0rkz-docker-zomboid.md) | oui | non (compatible) | indirect | **oui, testé** | MIT | actif |
| 02 | [Jefersonnnn/zomboid-dedicated-server](02-jefersonnnn-zomboid-dedicated-server.md) | oui | non (compatible) | oui | oui (repli fragile) | GPL-3 | très récent |
| 03 | [jsknnr/project-zomboid-server](03-jsknnr-project-zomboid-server.md) | partiel | **oui** | non | oui | MIT | figé fév. 2026 |
| 04 | [Danixu/project-zomboid-server-docker](04-danixu-project-zomboid-server-docker.md) | oui | non | oui | oui | GPL-3 | mûr |
| 05 | [pepenotti/zomboid-server](05-pepenotti-zomboid-server.md) | oui (mesuré) | non | non | oui | MIT | jeune |
| 06 | [ARCHA1E/PZ-SM](06-archa1e-pz-sm.md) | oui | non | non | oui | MIT | actif |
| 07 | [romainlts/project-zomboid-b42-docker](07-romainlts-project-zomboid-b42-docker.md) | oui | non | non | **non** | MIT | actif |
| 08 | [meshi-team/project-zomboid-server](08-meshi-team-project-zomboid-server.md) | oui | non | oui | **non** | MIT | actif |
| 09 | [zicstardust/project-zomboid-dedicated-server](09-zicstardust-project-zomboid-dedicated-server.md) | oui | non | **oui (mods)** | **non** | aucune | actif |
| 10 | [lucbece/zomboid-server](10-lucbece-zomboid-server.md) | oui | non | non | oui (via RCON) | MIT | ops sur Danixu |
| 11 | [nikitapilgrim/pz](11-nikitapilgrim-pz.md) | oui | non | non | oui | MIT | pack de mods |
| 12 | [Renegade-Master/zomboid-dedicated-server](12-renegade-master-zomboid-dedicated-server.md) | non | non | oui | partiel | GPL-3 | obsolète |
| 13 | [Pommaq/project-zomboid-container](13-pommaq-project-zomboid-container.md) | non testé | oui (`:Z`) | via params | oui (B41) | aucune | obsolète |
| 14 | [tamara-schmitz/zomboid-container](14-tamara-schmitz-zomboid-container.md) | non | oui | non | **non** | MIT | obsolète |
| 15 | [EthanHand/project-zomboid-docker-arm64](15-ethanhand-project-zomboid-docker-arm64.md) | oui | pull seul | non | **non** (manuel) | aucune | niche ARM64 |

Gabarit de chaque fiche : identité → fichiers → fonctionnement (image, volumes, démarrage,
arrêt, config, mods) → compatibilité Podman → avantages → défauts (gravité) → à reprendre / à éviter.
