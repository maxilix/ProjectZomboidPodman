# Mods tiers étudiés

Règle (même que `../../CLAUDE.md` §8) : **sans licence libre connue → idées seulement**. Ne jamais copier
leur code ni leurs assets dans un de nos mods, ne jamais les commiter ni les redistribuer. Les copies
d'étude dans `mods/<dossier>/` sont exclues de git. Vérifier une licence :
[game-sources.md](game-sources.md#vérifier-la-licence-dun-mod-tiers).

## Project Zomboid

| Dossier | Auteur | Workshop | Licence (vérifiée le) | Ce qu'on y a appris |
|---|---|---|---|---|
| `damnlib`, `KI5trailers` | KI5 / bikinihorst | damnlib : 3171167894 | damnlib : **interdiction explicite**, commentaire en tête de 27 des 33 fichiers de `42.20/media/lua/` (exemple : `client/Hooks/DAMN_VehicleMenu.lua`) (« No permission is given for redistribution, repacking or modifying… », « On Lockdown ») ; KI5trailers : aucune connue (2026-12-15) | dossiers de version multiples, `poster=preview.png` 512×512, `icon=icon.png` 32×32, tags `registries.lua` ; étude de damnlib et damnlibGlass : [damnlib.md](damnlib.md) |
| `KI5/<id>/` (119 mods, dont `damnlib` et `KI5trailers` à jour) | KI5 / bikinihorst | collection 2490220997 (92 items, tous « Build 42 », téléchargés le 2026-12-13 par SteamCMD anonyme) | aucune connue : ni fichier de licence, ni en-tête dans les 2 475 fichiers Lua hors damnlib (2026-12-15) | — (pas encore étudiés) |
| `W900/rSemiTruck`, `W900/rSemiTruck+Oshkosh` (`id=rSemiTruck`, `rSemiTruckhM911`) | Lexx, Wipe, Beathoven (portage B42) | 3409472393 (version du 2026-10-02, copiée le 2026-12-13 depuis l'abonnement Steam) | aucune : pas de fichier de licence (2026-12-13) | — (pas encore étudié) ; dépend de `\tsarslib` (copié dans `tsarslib/`, ligne suivante) ; dossiers de version 42.15 → 42.20 ; le patch Oshkosh écrit `require=82oshkoshM911,rSemiTruck` **sans** antislash (F9) |
| `tsarslib` (Tsar's Common Library, `id=tsarslib`) | iBrRus à l'origine ; ré-upload B42 anonyme (pas d'`author=` dans `mod.info`) | 3402491515 (version du 2026-12-02 ; `changelog.txt` : 3.34 du 2026-12-03 ; copiée le 2026-12-13 depuis l'abonnement Steam) | aucune : ni fichier de licence, ni en-tête dans le code (2026-12-15) | étude : [tsarslib.md](tsarslib.md) ; `mod.info` seulement dans `common/` (F10) ; dossiers 42, 42.13, 42.17, 42.23 |
| `PZ_Pulse` (`id=PZ_Pulse`) | qwerto | 3753700423 (1.3.2, copiée le 2026-12-15 depuis l'abonnement Steam) | aucune : ni fichier, ni mention dans le code (2026-12-15) | étude : [PZ_Pulse.md](PZ_Pulse.md) ; exporter l'état du jeu vers un programme externe par `getModStorage()` (42.23) et des `.txt` relus en boucle ; API d'extension ; traduction STREW |
| `DrivingSkill/DrivingSkill [B42]` (`id=DrivingSkill`), `DrivingSkill/B42 Driving Skill` (`id=B4213DrivingSkill`) | Afterworlds ; portage 42.13 par MV75 | 3407791878 (2025-01-17), 3645465273 (2026-08-06) ; téléchargés le 2026-12-17 par SteamCMD anonyme | aucune : ni fichier, ni en-tête ; le portage crédite Afterworlds, autorisation inconnue (2026-12-17) | étude conjointe : [DrivingSkill.md](DrivingSkill.md) ; perk de mod (`perks.txt` + `MultiplierConfig.<perk>` obligatoire) ; en 42.23 seul le portage fonctionne ; réécrit le moteur des véhicules de façon permanente |
| `No more wiggly Vehicle` (`id=drivestraight`) | STHuman (Steam : 이상한잉간) | 3523472206 | aucune : ni fichier, ni mention sur la page, ni dépôt (2026-12-12) | poussée d'alignement par `addImpulse` (idée reprise par Vehicle Snap, code réécrit) ; fonctionne en multi ; `Mod.json` ; poster seulement dans `common/` |

### No more wiggly Vehicle : fonctionnement

Fichier `42.0/media/lua/client/direction.lua`, sur `OnPlayerUpdate` (joueur local conducteur, moteur
allumé, vitesse ≥ seuil, touche avancer ou régulateur, volant au neutre) :
1. cap = `atan2(x, -z)` du vecteur avant, en degrés de 0 à 360 ;
2. cible = multiple de 45° le plus proche ; écart signé par `(cible - cap + 180) % 360 - 180` ;
3. si |écart| < 5° : impulsion `force × masse × écart × multiplicateur` sur l'axe z, appliquée à 2 m sur
   le côté → rotation du véhicule.

Correcteur purement proportionnel, **sans amortissement** ni délai après un coup de volant : seuls les
pneus freinent la rotation, une grande force fait osciller.

## Autres jeux

| Mod | Auteur | Source lue | Licence | Ce qu'on y a appris |
|---|---|---|---|---|
| VehicleSnap (Factorio) | Zaflis | dépôt public [metalbass/VehicleSnap](https://github.com/metalbass/VehicleSnap), version 1.18.2 (2020) ; la 2.0.4 exige un compte sur le portail | MIT (portail Factorio) | réécrit directement l'orientation (80 % actuelle + 20 % cible tous les 2 ticks) → approche sans dépassement ni oscillation ; virage détecté par changement d'orientation, délai d'environ 0,1 s ; vitesse minimale, marche arrière comprise |

Piste non vérifiée pour Project Zomboid : `BaseVehicle:setAngles` existe ([java-api.md](java-api.md)), mais
la vitesse du moteur physique ne tournerait pas avec la carrosserie, et l'effet en multi est inconnu.

À éviter : le dépôt `StationTriumph/factorio-vehicle-snap` (boutons « Download for Windows / macOS » pour un
mod Lua : profil de faux dépôt diffusant un malware).
