# tsarslib (Tsar's Common Library) — étude

Bibliothèque tierce dont dépend W900 ([rSemiTruckMaxePatch.md](rSemiTruckMaxePatch.md)). Copie d'étude dans
`mods/tsarslib/`, hors git. **Aucune licence** : idées seulement, ne rien copier
([third-party-mods.md](third-party-mods.md)). Étude du 2026-12-15, jeu **42.23.0**, tsarslib **3.34**.

Méthode : scripts Python jetables (empreintes des fichiers par dossier de version, nombre de lignes,
événements, fonctions vanilla redéfinies par comparaison avec `<jeu>/media/lua/`), `command grep`, lecture
des fichiers cités. Rien n'a été testé en jeu : les points marqués [O] viennent de la lecture du code.

## Identité

| Point | Valeur |
|---|---|
| `id=` | `tsarslib`, `mod.info` **seulement dans `common/`** (repli, [mod-structure.md](mod-structure.md#repli-vers-common)) |
| Version | `modversion=3.34`, 2026-12-03 (`changelog.txt`) ; Workshop 3402491515 |
| Auteur | d'origine **iBrRus** (véhicules « Tsar », système de tuning **ATA**) ; celui-ci est un **ré-upload pour B42** par une personne anonyme : « ReUpload for B42. Will be removed once iBrRus takes it back » (`mod.info`, pas d'`author=`) [O]. Cas prévu par le §8 de la Modding Policy (mod abandonné repris : modération prévenue, auteur cherché, crédit complet, [game-sources.md](game-sources.md#règles-de-tis-et-niveaux-de-permission)) ; [?] accord de la modération et de l'auteur inconnus |
| Historique | 1.x (2021–2022) et 2.x (2023) : iBrRus, changelog en russe et en anglais ; 3.00 (2025-01-07) « Adaptation attempt to B42 » ; **rien de 3.01 à 3.25** ; 3.26 → 3.34 (juillet → décembre 2026) : ré-uploadeur, très actif (3.27 → 3.30 publiées le même jour : « VirtualVehicle compatibility in MP x2, x3, x4 ») |
| Licence | aucune (ni fichier, ni en-tête dans le code) |

## Ce que le jeu charge

Le jeu lit **un** dossier de version (le plus haut ≤ version du jeu) **plus `common/`**
([mod-structure.md](mod-structure.md#dossier-de-version-et-common)). En 42.23 : `42.23/` + `common/`.

| Dossier | Lua (lignes) | Rôle | Lu en 42.23 ? |
|---|---|---|---|
| `common/` | 47 fichiers (11 442) | tout le code et les assets d'origine (≈ 11 Mo) | oui, sauf les fichiers que `42.23/` remplace |
| `42/` | 11 (804) | actions de `client/TimedActions/` pour 42.0–42.12 | non |
| `42.13/`, `42.17/` | 25 (5 308), 28 (5 580) | copies complètes des fichiers modifiés pour ces versions | non |
| `42.23/` | 37 (8 621) | copies modifiées + 28 fichiers nouveaux (règles, correctifs, option sandbox) | oui |
| `media/` (racine) | — | 21 fichiers `AnimSets`, **identiques** à `common/media/AnimSets` (disposition B41) | non [?] |

- Chargé en 42.23 : **459 fichiers, 70 fichiers Lua, ≈ 14 400 lignes**.
- **≈ 17 400 lignes de Lua livrées ne sont jamais lues en 42.23** : ≈ 11 700 dans `42/`, `42.13/`, `42.17/`
  et 5 675 dans les fichiers de `common/` remplacés par `42.23/` (48 des 49 fichiers présents aux deux endroits
  diffèrent).
- Le journal confirme les remplacements internes : `mod "tsarslib" overrides …/iscommonmenu.lua` [J : `console.txt`].
- `42.23/media/lua/client/Tuning2/TimedActions/*.lua` sont des fichiers bouche-trous (`--those are now in
  shared`) qui ne masquent aucun fichier de `common/` : inutiles.

## À quoi elle sert

Lignes comptées par fichier, classés d'après leur nom et leur dossier (classement approximatif).

| Bloc | Lua (≈ lignes) | Rôle |
|---|---|---|
| Tuning ATA (v1) et **Tuning 2** | 7 000 | pièces installables sur un véhicule : pare-buffles, pare-chocs, protections (une protection absorbe les dégâts de la pièce qu'elle couvre), galerie, sacoches, tente de toit, éclairages ; fenêtre de tuning, table de configuration `ATA2TuningTable`, apparitions avec tuning aléatoire |
| CommonTemplates | 4 000 | équipement d'habitacle : frigo, congélateur, four, micro-ondes, lit, rangements ; citerne (`TruckTank`, menus de carburant) ; électroménager transportable ; menu radial ; **attelage `trailerTruck`** (camion + semi-remorque) |
| Porte-voitures | 1 100 | `ATAISLoadVehicle`, `ATAISLaunchVehicle` : charger un véhicule sur une remorque (pièce `ATAVehicleWrecker`) |
| Zones et apparitions | 1 700 | places de parking pour remorques (`bigtrailerparkinglot`, 178 places), `TsarSpawnList`, butin des coffres |
| Divers | 500 | animations de sièges (`AnimSets`), frein à air (`KI5_airbrake.lua`, en-tête « KI5 »), écran mécanique, outils de debug |

Assets chargés : 45 textures (3,8 Mo), 15 sons (3,1 Mo), 18 modèles (0,9 Mo), 134 images d'interface.

**Qui s'en sert ici** : seul W900 (`require=\tsarslib`) ; aucun des mods KI5 (ils ont damnlib,
[damnlib.md](damnlib.md)). W900 utilise l'attelage `trailerTruck`, les pièces ATA, le frigo, les zones ; il
**contourne** la citerne et **remplace** deux fichiers de tsarslib (voir plus bas).

## Qualité

Deux strates très différentes.

**Code d'origine (iBrRus, 2021–2023, l'essentiel du code chargé) : médiocre mais fonctionnel** [O].
- Copier-coller : `TowMenu.attachVehicleToOther` (`client/CommonTemplates/ISUI/ISCommonMenu.lua`) refait
  4 fois la même recherche avec les mêmes arguments, puis un `if/elseif/else` aux 3 branches identiques.
- Bruit : ≈ 1 450 lignes commentées, 154 `print` commentés, 58 `print` actifs, ≈ 170 lignes de commentaires
  en russe.
- Globales qui fuient : `unsupported_mods_off`, `unsupported_mods_sleep`, `arr`, `pathToSave`
  (`client/TsarUtils.lua`).
- `client/TsarUtils.lua` savait **désactiver d'autres mods** (`vehicle_additions`, `some_trucks_have_gun_racks`,
  `Siphoning Needs Hoses`) **et réécrire la sauvegarde** pour les retirer : fonctions toujours présentes, mais
  leurs `Events.*.Add` sont commentés → inertes.
- Interrogation du serveur par chaque client toutes les 100 frames (`ModData.request("tsaranimations")`,
  `client/tsarlibModDataRequest.lua`).
- 28 fonctions vanilla redéfinies : la plupart **emballées proprement** (original gardé dans une variable puis
  appelé) ; remplacées sans appeler l'original : `ISVehicleMechanics:update`
  (`client/VanillaFix/…`, aujourd'hui presque identique au vanilla : `DistToProper` au lieu de `DistTo`
  [J : `client/Vehicles/ISUI/ISVehicleMechanics.lua` l. 20]), `ISVehicleMenu.showRadialMenuOutside` (puis
  ré-emballée par `ISTuningMenu.lua`).

**Versions 3.33–3.34 (ré-uploadeur, fichiers propres à `42.23/`) : nettement meilleures** [O].
- Commentaires anglais qui expliquent le *pourquoi* et la version (`-- 42.23: …`).
- Règles centralisées et partagées client/serveur : `shared/Tuning2/ATA2TuningRules.lua`,
  `shared/CommonTemplates/TsarActionRules.lua`.
- **Sécurité multijoueur** : avant 3.34, un client modifié pouvait installer n'importe quelle pièce gratuitement
  ou charger n'importe quel véhicule (commandes `commonlib.loadVehicle`, `launchVehicle`, `installTuning`,
  `uninstallTuning` exécutées sans contrôle) ; ces 4 commandes sont maintenant refusées aux clients
  (`CLIENT_BLOCKED`, `server/CommonTemplates/CommonCommands.lua`) et les actions font le travail côté serveur.
  [?] les autres commandes `commonlib` (frigo, électroménager…) n'ont pas été vérifiées.
- Vrais bugs corrigés : +1 % sur toutes les chances de tuning, protections qui réparaient gratuitement.
- Migration 42.23 propre : `reloadLuaFile` est refusé aux mods → zones lues depuis un module Lua, avec un
  message clair pour les mods qui passent encore un chemin de fichier (`server/metazones/TSARZones.lua`).
- Mais les correctifs **redéfinissent les fonctions par-dessus** l'ancien code au lieu de le remplacer
  (`server/Tuning2/ATATuning2Fixes.lua` patche `common/…/ATATuning2.lua`) : des couches de patchs à
  l'intérieur de la bibliothèque. Le fichier le dit lui-même : Standardized Vehicle Upgrades 3 redéfinit les
  mêmes fonctions et annule ces correctifs.

## API utile (pour un mod qui en dépend)

| API | Fichier | Usage |
|---|---|---|
| `ATA2Tuning.register(vehicule, { extends, defaults, parts, patch, remove })`, préréglage `ATA2Tuning.welded{…}` | `shared/Tuning2/ATA2TuningRegister.lua` (3.34) | déclarer la table de tuning d'un véhicule, avec héritage, quel que soit l'ordre de chargement ; `ATA2Tuning_AddNewCars` reste accepté |
| `registerTsarZones(liste)` ; `loadTsarZone(module, table)` + `TsarZoneDefs[table]` | `server/metazones/TSARZones.lua` | enregistrer des zones d'apparition ; en 42.23, `module` = nom `require` d'un module sous `media/lua` |
| `TsarActionRules.canLoadVehicle`, `canLaunchVehicle`, `canConvertAppliance` | `shared/CommonTemplates/TsarActionRules.lua` | règles des porte-voitures et de l'électroménager |
| `ATA2TuningRules.check(perso, vehicule, piece, modele, action)` | `shared/Tuning2/ATA2TuningRules.lua` | règles d'installation du tuning |
| Option sandbox `tsarslib.ProtectionWearScale` | `42.23/media/sandbox-options.txt` | usure des protections (défaut 1) |

## Pièges pour un mod qui en dépend

- **Ne jamais livrer un fichier au même chemin** qu'un fichier de tsarslib : il le remplace pour tous les mods
  ([mod-structure.md](mod-structure.md#dossier-de-version-et-common)). W900 le fait deux fois
  (`lua/shared/TsarSpawnList.lua`, `mapszones/Muldraugh, KY/tsarzones.lua`) : conséquences dans
  [rSemiTruckMaxePatch.md](rSemiTruckMaxePatch.md#fichiers-qui-remplacent-ceux-de-tsarslib-).
- **Zones** : utiliser un nom de table à soi (`TsarZoneDefs["monmod"]`), jamais `bigtrailer`, qui appartient à
  tsarslib.
- Ne pas recopier `ATATuning2.InstallComplete.Tuning` / `UninstallComplete.Tuning` : la copie perd les
  correctifs de 3.34 (changelog).

## Pertinence pour nous

- **Utile** : attelage, tuning ATA et équipement d'habitacle sont une vraie infrastructure ; le mainteneur actuel
  est actif, compétent, et corrige la sécurité multijoueur.
- **Risques** : ré-upload temporaire par une personne anonyme (peut disparaître ou changer de mains) ; pas de
  licence ; API instable (chemins de zones cassés en 42.23) ; dossiers de version qui gonflent à chaque version
  du jeu ; d'autres mods (W900, SVU3) qui écrasent ses fichiers ou ses fonctions.
- Pour une réécriture du W900 : garder tsarslib **par son API** (`ATA2Tuning.register`, `registerTsarZones`
  avec une table à nous), sans écraser aucun de ses fichiers ; ou s'en passer, au prix de l'attelage, du tuning
  et du frigo à réécrire.
