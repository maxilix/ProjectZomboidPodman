# W900 Semi-Truck MaxePatch (`rSemiTruckMaxePatch`)

Variante **personnelle** de W900 Semi-Truck (Lexx, Wipe, Beathoven ; Workshop 3409472393, version 1.74
du 2026-10-02). Le mod d'origine n'a pas de licence : copie autorisée pour un usage personnel uniquement,
**jamais commitée ni publiée** (exception notée dans [../CLAUDE.md](../CLAUDE.md)). Le dossier
`mods/rSemiTruckMaxePatch/` reste hors git ; cette page ne contient aucun code du mod.

## Différences avec l'original (2026-12-14)

| Point | Original (`rSemiTruck`) | MaxePatch |
|---|---|---|
| `id=` | `rSemiTruck` | `rSemiTruckMaxePatch` (aucun code de W900, tsarslib ou KI5 ne teste l'id `rSemiTruck` : vérifié par `grep`) |
| Dossiers de version | `42.15`…`42.17` vides, `42.18`…`42.20` avec un `mod.info` seul | un seul : `42.22/mod.info`, `versionMin=42.22` |
| Contenu | `common/` | `common/` copié tel quel, sauf deux fichiers inutilisés (non référencés, vérifié par `grep`) : `MSW_Common_Commands.lua.bkp`, `truckrpm - Kopie.wav` |
| Oshkosh | patch séparé `rSemiTruckhM911` ; `IsSemiTruckAny` (`client/rSemiTruck.lua`) liste aussi `Base.82oshkoshM911` et `Base.82oshkoshM911B` | pas de patch ; ces deux noms sont retirés de `IsSemiTruckAny` |
| `mod.info` | `url=`, `workshop=3409472393` | retirés (ils renvoient à l'objet Workshop d'origine) ; `author=` complété par `Maxe` |
| Dépendance | `require=\tsarslib` | inchangée (tsarslib du Workshop) |

## Carte du mod (2026-12-15)

Vue d'ensemble de `common/media/` (copie MaxePatch, jeu 42.23.0). Méthode : scripts Python jetables (taille,
événements `Events.*`, `require`, noms globaux et qui les utilise dans le mod, ses scripts et tsarslib) et
`command grep` ; lecture des en-têtes et des noms de fonctions. Un fichier Lua de `client/`, `server/` ou
`shared/` est **toujours chargé** par le jeu : « mort » veut dire qu'il ne fait rien ou que ce qu'il définit
n'est appelé par personne. Légende : ✅ utilisé, 💤 mort ou inutilisé, ⚠ à vérifier.

### Vue par systèmes

| Système | Lua (lignes) | Rôle | Dépend de tsarslib ? |
|---|---|---|---|
| A. Véhicules (scripts `.txt`) | — | 13 véhicules, leurs modèles, pièces, sons, objets, recettes | oui (modèles de pièces ATA, `trailerTruck`) |
| B. Cœur `rSemiTruck` | ≈ 2 000 | protections (pare-buffle, blindage), phares, attelage, batterie et physique des remorques, gyrophare, frein à air, coffres | en partie |
| C. Pièces ajoutées (« tuning ») | ≈ 600 | essieu à 4 roues, chaînes, protections par roue, via le système ATA de tsarslib | **oui** |
| D. rLib (« RotatorsLib ») | ≈ 2 400 | bibliothèque des auteurs : événements, commandes client/serveur, menus, blindage, éditeur d'écran mécanique (debug) | non |
| E. Porte-voitures (« MSW », MultiSlot Wrecker) | ≈ 3 200 | charger/décharger plusieurs véhicules (et le conteneur) sur une remorque | oui (pièce `ATAMultiSlotWrecker`) |
| F. Conteneur | ≈ 230 | actions charger/décharger, affichage du conteneur sur la remorque | via E |
| G. Poids de la charge (« payload damping ») | ≈ 900 | la masse du camion suit le contenu de ses coffres | non |
| H. Citerne | ≈ 2 800 | carburant/eau : pompe, borne à incendie, contenants, ravitailler un véhicule ; **désactive** la gestion de tsarslib | contourne tsarslib |
| I. Frigo / congélateur | ≈ 860 | remorque frigorifique, batterie, correctif multijoueur du frigo de tsarslib | **oui** (et le corrige) |
| J. Écran mécanique | ≈ 650 | images de l'écran mécanique par véhicule, ordre des pièces | non |
| K. Apparition et butin | ≈ 1 400 | où apparaissent camions et remorques, contenu des coffres, apparitions militaires garanties | **oui** (zones tsarslib) |
| Total | ≈ 15 000 | | |

