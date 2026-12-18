# Driving Skill (`MaxeDrivingSkill`)

Notre mod de compétence de conduite. Dossier prévu : `mods/MaxeDrivingSkill/` (pas encore créé). Conception
décidée avec le mainteneur le 2026-12-17 ; **aucune ligne de code avant validation de cette page**. Idées
tirées de l'étude des deux mods existants ([DrivingSkill.md](DrivingSkill.md)), code entièrement réécrit
(ils n'ont pas de licence : [third-party-mods.md](third-party-mods.md)). Marques : [README.md](README.md).
Jeu de référence : **42.23.0** (Steam flatpak).

## Décisions (2026-12-17)

| # | Question | Décision |
|---|---|---|
| D1 | Niveau **neutre** (effets nuls) | niveau **3** : malus en dessous, bonus au-dessus ; à ajuster au besoin |
| D2 | Vitesse de gain d'XP | au départ celle de Running (1 tirage par seconde, 5 %) ; **remplacée par D6 et D7** (gain chaque seconde selon la vitesse). Subtilités plus tard (voir [Idées pour plus tard](#idées-pour-plus-tard)) |
| D3 | Suivi par git | oui : ligne `!/mods/MaxeDrivingSkill/` dans `.gitignore` à la création du dossier |
| D4 | Table des effets | valeurs ci-dessous retenues pour les tests initiaux, ajustées ensuite |
| D5 | Zombies percutés | deux effets : dégâts **au véhicule** (colonne Collisions) et dégâts **au zombie** (colonne Zombies) |
| D6 | Facteur × 0,25 du jeu sur une compétence sans points de départ (Running en est exempté) | **compenser** (2026-12-18) : même XP moyenne que Running ; reformulé par le mainteneur en « 1 point par seconde à 20 % » (= 4 points à 5 %, même moyenne, progression plus régulière) |
| D7 | XP selon la vitesse | **décidé dans le principe** (2026-12-18) : une voiture de sport doit entraîner plus vite qu'un utilitaire ; une chance de 20 % par seconde, gain **proportionnel à la vitesse**, 10 points à 200 km/h, soit **vitesse / 20** points (6 à 120 km/h) ; le bonus de vitesse max du niveau l'augmente un peu ([Vitesse maximale](#vitesse-maximale-dun-véhicule)). Droite pure, sans minimum : 0,25 point à 5 km/h (rouler au pas n'entraîne presque pas). Codé le 2026-12-18 (`Config.xp`, `Xp.lua`). **Adoucissement** (même jour, après S2) : un gain **chaque seconde** (100 %), points divisés par 5, soit **vitesse / 100** (2 points à 200 km/h) ; même XP moyenne. **Puis × 5** (même jour) pour raccourcir la montée : **vitesse / 20** points par seconde (10 à 200 km/h) ; à 100 km/h et multiplicateur 1, niveau 10 en ~7 h 17 de conduite réelle |

## Cadre

- `id=MaxeDrivingSkill`, nom affiché **« Driving Skill »** (`name=`, titre Workshop), `author=Maxe`,
  `modversion=0.1.0`, licence MIT. Convention d'id : [mod-info.md](mod-info.md#règles-de-lid).
- B42 seul : `42.23/mod.info` (`versionMin=42.23`), le reste dans `common/`.
- Traductions EN et FR (le FR fait foi, comme Vehicle Snap) ; tout texte affiché passe par `getText`.
- Une seule option sandbox en v0.1, imposée par le jeu : le multiplicateur d'XP `MultiplierConfig.Driving`.
  **La table des effets est un fichier Lua** du mod (`shared/`), identique pour tous en multi.
- Hors v0.1 : livres, trait, profession, options sandbox. Les traits vanilla *Speed Demon* / *Sunday Driver*
  ne sont pas touchés : nos multiplicateurs s'appliquent à la valeur vanilla, qui inclut déjà leur effet [?].

## Compétence : calquée sur Running

Running (`Sprinting`) dans le jeu [J : `PerkFactory`, `XpUpdate.lua`] : catégorie **Physique**
(`PhysicalCategory`), **sans** le drapeau `passive` (réservé à Fitness et Strength ; il ne change que
l'interface), aucun livre, XP donnée côté serveur.

| Élément | Valeur |
|---|---|
| Déclaration | `common/media/perks.txt`, compétence **`Driving`**, parent **`PhysicalCategory`** (id de la catégorie Physique, celle de Running) |
| `passive` | `false` |
| Seuils (XP par niveau) | écrits dans `perks.txt` : 50, 100, 200, 500, 1 000, 2 000, 3 000, 4 000, 5 000, 6 000 ; **le jeu les multiplie par 1,5** pour toutes les compétences, vanilla comprises (`PerkFactory.AddPerk`) [J], d'où 75 … 9 000 (total 32 775), identiques à Running ; constaté dans le journal de S1 (`xp1=75 xp5=1500 xp10=9000`) |
| Traits d'apprentissage | « Surdoué » (*Fast Learner*) : gains d'XP × 1,3 ; « Lent d'esprit » (*Slow Learner*) : × 0,7 [J : `IsoGameCharacter$XP.AddXP`]. Le jeu exclut Running du malus de « Lent d'esprit » (et Fitness/Strength des deux) par une liste écrite en dur (`isSkillExcludedFromSpeedReduction`) : Conduite **ne peut pas** reprendre cette exception, elle subit les deux traits |
| Description | `IGUI_perks_<translation>_Description`, affichée dans le panneau des compétences (clé manquante vue en S1, ajoutée) |
| Multiplicateur | « **Multiplicateur de conduite** » (« Driving Multiplier »), option `MultiplierConfig.Driving` dans `common/media/sandbox-options.txt` (sinon erreur quand l'XP globale est désactivée [J]) ; mêmes bornes que le vanilla : décimal, 0 à 1 000, défaut 1 [J : `SandboxOptions$MultiplierConfig`] ; seule option sandbox du mod, rangée **dans la page vanilla** des multiplicateurs (`page = Character`, voir ci-dessous) |

**Page du multiplicateur** [J : `client/OptionScreens/ServerSettingsScreen.lua`, fin du fichier, 42.23.0] :
l'écran des réglages ajoute une option de mod à la page vanilla dont le nom (ou le titre) est égal à son
`page =` ; sinon il crée une page à part. Les multiplicateurs d'XP vanilla sont les derniers réglages de la
page `Character` : avec `page = Character`, le nôtre s'affiche juste après eux. Seule différence avec les
vanilla : il n'est **pas grisé** quand le multiplicateur global est activé (liste vanilla écrite en dur dans
`client/OptionScreens/SandboxOptions.lua`) ; l'infobulle le précise.

**Application du multiplicateur** [J : `IsoGameCharacter$XP.AddXP`, `LuaManager$GlobalObject.addXp`,
`GameServer.addXp`, 42.23.0, bytecode] : `addXp` (solo comme serveur) passe par la branche qui applique les
multiplicateurs. Chaque gain est multiplié par le **multiplicateur global** si l'interrupteur global est
activé, **sinon** par `MultiplierConfig.Driving` ; s'y ajoutent les traits d'apprentissage du personnage,
appliqués avant. Le rapport de démarrage écrit le multiplicateur en vigueur (`effectiveXpMultiplier`).

**Bonus de départ (B42)** [J : même méthode, `SurvivorDesc.getXPBoostMap`, 42.23.0, bytecode] : avant les
traits, chaque gain est multiplié selon les points que la profession et les traits ont donnés à la compétence
à la création du personnage :

| Points de départ dans la compétence | Facteur |
|---|---|
| aucun (ou 0) | **× 0,25**, sauf Running, Fitness et Strength, exemptés (`isSkillExcludedFromSpeedReduction`) |
| 1 | × 1 (Running : × 1,25) |
| 2 | × 1,33 (sauf Fitness et Strength) |
| 3 ou plus | × 1,66 (sauf Fitness et Strength) |

Aucune profession ne donne de points en Conduite : **chaque gain est donc × 0,25 pour tous les personnages**,
alors que Running, exempté, reçoit × 1. Mesuré en S2 (2026-12-18) : `gained=0.5` par gain = 1 × 0,25 × 2
(multiplicateur global). Au rythme de Running, la Conduite progresse donc **4 fois moins vite** que Running
(niveau 10 en ~728 h à multiplicateur 1). Décision en attente : compenser ou non (D6).

Lecture de `perks.txt` [J : `CustomPerks.init`, `parsePerk`, 42.23.0, bytecode] : pour chaque mod actif,
`<dossier de version>/media/perks.txt`, **sinon** `common/media/perks.txt` (pas les deux) ; clés `parent`,
`translation`, `passive`, `xp1` à `xp10`, `VERSION` obligatoire ; nom affiché = `IGUI_perks_<translation>`.
Une compétence déjà déclarée (par le vanilla ou un autre mod) n'est pas recréée, mais `AddPerk` est rappelé
avec la nouvelle définition : le dernier mod lu l'emporte probablement [?].
| Nom | EN « Driving », FR « Conduite » |
| Livres | aucun |

**Gain d'XP** (même mécanique que `isRandXp(1000, 0.05, Perks.Sprinting)` de Running) : une fois par seconde
réelle, si le personnage est **conducteur** d'un véhicule dont le moteur tourne et qui roule à **≥ 5 km/h**,
un gain **certain** de **vitesse / 20** points (`addXp`), que le jeu multiplie ensuite par 0,25 (D6), par
le multiplicateur d'XP et par les traits. `isRandXp` tire `ZombRand(1 / chance) == 0` [J] : avec une chance
de 1, `ZombRand(1)` vaut toujours 0 ; on garde `isRandXp` pour son minuteur d'une seconde réelle, celui de
Running.
Le rythme ne dépend ni du FPS ni de la vitesse du jeu. Les passagers ne gagnent rien. Code côté serveur (et
dans le jeu en solo). XP par seconde = vitesse / 80 × multiplicateur : à 20 km/h, 5 fois celle de Running ;
à 100 km/h, 1,25 XP/s, soit 4 500 XP/h et le niveau 10 (32 775 XP) en ~7 h 17 de conduite réelle.

## Table des effets

Fichier `Config.lua`, une ligne par niveau de **conduite du conducteur**. Valeurs = **multiplicateurs**
de la valeur vanilla, écrits directement dans la table (décision du 2026-12-18) : 1,15 = vanilla × 1,15.
**Provisoires** : réglées après les tests T1 à T4.

| Niveau | Accélération | Freinage | Vitesse max | Bruit | Collisions | Usure | Blessures | Zombies |
|---|---|---|---|---|---|---|---|---|
| 0 | 0,85 | 0,85 | 0,90 | 1,20 | 1,30 | 1,50 | 1,30 | 0,80 |
| 1 | 0,90 | 0,90 | 0,93 | 1,13 | 1,20 | 1,33 | 1,20 | 0,87 |
| 2 | 0,95 | 0,95 | 0,97 | 1,07 | 1,10 | 1,17 | 1,10 | 0,93 |
| 3 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| 4 | 1,02 | 1,02 | 1,01 | 0,97 | 0,96 | 0,93 | 0,96 | 1,14 |
| 5 | 1,04 | 1,04 | 1,02 | 0,94 | 0,92 | 0,86 | 0,92 | 1,29 |
| 6 | 1,06 | 1,06 | 1,03 | 0,91 | 0,88 | 0,79 | 0,88 | 1,43 |
| 7 | 1,08 | 1,08 | 1,04 | 0,88 | 0,84 | 0,72 | 0,84 | 1,57 |
| 8 | 1,10 | 1,10 | 1,05 | 0,85 | 0,80 | 0,65 | 0,80 | 1,71 |
| 9 | 1,12 | 1,12 | 1,06 | 0,82 | 0,76 | 0,58 | 0,76 | 1,86 |
| 10 | 1,15 | 1,15 | 1,08 | 0,80 | 0,70 | 0,50 | 0,70 | 2,00 |

Sens de chaque colonne :

| Colonne | Agit sur | Exemple « 0,70 » |
|---|---|---|
| Accélération | puissance moteur (`setEngineFeature`) | puissance × 0,7 |
| Freinage | force de freinage (`setBrakingForce`) | force × 0,7 |
| Vitesse max | vitesse maximale (`setMaxSpeed`) | vitesse × 0,7 |
| Bruit | intensité sonore du moteur, qui attire les zombies | bruit × 0,7 |
| Collisions | perte d'état des pièces lors d'un **choc** (obstacle, véhicule, zombie, animal) | perte × 0,7 |
| Usure | perte d'état des pièces **en roulant** (freins, suspension, silencieux, pneus) | perte × 0,7 en moyenne |
| Blessures | blessures des **occupants** dans un accident | blessures × 0,7 |
| Zombies | dégâts infligés au **zombie** percuté ou écrasé (« 2,00 » : dégâts doublés) | dégâts × 0,7, si le zombie survit au choc (voir plus bas) |

## Vitesse maximale d'un véhicule

Il n'existe **pas de vitesse maximale commune** à tous les véhicules [J] :

- chaque script de véhicule a un `maxSpeed` ; vanilla 42.23.0 : 60 (28 scripts), 65 (54), 70 (24), 75 (3),
  90 (12), 100 (5), 105 (1), 120 (3, voitures de sport et de police) [J : `media/scripts/`] ;
- `maxSpeed` n'est pas un plafond strict : au-delà, le moteur physique réduit la poussée par
  `(maxSpeed + 20 − vitesse) / 20`, nulle à **`maxSpeed` + 20 km/h** [J : `CarController.control_ForwardNew`,
  42.23.0, bytecode]. Mesuré en S2 : taxi (`maxSpeed = 90`) à 109,7 km/h au plus. Vitesse de pointe réelle
  vanilla : de ~80 à ~140 km/h ;
- trait *Speed Demon* : le seuil devient `maxSpeed × 1,15` ; *Sunday Driver* : poussée × 0,75 et seuil
  `maxSpeed × 0,6` (même fonction) ;
- **en multi**, le client coupe la poussée dès que `getCurrentSpeedKmHour()` atteint l'option serveur
  `SpeedLimit` (même fonction) : à vérifier en multi, car cela plafonnerait tous les véhicules à 70 km/h
  par défaut et contredit ce que la page disait de l'anti-triche (cases par seconde) [?] → T3.

## Usure et collisions : ce que fait le jeu

**Usure** [J : `server/Vehicles/Vehicles.lua`, 42.23.0] : perte lente, **1 point à la fois**, moteur allumé.

| Pièce | Condition | Chance de perdre 1 point à chaque mise à jour de la pièce |
|---|---|---|
| Freins (`Vehicles.Update.Brakes`) | en freinant | min(80, vitesse au début du freinage) / 20, en % (≤ 4 %) |
| Suspension, silencieux, pneus (`Vehicles.LowerCondition`) | > 10 km/h | indice d'usure de la pièce × 4 (indice hors-piste / efficacité hors-piste si hors route) + vitesse / 200 + \|braquage\| / 2, en % |
| Pneus, en plus (`Vehicles.Update.Tire`) | idem | perte d'air (chance / 2) ; éclatement possible sous 15 d'état ou sans air |

Le moteur ne s'use pas en roulant. Les **remorques ne s'usent pas** : l'usure exige un moteur allumé.

**Collision avec un obstacle** [J : `BaseVehicle.crash`] : perte brutale sur plusieurs pièces de l'avant ou de
l'arrière ; c'est aussi le seul chemin qui **blesse les occupants** (`damagePlayers`, si l'option sandbox
« Dégâts au joueur en cas d'accident », `PlayerDamageFromCrash`, est activée — vrai par défaut).

**Collision avec un zombie, un joueur ou un animal** [J : `BaseVehicle.applyDamageFromHitCharacters`,
`calculateDamageWithCharacter`, `damageFromHitChr`, `addDamageFrontHitAChr`, 42.23.0, bytecode] :

- calculée **sur le client du conducteur** (ou dans le jeu en solo) à chaque personnage percuté ;
- dégâts par personnage = 0 sous 5 km/h, sinon `60 × easeOutQuad(clamp((vitesse − 5) / 155, 0, 1))`, arrondi
  (`easeOutQuad(t) = 1 − (1 − t)²`) : environ **18 à 30 km/h, 30 à 50 km/h, 44 à 80 km/h, 60 à 160 km/h** ;
  pour un animal, le 60 est multiplié par min(poids / 50, 1,5) ;
- sommés séparément pour l'avant et l'arrière (`isCharacterInFront`), puis répartis au hasard sur le capot,
  le moteur, le pare-brise, les pneus avant et les phares (ou l'arrière) ; ajoute du sang sur la carrosserie ;
- en multi, le client envoie la commande Lua `vehicle` / `damageFromHitChr` (`dmgFront`, `dmgBack`) ; le
  serveur l'applique dans `server/Vehicles/VehicleCommands.lua` si l'expéditeur est le conducteur ;
- **ne blesse pas les occupants** (aucun appel à `damagePlayers`) ; rien si le conducteur est en mode dieu.

**Dégâts au zombie** [J : `IsoGameCharacter.onHitByVehicleApplyDamage`, `calculateDamageFromVehicleImpact`,
`calculateDamageFromVehicleRunOver`, `applyDamageFromVehicleHit`, 42.23.0, bytecode] :

- zombie **debout percuté** : dégâts = `10 × easeOutQuad((v − 2) / 18)`, 0 si v < 2, où v est la vitesse
  d'impact (`getImpactVelocity`, unité [?], probablement m/s) ; appliqués une fois au choc ;
- zombie **au sol écrasé** : à chaque mise à jour tant que la roue est sur lui,
  `0,2 × 0,5 × easeOutQuad((v − 0,2) / 9,8) × multiplicateur de temps du jeu` ;
- appliqués par `CombatManager.applyDamage` (rien si le zombie est invulnérable) ; le drapeau
  `isVehicleCollision()` du zombie passe à vrai ; s'il meurt, le conducteur est crédité du kill ;
- **aucun événement Lua** pour ce choc : `OnHitZombie` n'est déclenché que par une arme
  (`IsoZombie.Hit`) ; `OnZombieDead` l'est à la mort, quelle qu'en soit la cause ;
- en multi, le client du conducteur calcule le choc et l'envoie au serveur (`VehicleHitZombiePacket`), qui
  l'applique de son côté ; détail du traitement serveur à vérifier [?].

## Architecture

### Client du conducteur : accélération, freinage, vitesse max

Le moteur physique (`CarController`, non exposé à Lua) relit à chaque tick la puissance, la force de
freinage et la vitesse max du véhicule [J]. Le client du conducteur a l'autorité physique en multi
(`Authorization.Local`) : modifier ces valeurs sur son client suffit, **et seul lui** les voit.

- **Prise du volant** : relever les valeurs vanilla, appliquer valeur vanilla × (1 + %).
- **Surveillance** : chaque tick, si une valeur s'écarte de la cible, relever la nouvelle valeur vanilla et
  réappliquer. Causes connues : `updatePartStats` (recalcule freinage et bruit quand l'état d'une pièce
  change, par exemple usure des freins), et en multi le serveur qui réécrit le moteur (paquet moteur
  serveur → clients seulement) [J].
- **Sortie du volant** (et changement de siège, mort, déconnexion) : remettre les valeurs vanilla.
- **Sauvegarde en solo** : la puissance est écrite dans la sauvegarde et n'est pas recalculée au chargement
  (contrairement au freinage et au bruit) [J : `BaseVehicle.save`, `updatePartStats`]. `OnSave` → remettre
  la valeur vanilla ; `OnPostSave` → réappliquer. En multi, le serveur ne sauvegarde jamais les valeurs d'un
  client.

### Serveur (et jeu en solo) : XP, bruit, usure, collisions, blessures

- **XP** : voir plus haut.
- **Bruit** : le bruit qui attire les zombies est émis **par le serveur** en multi
  (`VehicleEngine.updateWorldSounds`) [J]. Le serveur règle l'intensité sonore du moteur à la prise du volant
  et la remet à la sortie, **sans l'envoyer aux clients** (sinon il écraserait la puissance du conducteur).
  Sans risque pour la sauvegarde : le bruit est recalculé au chargement du véhicule [J].
- **Usure** : on **enveloppe** `Vehicles.Update.Brakes` et `Vehicles.LowerCondition` (fonctions Lua globales).
  Quand la fonction vanilla retire un point : bonus → on le rend avec la probabilité |%| ; malus → on en
  retire un de plus avec la probabilité %. Que le jeu appelle bien la version enveloppée reste à voir [?] :
  les scripts de véhicule nomment la fonction par une chaîne (`update = Vehicles.Update.Brakes`).
- **Collisions** : pour chaque véhicule conduit (et son attelage), relever l'état des pièces. Toute baisse
  qui ne vient pas de l'usure enveloppée est une collision : on la réduit ou l'aggrave du %, puis on
  synchronise comme le vanilla (`setCondition`, `doInventoryItemStats`, `transmitPartCondition`,
  `updatePartStats`). Couvre obstacles, zombies et animaux, en solo comme en multi.
- **Blessures** : à chaque tick où un véhicule roule, relever la santé des parties du corps de **tous ses
  occupants**. Sur `OnPlayerGetDamage` de type `CARCRASHDAMAGE` (après les blessures du jeu), comparer :
  malus → ajouter des dégâts ; bonus → rendre une part de la santé perdue et, avec une probabilité, retirer
  une plaie profonde créée par ce choc. Le % est celui du **niveau du conducteur**, pour tous les occupants.
  Le bonus est le point le plus incertain [?] : prototype, test T8.
- **Dégâts aux zombies** : faute d'événement, chaque tick, pour chaque véhicule conduit qui roule
  (≥ 5 km/h), relever la santé des zombies proches (quelques cases) ; une baisse au contact du véhicule est
  un choc ou un écrasement. Bonus → retirer en plus baisse × % (si la santé tombe à 0, tuer le zombie en
  créditant le conducteur) ; malus → rendre baisse × |%|.
  **Limite (connue et acceptée, décision du 2026-12-17)** : le jeu tue le zombie dans le même appel Java,
  avant que le mod ne voie la baisse ; un malus ne peut donc pas annuler un kill, il adoucit seulement les
  chocs auxquels le zombie survit. Le bonus, lui, peut achever un zombie qui aurait survécu. À rappeler
  dans la description Workshop. En multi, correction faite par le
  serveur ; synchronisation de la santé vers les clients à vérifier [?].

### Remorquage

Puissance, freinage, vitesse max et bruit du tracteur portent déjà tout l'attelage. Pour les collisions,
chaque véhicule attelé (`getVehicleTowing()`) est traité avec le niveau du conducteur du tracteur
(`getDriverRegardlessOfTow()`) [J : méthodes de `BaseVehicle`]. Inclus en v0.1, journal détaillé.

### Exclusion mutuelle avec les autres mods de conduite

1. `incompatible=\DrivingSkill,\B4213DrivingSkill` dans `mod.info` : le menu Mods refuse d'activer les deux
   (relation symétrique). Ne joue **ni** pour `Mods=` d'un serveur **ni** pour une sauvegarde déjà
   configurée [J : [mod-info.md](mod-info.md)].
2. **Garde au démarrage**, qui couvre ces cas :
   - un mod connu est actif (`getActivatedMods()`) ;
   - ou un autre mod actif déclare une compétence `Driving` dans son `media/perks.txt` (lu avec
     `getModFileReader(id, "media/perks.txt")`) : couvre les futurs mods similaires. `getModFileReader`
     cherche dans le dossier de version puis dans `common/`, **le même ordre que le chargeur de
     compétences** : on lit exactement le fichier que le jeu lit [J : `LuaManager$GlobalObject`, 42.23.0].
   Dans ces cas, **le nôtre se retire** : aucun effet, aucune XP, erreur détaillée dans le journal (quel mod,
   comment il a été détecté, quoi faire) et message traduit au joueur.

## Journaux de debug

- Interrupteur `debug = true` dans le fichier de configuration ; retiré ou coupé quand tout sera réglé.
- Une ligne par événement, facile à filtrer :
  `[MaxeDrivingSkill] <client|server> <DEBUG|INFO|WARN|ERROR> <événement> clé=valeur …`.
- Journalisé à chaque occurrence : démarrage (version, table, options utiles, mods détectés), prise et
  sortie du volant, réapplication (cause, ancienne et nouvelle valeur), usure (pièce, vanilla, correction),
  collision (véhicule, attelage, pièces, avant / après / corrigé), blessures (occupant, parties, avant /
  après / corrigé), XP, sauvegarde.
- Instantané chaque seconde pendant la conduite : vitesse, niveau, valeurs appliquées. Rien à chaque image.
- **Mesures automatiques** : chaque 0 → 60 km/h (temps), chaque freinage de 60 à 0 (temps et distance), la
  vitesse maximale atteinte par trajet.
- **Niveau forcé** : `forceLevel` dans la configuration impose un niveau aux effets (pas à l'XP), pour tester
  0 et 10 sans monter la compétence. Claude modifie la valeur et recopie le mod ; le joueur relance la partie.
- Fichier lu par Claude en solo : `~/.var/app/com.valvesoftware.Steam/Zomboid/console.txt`.

## Plan de travail

| Étape | Contenu | Tests |
|---|---|---|
| 🔄 1 | Squelette. 1a ✅ données (`mod.info`, `perks.txt`, `sandbox-options.txt`, traductions, licence) ; 1b ✅ `Config.lua`, `Log.lua`, `Boot.lua` (rapport de démarrage) ; 1c ✅ écrit (2026-12-18) : `server/…/Xp.lua`, `shared/…/Guard.lua`, `client/…/ConflictNotice.lua`, description de la compétence | S1 ✅ (2026-12-18) ; S2 partie « global ×2 » ✅ deux fois (1ʳᵉ version : 12 gains en ~230 s, `gained=0.5`, d'où D6 ; version vitesse / 20 à 20 % : 43 gains en ~218 s éligibles, un toutes les ~5 s, `gained` = `points` × 0,5 pour les 43, niveau 1 atteint à 75 XP) ; version finale (vitesse / 20 chaque seconde) ✅ : 117 gains, `points` = vitesse / 20 et `gained` = `points` × 0,5 pour les 117, niveau 2 atteint à 225 XP, `drive-stop` puis nouveau `drive-start` corrects, aucune erreur ; partie « Multiplicateur de conduite » **reportée** (à faire à la prochaine séance) ; S3 à faire |
| ⏳ 2 | Effets côté client : accélération, freinage, vitesse max, mesures automatiques, protection de la sauvegarde | T1, T4, T5 |
| ⏳ 3 | Effets côté serveur : bruit, usure, collisions (attelage compris), blessures, dégâts aux zombies | T6, T7, T8, T9 |
| ⏳ 4 | Tests multi (reportés, décision du 2026-12-17) | T2, T3, T4-multi, T8-multi |

## Tests en solo

Pour chaque test, renvoyer **l'heure de début et de fin** et ce que vous avez vu ; Claude lit le journal.
Le mod est recopié dans `<Zomboid>/mods/` par Claude avant chaque test.

**S1 — Chargement.** Dans le menu Mods, vérifier que « Driving Skill » apparaît ; l'activer. Créer une
**nouvelle** partie solo en réglages personnalisés. Dans la page « Personnage » (`Character`), sous
« Multiplicateur d'EXP », vérifier que « **Multiplicateur de conduite** » apparaît **après** les
multiplicateurs vanilla. Régler : « Utiliser le multiplicateur global » **coché**, « Multiplicateur global »
= **2** (sert à S2). Personnage **sans** les traits « Surdoué » ni « Lent d'esprit » (ils changent l'XP).
En jeu, ouvrir le panneau des compétences.
Attendu : « Conduite » dans **Physique**, niveau 0 ; journal : lignes `boot`, `skill`
(`parent=PhysicalCategory passive=false custom=true`), `sandbox` (`globalToggle=true globalMultiplier=2
effectiveXpMultiplier=2`) et 11 lignes `table`, aucune ligne `ERROR`.

**S2 — XP et multiplicateurs** (après l'étape 1c).
- Partie de S1 (global activé, ×2) : conduire **10 minutes réelles** au-dessus de 5 km/h, puis 2 minutes à
  l'arrêt moteur allumé, puis 2 minutes à pied. Attendu : un gain par seconde de conduite éligible, chaque
  ligne `xp-gain` avec `points` = vitesse / 20 et `gained` = points × 0,25 × 2 (exemple : 60 km/h →
  `points=3`, `gained=1.5`) ; lignes `drive` chaque seconde avec `eligible=false` à l'arrêt ; `drive-stop` en descendant ;
  **aucun** gain à l'arrêt ni à pied.
- Nouvelle partie : global **décoché**, « Multiplicateur de conduite » = **3**, même personnage sans trait
  d'apprentissage ; conduire 5 minutes. Attendu : `effectiveXpMultiplier=3`, `gained` = points × 0,25 × 3.

**S3 — Exclusion.** Claude retire temporairement `incompatible=` de la copie et active aussi le portage
`B42 Driving Skill` ; puis, deuxième essai, ajoute un faux mod de test qui déclare une compétence `Driving`.
Attendu dans les deux cas : message au joueur, aucune XP en conduisant, erreur détaillée dans le journal.
Note aussi ce que fait le jeu quand deux mods déclarent la même compétence [?].

**T1 — Accélération, freinage, vitesse max.** Même véhicule, même ligne droite plate et dégagée, temps
clair. Pour chaque niveau forcé (0, 3, 10) : 3 départs arrêtés pied au plancher jusqu'au-delà de 60 km/h,
3 freinages à fond depuis 60 km/h, puis une pointe pied au plancher sur la plus longue ligne droite.
Attendu : temps et distances mesurés automatiquement ; le rapport entre niveaux suit la table (sert à la
régler).

**T4 — Réapplication.** Niveau forcé 10, rouler en freinant fort et souvent jusqu'à une usure des freins
(le journal la signale), puis couper et relancer le moteur. Attendu : chaque fois que le jeu recalcule une
valeur, le journal montre la réapplication immédiate et la valeur cible retrouvée.

**T5 — Sauvegarde propre.** Niveau forcé 10, au volant, moteur allumé : sauvegarder et quitter vers le menu,
recharger, descendre du véhicule. Attendu dans le journal : puissance vanilla au moment de la sauvegarde
et au chargement, effet réappliqué à la reprise du volant, valeurs vanilla après la sortie.

**T6 — Bruit.** Niveaux forcés 0 puis 10 : monter, démarrer, rouler une minute, descendre. Attendu :
intensité sonore vanilla × (1 + %) pendant la conduite, vanilla après la sortie.

**T7 — Usure.** Niveaux forcés 0 puis 10, environ 10 minutes de conduite variée chacun (vitesse, virages,
freinages, un peu de hors-piste). Attendu : chaque perte vanilla et sa correction journalisées ; rapport des
pertes corrigées / vanilla proche de la table.

**T8 — Collisions et blessures.** Option « Dégâts au joueur en cas d'accident » activée. Niveaux forcés 0
puis 10 : percuter un mur vers 30 km/h ; renverser quelques zombies au-dessus de 20 km/h ; avec une
remorque, la heurter contre un obstacle en marche arrière ; rouler lentement sur un zombie à terre.
Attendu : pour chaque choc, pièces avant / après / corrigées (remorque comprise, avec le niveau du
conducteur) ; blessures du conducteur avant / après / corrigées (bonus : santé rendue) ; pour chaque zombie
touché, santé avant / après le choc / après correction, vitesse d'impact, debout ou à terre, kill.
Les autres occupants ne se testent qu'en multi.

**T9 — Retour au vanilla.** Désactiver le mod sur la même sauvegarde. Attendu : véhicules aux valeurs
vanilla, aucune erreur dans le journal.

## Tests en multi (reportés)

- **T2** : partie hébergée ; le journal du serveur (probablement `<Zomboid>/coop-console.txt`, nom relevé
  dans `CoopSlave` [?]) montre chaque seconde conducteur, niveau et vitesse.
- **T3** : anti-triche de vitesse (`AntiCheatSpeed`, option serveur `SpeedLimit`, 70 par défaut, comparée à
  la vitesse mesurée en cases par seconde) : véhicule le plus rapide, niveau forcé 10, pied au plancher ;
  chercher `speed=… > limit=` dans le journal du serveur. Si dépassement : plafonner le bonus ou documenter
  `SpeedLimit`.
- **T4-multi** : couper et relancer le moteur en roulant ; le client réapplique après la réécriture du
  moteur par le serveur.
- **T8-multi** : blessures de tous les occupants selon le niveau du conducteur ; dégâts aux zombies corrigés
  par le serveur et visibles par tous les clients.

## Points à vérifier [?]

| Point | Test |
|---|---|
| Le jeu appelle les fonctions d'usure enveloppées | T7 |
| Comportement du jeu quand deux mods déclarent la compétence `Driving` | S3 |
| Le bonus de blessures (soin après coup) est fiable | T8 |
| Cumul avec les traits *Speed Demon* / *Sunday Driver* | T1 (personnage avec et sans) |
| Journal du serveur d'une partie hébergée | T2 |
| Unité de la vitesse d'impact sur un zombie ; repérage fiable des chocs par la santé des zombies proches | T8 |
| Traitement serveur de `VehicleHitZombiePacket` et synchronisation de la santé corrigée | T8-multi |

## Idées pour plus tard

- **Subtilités de l'XP** (D2, 2026-12-17) : bonus d'XP quand on frôle un obstacle sans le toucher, malus
  (ou perte) lors d'un accident.
- **XP pour un zombie tué en conduisant** : `OnZombieDead` (déclenché à toute mort de zombie [J]) quand le
  tueur est conducteur d'un véhicule.