### Lua, fichier par fichier

**B. Cœur `rSemiTruck`**

| Fichier | État | Rôle |
|---|---|---|
| `client/rSemiTruck.lua` (517) | ✅ | protections pare-buffle/blindage (réparation auto), phares, attelage/dételage, batterie des remorques, physique de remorque désactivable, menu de remorquage ; éditeur debug branché en mode debug ; `EnterVehicle` (fenêtres « Your rLib… ») 💤 jamais inscrit |
| `client/rSemiTruck.Lightbar.lua` (133) | ✅ | gyrophare du camion militaire (menu radial) |
| `client/rSemiTruck.airbrake.lua` (61) | ✅ | son de frein à air (« Written by Beathoven ») |
| `client/rSemiTruck.ClothingFix.lua` (20) | ✅ | menu endroit/envers de la casquette |
| `client/VehicleEnterFix.lua` (124) | 💤 | entièrement commenté (menu « Move Up » pour débloquer un véhicule) |
| `server/rSemiTruck.Vehicle.lua` (95) | ✅ | fonctions appelées par les scripts : accès aux coffres, installation bloquée, moteur, pare-buffle, verrou du coffre |
| `server/W900Commands.lua` (240) | ✅ | commandes serveur : frigo, physique de remorque, réparation de blindage |
| `server/W900_TrailerJackknifeGuard.lua` (78) | ✅ | empêche la remorque de se plier au-delà d'un angle sûr (« portefeuille ») |
| `shared/rSemiTruck/ArmorSync.lua` (82) | ✅ | réparation de blindage commune client/serveur |
| `shared/rSemiTruck/TireRestore.lua` (196) | 💤 | restauration de pneus manquants : définie, appelée par personne |
| `shared/TimedActions/rSemiTruck_TrunkDoorLockSync.lua` (104) | ✅ | synchronise le verrou de la porte de coffre avec les portes |
| `shared/rSemiTruck.Icons.lua` (14) | ✅ | icône du bouton de rangement « galerie » |
| `shared/rSemiTruck_KI5_TireConvert.lua` (290) | ✅ | recettes de conversion des pneus KI5/damnlib en pneus du jeu |
| `shared/w900overhaulrcp.lua` (47) | ✅ | compatibilité avec le mod Realistic Car Physics (s'il est actif) |

**C. Pièces ajoutées** : `server/rSemiTruck.ATATuning.lua` (611) ✅ — essieu central, pneus « bogie » appariés,
protections par roue, modèles de pièces (fonction `rSemiTruck_ATATuning_ModelOnly` appelée par les scripts).

**D. rLib** (17 fichiers, « RotatorsLib » intégrée)

| Fichier | État | Rôle |
|---|---|---|
| `shared/rLib.lua`, `rLib.Shared.lua`, `rLib.Events.lua` | ✅ | base : journal, contrôle d'arguments, système d'événements maison (`rLib.Events`) |
| `shared/rLib.Squares.lua`, `rLib.Washing.lua` | 💤 | chargés, jamais utilisés (case la plus proche, lavage) |
| `client/rLib.Client.lua`, `rLib.ClientAuto.lua` | ✅ | chargement client ; sous-menu « [DEBUG] Vehicle » (mode debug) |
| `client/rLib.Commands.lua`, `server/rLib.Commands.lua`, `server/rLib.Server.lua` | ✅ | commandes client ↔ serveur |
| `client/rLib.ContextMenu.lua` | ✅ | recherche d'options dans un menu (utilisé par la casquette, le debug) |
| `client/rLib.Events/Vehicle.lua` (247) | ✅ | branche les événements rLib sur l'attelage, l'écran mécanique, les phares ; **droits d'attelage** (remorque « réclamée » par un joueur, compatibilité avec des mods de propriété) |
| `client/rLib.Events/Debug.lua` | ✅ (debug) | événements autour du débogueur Lua |
| `client/rLib.Vehicles.Armor.lua` (292) | ✅ | blindage : répare la pièce protégée tant que l'armure tient |
| `server/rLib.Vehicles.Functions.lua` | ✅ | fonctions de pièces appelées par les scripts (modèle selon l'objet installé) |
| `client/rLib.UI/VehicleOverlayEditor.lua` (998) | ✅ (debug) | éditeur des images de l'écran mécanique, actif seulement en mode debug |
| `client/rLib.UI.lua`, `rLib.SidePanel.lua` | 💤 | bouton « Rotators » du panneau latéral, « WIP », jamais créé |

**E. Porte-voitures** : `client/MSW_ISVehicleMenu.lua` (514) ✅ menu radial (emplacements 1…N, conteneur) ;
`client/TimedActions/MSW_ISLoadVehicle.lua`, `MSW_ISLaunchVehicle.lua` ✅ actions charger/décharger ;
`server/MSW_Common_Commands.lua` (2 578) ✅ le plus gros fichier : sauvegarde complète d'un véhicule chargé
(pièces, moteur, données de mods) et sa restauration au déchargement, conteneur, droits ; `shared/MSW_Config.lua`
✅ (table vide, config optionnelle).

**F. Conteneur** : `client/TimedActions/W900_ISLoadContainer.lua`, `W900_ISUnloadContainer.lua` ✅ ;
`shared/W900ContainerVisual.lua` ✅ montre/cache le conteneur sur la remorque.

**G. Poids de la charge** : `client/PayloadDamping.lua` ✅ et `server/PayloadDamping_Server.lua` ✅ (calcul côté
client, masse fixée par le serveur) ; `shared/MassUtil.lua` ✅ (calculs) ; `shared/MSW_MassUtil.lua` (3 lignes,
alias de `MassUtil`) ; `shared/MSW_VehicleFilter.lua` ✅ (liste des véhicules concernés).

**H. Citerne** : `client/W900_CisternContext.lua` (1 145) ✅ menus ; `W900_CisternRefuel.lua` ✅ remplir à la
pompe ; `W900_DisableTsarsLibForCistern.lua` ✅ coupe la gestion de citerne de tsarslib ; `W900_HydrantContext.lua`
✅ borne à incendie ; `shared/W900_CisternParts.lua`, `W900_HydrantWater.lua` ✅ ; 6 actions dans
`shared/TimedActions/` (`ISFill…`, `ISRefuel…`, `ISTakeFluid…`) ✅ transfert progressif « comme le jeu ».

**I. Frigo** : `client/W900_FreezerRadial.lua` ✅ menu radial ; `client/W900_TsarsLibFreezerMPFix.lua` ✅
correctif multijoueur du frigo de tsarslib ; `server/Vehicles/W900_Freezer.lua` (417) ✅ refroidissement ;
`server/Vehicles/W900_Vehicles.lua` (257) ✅ recharge de batterie, mise à jour du frigo.

**J. Écran mécanique** : `client/ISCarMechanicsOverlay/*.lua` (6 fichiers, dont 2 « générés par RotatorsLib »)
✅ position des images par véhicule ; `client/Vehicles/ISUI/ISVehicleMechanicsW900.lua` ✅ ;
`client/W900_MechanicsListOrder.lua` ✅ ordre des pièces dans la liste.

**K. Apparition et butin** : `shared/rSemiTruck.SpawnList.lua`, `SpawnList_mil.lua` ✅ zones et chances
d'apparition (options sandbox) ; `server/rSemiTruck.GuaranteedSpawns_mil.lua` ✅ véhicules militaires à des
coordonnées fixes ; `server/rSemiTruck.Distribution.lua`, `Distribution_mil.lua`, `itemDistro.lua` ✅ contenu
des coffres ; `shared/TsarSpawnList.lua` ⚠ **remplace** le fichier de même nom de tsarslib (voir plus bas).

### Fichiers qui remplacent ceux de tsarslib ⚠

Deux mods qui livrent un fichier au **même chemin** : le dernier chargé remplace l'autre, le journal le dit
(`mod "rSemiTruckMaxePatch" overrides …` dans `console.txt`) [J].

- `lua/shared/TsarSpawnList.lua` : copie de celle de tsarslib, avec des taux d'apparition plus bas (17,5 au lieu
  de 30) et deux zones en plus (`containerw900`, `SemiTankerOnly`).
- `mapszones/Muldraugh, KY/tsarzones.lua` (301 lignes) remplace le fichier de 12 lignes de tsarslib. Il ne crée
  pas de zones à lui : il **remplace la liste `bigtrailer` de tsarslib** (`globalTsarZones["bigtrailer"]`) par
  ses 185 zones : `bigtrailerparkinglot` 116, `truckparkinglot` 26, `containerw900` 24, `farm` 8,
  `semitankeronly` 7, `militaryparkinglot` 3, `smalltrailerparkinglot` 1 [O : script de comptage, 2026-12-15].
  - **Depuis la 42.23, tsarslib ne lit plus ce fichier** (le jeu refuse `reloadLuaFile` aux mods) : il enregistre
    ses propres 178 places `bigtrailerparkinglot` depuis `server/metazones/TsarZonesData.lua` et ignore les
    185 zones du W900, **toutes**, pas seulement `containerw900` et `semitankeronly` [O : `tsarslib/42.23/…/
    metazones/TSARZones.lua` ; aucun Lua du W900 n'appelle `loadTsarZone` ni `registerTsarZones`]. Le jeu ne
    définit ni `truckparkinglot`, ni `militaryparkinglot`, ni `containerw900`, ni `semitankeronly` (seul `farm`
    est vanilla) [J : `<jeu>/media/lua/`] : les listes d'apparition du W900 pour ces zones
    (`rSemiTruck.SpawnList.lua`, `SpawnList_mil.lua`, `TsarSpawnList.lua`) ne servent plus. Les apparitions
    militaires à coordonnées fixes (`GuaranteedSpawns_mil`) ne sont pas concernées. À confirmer en jeu.
  - **Avant la 42.23**, c'était l'inverse : la liste du W900 (116 places pour remorques) remplaçait les 178 places
    de tsarslib 3.31, vérifiées sur la carte B42.
  - Correction possible : fournir les zones du W900 comme module Lua sous une table à lui
    (`TsarZoneDefs["w900"]`, puis `registerTsarZones`), et ne plus livrer ce fichier ([tsarslib.md](tsarslib.md)).

### Autres fichiers

| Dossier | Contenu | Inutilisé (aucune référence trouvée) |
|---|---|---|
| `scripts/` (31 fichiers) | 13 véhicules (`vehicles_*`, `trailer_*`, `W900_Container`), 13 modèles de véhicules (`templates/`), 89 modèles 3D déclarés (`vehicles_rSemiTruck_models.txt`), 24 objets, 19 recettes, sons, réparations | modèle de véhicule `VehicleFreezer` (aucun véhicule ne l'utilise) ; objets du module `Rotators` marqué *Legacy* (gardés : une réparation les cite) |
| `models_x/vehicles/` (25 `.fbx`) | carrosseries, roues, blindages, remorques | 5 : `ContainerTrailerx`, `trailers_Van_BodyArmorx`, `xtrailers_Van_BodyArmor`, `vehicles_rSemiTruck_models`, `ATA_wheelchain` (ce dernier **remplace** aussi celui de tsarslib) |
| `textures/` (≈ 120) | camions (30), remorques (54), camouflages (16), bâches, casquette, icônes | non vérifié |
| `sound/` (10) | moteur, démarreur, frein à air, klaxon, portes | 2 : `crank2.m4a`, `truckidling01.wav` ; `truckrpm` existe en `.wav` et `.m4a` |
| `ui/` | images de l'écran mécanique (≈ 130), icônes de menus, logo Rotators | logo Rotators (bouton jamais créé) |
| `clothing/`, `FileGuidTable.xml` | la casquette | — |
| `shaders/` | vide | — |
| `lua/shared/Translate/` | 28 langues | fichiers `.txt` ignorés ; 21 langues = copies de l'anglais |

### Ce que la carte dit pour une réécriture (option 3)

- **Réutilisable tel quel** : modèles 3D, textures, sons, images de l'écran mécanique, scripts de véhicules
  (à relire), traductions `EN`.
- **Gros morceaux de logique** : citerne (≈ 2 800) et porte-voitures (≈ 3 200), qui doublent ou corrigent ce que
  tsarslib sait déjà faire ; rLib (≈ 2 400) dont une partie seulement sert.
- **Dépendance tsarslib** : attelage (`trailerTruck`), pièces ajoutées (ATA), zones d'apparition, frigo. Une
  réécriture devra choisir : garder tsarslib (moins de code) ou s'en passer (plus de contrôle, plus de code).
  Étude de la bibliothèque, API et pièges : [tsarslib.md](tsarslib.md).
- **Mort ou inutilisé** : ≈ 560 lignes de Lua (`VehicleEnterFix`, `TireRestore`, `rLib.UI`/`SidePanel`,
  `rLib.Squares`/`Washing`), 5 modèles 3D, 2 sons, un modèle de véhicule.

## « Rotators » et la casquette

« Rotators » est la signature des auteurs d'origine (Lexx est cité dans `rSemiTruck.lua` : « Your rLib is older
than Lexx's mouse ») [O] — [?] nature exacte (équipe de modding ?) non vérifiée hors du mod. On la retrouve
dans : le préfixe `r` (`rSemiTruck`, `rLib`), la bibliothèque **RotatorsLib** (`rLib`, intégrée au mod depuis la
branche 42.17 selon `ChangeLog.txt`), les modules de scripts `Rotators` et `RotatorsClothing`, et un logo
`ui/rLib/rotators-40x40.png` (bouton de panneau latéral de `rLib.UI.lua`, marqué « WIP » et jamais créé :
`rLib.UI.Init` n'est appelé nulle part).

La **casquette** `RotatorsClothing.Hat_BaseballCapRotators` est un clin d'œil des auteurs : casquette noire
avec un logo « R » (`textures/clothes/hat/BaseballCapRotators.png`), portable à l'endroit ou à l'envers. Elle
apparaît dans le coffre du tracteur (`SemiTruckTrunk`, poids 3) et la caisse à outils des remorques
(`TrailerVanToolbox`, poids 1) (`server/rSemiTruck.Distribution.lua`). `client/rSemiTruck.ClothingFix.lua`
corrige le menu « Porter à l'endroit / à l'envers » du jeu, qui passe le type sans module : il ajoute
`RotatorsClothing.` devant.

## Règles d'usage

- **Ne jamais activer en même temps que le W900 d'origine** : les deux définissent les mêmes véhicules
  (`Base.SemiTruck`, …) ; le dernier chargé l'emporte **[?]** (ordre de chargement non vérifié).
- Les véhicules d'une partie existante gardent leurs noms de script : passer de l'original à MaxePatch
  devrait les conserver **[?]** (à vérifier en jeu).

## Audit des traductions (2026-12-14, jeu 42.23.0)

Méthode : script jetable qui compare les `.json` de chaque langue à `EN`, les clés `getText("…")` du Lua
aux `EN` du mod, du jeu et de tsarslib, et les noms attendus des scripts (`IGUI_VehicleName<véhicule>`,
`IGUI_VehiclePart<pièce>`, noms d'objets et de recettes) ; plus une recherche de texte allemand dans le Lua.

**Joueur en anglais** : `EN` contient 189 clés. **Correction (2026-12-14, soir)** : la vérification des noms
de véhicules et de pièces était fausse (faite avec la fonction `grep` de l'environnement, un `ugrep` qui ne
se comporte pas comme GNU grep) ; refaite avec `command grep` : `SemiTrailerLowBed` n'a **pas** de nom `EN`,
et 32 pièces n'ont pas de `IGUI_VehiclePart…` (beaucoup sont sans doute cachées, `category = nodisplay` :
à trier, voir « À faire »). Objets et recettes : à revérifier de même. Problèmes trouvés :

| Problème | Où | Ce que voit le joueur |
|---|---|---|
| Texte allemand en dur | `client/MSW_ISVehicleMenu.lua:495` : `" (kein Platz)"` (porte-voitures, pas de place pour décharger) | « Slot 1 … (kein Platz) » |
| Texte allemand en dur | `client/MSW_ISVehicleMenu.lua:119,121` : `"Unbekannt"` (nom du véhicule chargé si ses données manquent) | « Unbekannt » |
| Texte anglais en dur (non traduisible) | `client/VehicleEnterFix.lua:118` (« Move Up ») ; `client/rLib.Events/Vehicle.lua:186`, `server/MSW_Common_Commands.lua:1837,2280` (« You are not allowed to tow/load this claimed … ») | anglais dans toutes les langues |
| Clé absente de tous les `.json` | `IGUI_MSW_VehicleBlacklisted` (`MSW_ISVehicleMenu.lua:223`) : n'existe que dans les `.txt` ES/FR/PTBR/RU, ignorés | le nom de la clé |
| Clé absente partout | `IGUI_PlayerText_CannotReachGasPump` (`W900_CisternRefuel.lua:97`) | le nom de la clé |

Les messages allemands de `server/MSW_Common_Commands.lua` (« Fahrzeug in Slot … ») sont des journaux de
débogage commentés : sans effet. `client/VehicleEnterFix.lua` (« Move Up ») est entièrement commenté, et
`rSemiTruck.Event.EnterVehicle` (`client/rSemiTruck.lua`, fenêtres « Your rLib is … ») n'est inscrit sur
aucun événement : code mort, non traité. Le sous-menu « [DEBUG] Vehicle » (`rLib.ClientAuto.lua`) n'existe
qu'en mode débogage : texte de débogage, reste en dur.

### Corrections appliquées (2026-12-14)

Règle : tout texte affiché au joueur passe par une clé avec au moins sa valeur `EN` ; le débogage est en
anglais, en dur ([../CLAUDE.md](../CLAUDE.md)). Clés ajoutées dans `EN/IG_UI.json` :

| Clé | Valeur `EN` | Remplace |
|---|---|---|
| `IGUI_MSW_UnknownVehicle` | Unknown vehicle | `"Unbekannt"` (`MSW_ISVehicleMenu.lua`, ×2) |
| `IGUI_MSW_NoSpaceToUnload` | (no space) | `" (kein Platz)"` (`MSW_ISVehicleMenu.lua`) ; l'espace qui sépare reste dans le code |
| `IGUI_MSW_ClaimedTrailerNoTow` | You are not allowed to tow this claimed trailer. | texte en dur (`rLib.Events/Vehicle.lua`, `MSW_Common_Commands.lua`) |
| `IGUI_MSW_ClaimedVehicleNoLoad` | You are not allowed to load this claimed vehicle. | texte en dur (`MSW_Common_Commands.lua`) |
| `IGUI_MSW_VehicleBlacklisted` | This vehicle cannot be loaded. | clé déjà utilisée, absente des `.json` |
| `IGUI_PlayerText_CannotReachGasPump` | I can't reach the gas pump. | clé déjà utilisée, absente partout (style des `IGUI_PlayerText_` du jeu : 1ʳᵉ personne) |
| `IGUI_W900_DrainCistern` | Drain Cistern | `"Drain Cistern"` (titre de la barre de progression, `ISTakeFluidFromW900Cistern.lua`) |

Les 5 journaux de débogage commentés en allemand de `MSW_Common_Commands.lua` sont traduits en anglais.
**[?]** `MSW_Common_Commands.lua` tourne côté serveur : `getText` y rend la langue **du serveur**, pas celle
du joueur (même limite que les `showHaloNote` d'origine).

**Code entièrement en anglais** (2026-12-14) : les 35 lignes de commentaires allemands (`PayloadDamping.lua`,
`PayloadDamping_Server.lua`, `MassUtil.lua`, `MSW_VehicleFilter.lua`, `MSW_Common_Commands.lua`) sont
traduites. Aucun identifiant (variable, fonction, fichier) n'était en allemand : vérifié par une recherche des
lettres `äöüß` et par une comparaison des mots des identifiants avec le dictionnaire anglais
(`/usr/share/dict/words`). Scripts (`.txt`), XML et `sandbox-options.txt` : rien en allemand.

**Autres langues** :
- Vraies traductions (partielles) : DE (complet), FR, ES, PTBR, RU (≈ 100–110 clés traduites), JP (153) ;
  il leur manque les 27 clés ajoutées récemment (conteneur, déchargement du porte-voitures, options
  sandbox du conteneur) → repli anglais.
- 21 autres langues (AR, CA, CN, IT, PL…) : copies de `EN` (une seule clé différente) → anglais.
- Fichiers `.txt` (format B41) dans DE, EN, ES, FR, PTBR, RU : ignorés par le jeu ; leurs clés propres sont
  surtout d'anciens noms B41 (`ItemName_…`, `Recipe_…` d'objets renommés), sauf `IGUI_MSW_VehicleBlacklisted`.
- Clés présentes dans une langue mais pas en `EN` (DE/ES/FR/PTBR : `Base.Battery1`…`4`,
  `IGUI_VehiclePart750FuelTank`, anciennes recettes PTBR) : inutilisées ou restes, sans effet pour un joueur
  anglais.

## Échelle par rapport au réel (2026-12-17, jeu 42.23.0)

Méthode : maillage `Body_mesh` des FBX × `scale` 0.01 du modèle × `scale` 1.14 du véhicule (règle dans
[scripts.md](scripts.md)), repères pris sur les sommets extrêmes ; positions des roues tirées du script
(`template_rSemiTruck.txt`, × 1.14). L'avant du maillage est côté z négatif (axe inversé au chargement).
Tableau complet : `mods/vehicles_dimensions.csv` (hors git).

| Cote | En jeu | Réel | Rapport |
|---|---|---|---|
| Pare-chocs → arrière de cabine (BBC), Day Cab | 2,85 m (paroi arrière nette, toutes hauteurs) | W900L 130 in = 3,30 m (brochure) ; W900B 3,086 m (manuel carrossier 2012) | 0,86 / 0,92 |
| Pare-chocs → essieu avant | 0,73 m | W900B 0,80 m | 0,92 |
| Essieu avant → arrière de cabine | 2,12 m | W900B 2,286 m | 0,93 |
| Largeur de cabine (au-dessus des rétroviseurs) | 1,62 m | W900B 1,834 m | 0,88 |
| Écart des essieux arrière | 1,18 m | W900B 1,321 m | 0,90 |
| Longueur hors tout, Flat Top | 7,22 m | un exemple : W900 1985 flat-top, empattement 240 in, 28 ft (annonce, non vérifiée) | 0,85 |

- Le tracteur est à la **même échelle que les voitures vanilla** (0,85–0,95) : le rapport 1,01 d'abord calculé
  venait d'une longueur réelle mal choisie (maximum de la plage Wikipédia « 160-280 in », qui ne peut pas être
  une longueur hors tout). Les remorques du mod sont plus réduites (0,66–0,87), le conteneur à 0,91.
- Flat Top et Day Cab ont le même avant ; la couchette ajoute 0,93 m. Empattement en jeu 5,15 m (203 in),
  dans la plage du manuel (181–331 in).
- Les cotes réelles du W900L (porte-à-faux, essieu-cabine, largeur) ne sont que sur les plans du manuel
  carrossier Kenworth, dont le PDF refuse les accès automatisés (403) : comparaison au W900B à défaut. [?] Le
  mod imite-t-il un W900L ou un W900B : non tranché (capot plus long de 10 in sur le L).

## À faire

Retours du premier essai en jeu (mainteneur, 2026-12-14, jeu **42.23.0**, mode debug, solo) et points
ouverts. Les pistes sont des hypothèses, à vérifier.

| # | Sujet | Constat | Piste |
|---|---|---|---|
| 1 | **`W900_Container`** : c'est quoi ? | — | Réponse : un **conteneur maritime traité comme un véhicule sans roues** (« Shipping Container », `scripts/vehicles/W900_Container.txt`), qu'on charge sur la remorque porte-conteneur (`SemiTrailerContainer`) et qu'on décharge à gauche, à droite ou derrière (`W900_ISLoadContainer.lua`, `W900_ISUnloadContainer.lua`) ; 3 compartiments de rangement. |
| 2 | ✅ « Containercompartment » ×3 | nom sans espace, 3 fois identique | Corrigé : « Container Compartment 1/2/3 » (`EN/IG_UI.json`) ; FR plus tard. |
| 3 | Le personnage **traverse le modèle 3D** du conteneur après l'apparition | — | Collision : `useChassisPhysicsCollision = false` + une `physics box` dans `W900_Container.txt` ; un véhicule sans roues ni moteur n'a peut-être pas de collision active avec les personnages [?]. |
| 4 | **Points d'interrogation rouges** sur un arbre (capture du 2026-12-14 23:20) | — | Le jeu dessine un « ? » pour une tuile manquante. `console.txt` : `CellLoader> missing tile vegetation_groundcover_01_18…23` (tuiles du jeu). Ni W900 ni tsarslib n'ont de tuiles ni ne citent ces noms → **probablement pas le mod** (sauvegarde ou carte face à la 42.23 ?) [?]. À confirmer : même endroit sans aucun mod. |
| 5 | `SemiTruckBox` **tourne beaucoup moins** que `SemiTruck` | ressenti | `steeringIncrement` 0,03 (Box, `template_rSemiTruckBox.txt`) contre 0,04 (`vehicles_rSemiTruck.txt`) : le volant tourne 25 % moins vite ; `steeringClamp` 0,35 contre 0,3. L'empattement joue aussi. À mesurer (rayon de braquage). |
| 6 | **Superposition de sprites** dans la fenêtre de **choix de siège** (capture du 2026-12-14 23:25, « Exit Vehicle ») | les repères de place 1, 2 se superposent | Fenêtre du jeu qui place les sièges d'après le véhicule (positions des passagers ou image de siège du script) [?] : à étudier. |
| 7 | ✅ « Flatbed » = porte-voitures ? | — | Oui : « W900 Car Flatbed » = `SemiTrailerCartrailer`. L'autre porte-voitures, `SemiTrailerLowBed` (surbaissé, 3 places, absent des listes d'apparition : seulement par le menu debug), n'avait pas de nom `EN` → ajouté : « W900 Lowbed Car Trailer » (anciens `.txt` : FR « Plateau pour voiture »). |
| 8 | Journal : `Couldn't find item Base.LightBulb2` (×5) | au moment de l'apparition du porte-voitures | Absent de W900, tsarslib et damnlib (recherche du nom) : origine inconnue [?]. |
| 9 | Journal : `ItemPickInfo -> cannot get ID for container: TruckBedContainer_1/2/3` | — | Conteneurs du mod sans identifiant de type connu du jeu (message `LOG`, pas une erreur) [?]. |
| 10 | ✅ Noms manquants (pièces, objets, recettes) | revérifiés avec `command grep` et un script Python | **Pièces** : les 32 sans nom sont toutes cachées — `part wrecker*` avec `category = nodisplay` (lowbed), `ATAMultiSlotWrecker`, `MSWCarCover1-5`, `PassengerCompartment` en `nodisplay` — ou inutilisées (`FreezerFrontLeft`, modèle `VehicleFreezer` utilisé par aucun véhicule) ; l'écran mécanique du jeu n'affiche que `category ~= "nodisplay"` [J : `ISVehicleMechanics.lua`, `initParts`]. **Objets** ajoutés (`EN/ItemName.json`) : `Base.Tank2000M_2` « 2000L Milk Tank », `Rotators.Tank125` « 125L Fuel Tank », `Rotators.Tank750_2` « 2000L Fuel Tank » (contenance 2000 malgré le nom), les 2 casquettes `RotatorsClothing.Hat_BaseballCapRotators(_Reverse)` « Baseball Cap - Rotators » (style du jeu : même nom à l'envers). **Recettes** (`EN/Recipes.json`) : la clé `CraftTank125_2` ne correspondait à aucune recette → renommée `CraftTank125` ; ajout de `SemiTrailerRoofrack`, `SemiTrailerLadder`. |
| 11 | Version du jeu | jeu passé en **42.23.0** le 2026-12-14 (jar daté de 17:06) | `versionMin=42.22` reste valable. tsarslib charge son dossier `42.23/`. La version de référence de la doc (`42.22.2`, [README.md](README.md)) est à mettre à jour. |
| 12 | Liens symboliques ignorés ? | — | Voir [workshop.md](workshop.md) ([?] bac à sable flatpak). |
| 13 | ⚠ **Zones d'apparition du W900 en 42.23** | établi par lecture du code (2026-12-15) : aucune des 185 zones du W900 n'est créée en 42.23 (voir « Fichiers qui remplacent ceux de tsarslib ») | Confirmer en jeu (conteneurs, citernes, parkings de camions) ; puis fournir les zones comme module Lua sous une table à nous (`TsarZoneDefs["w900"]` + `registerTsarZones`, [tsarslib.md](tsarslib.md)). |
| 14 | `TsarSpawnList.lua` et `ATA_wheelchain.fbx` remplacent ceux de tsarslib | taux d'apparition des parkings de tsarslib abaissés pour **tous** les mods qui s'en servent | Décider : garder, renommer, ou ne plus remplacer. |

## État

- 🔄 Copie fidèle faite ; copiée (pas liée) dans `~/.var/app/com.valvesoftware.Steam/Zomboid/mods/` le
  2026-12-14 ; **test en jeu en cours** (mainteneur). Ce dossier contient aussi une copie locale de
  l'original `rSemiTruck`, actif dans `mods/default.txt` à cette date : à désactiver.
- ⏳ Étude détaillée : script du tracteur, attelage, puis Lua (citerne, porte-voitures, masse de la charge).
