# Driving Skill (Afterworlds) et son portage 42.13 (MV75) — étude conjointe

Deux mods tiers qui ajoutent une compétence **Conduite** (perk `Driving`). Le second est un portage du
premier. Copies d'étude dans `mods/DrivingSkill/`, hors git. **Aucune licence trouvée** : idées
seulement, ne rien copier ([third-party-mods.md](third-party-mods.md)). Étude du 2026-12-17, jeu
**42.23.0**.

Méthode : lecture de tous les fichiers texte des deux mods, `diff -r` entre les deux, vérification des
API et du comportement du jeu dans `media/` et dans le jar (`../tools/pzclass.py`, bytecode). **Rien n'a
été testé en jeu.** Les points [O] viennent de la lecture du code des mods.

## Identité

| Point | Driving Skill [B42] | B42 Driving Skill (portage) |
|---|---|---|
| Workshop | 3407791878, mis à jour le 2025-01-17 | 3645465273, mis à jour le 2026-08-06 |
| `id=` | `DrivingSkill` | `B4213DrivingSkill` |
| Auteur | Afterworlds | « Afterworlds. Ported to B42.13 by MV75 » |
| `versionMin` | `42.0.0` | `42.13` |
| Dossiers | `common/` (`mod.info`, textures) + `42/` | racine (`mod.info`, poster, icône) + `42/` (tout, `mod.info` en double) |
| Taille | 142 Ko (dont 108 Ko de poster) | 395 Ko (le poster de 173 Ko est en double) |
| Licence | aucune (ni fichier, ni en-tête) | aucune ; chaque fichier commence par « All code credit to Afterworlds » ; autorisation du portage inconnue [?] |

Le portage reprend le Lua **à l'identique** (seul le commentaire de crédit est ajouté). Il change :
traits et métier passés en scripts + `registries.lua`, `ItemType = base:literature`, traductions en JSON
(les `.txt` restent à côté), défauts d'XP relevés, un magazine de départ pour le métier, la description
du métier.

## Fonctionnalités

| Fonction | Comment | Driving Skill | Portage |
|---|---|---|---|
| Perk `Driving` (catégorie `Vehicles`) | `media/perks.txt`, lu par `zombie.characters.skills.CustomPerks` [J] ; seuils 50 → 6 000 XP par niveau, 22 850 au total | oui | oui |
| Gain d'XP en conduisant | `EveryOneMinute` : si `player:isDriving()`, tirage `ZombRand(XPgainChance × invMultiplier) == 0` puis `AddXP(Driving, XPRate)` | oui | oui, défauts 30 / 8 / texte d'XP affiché (au lieu de 25 / 2 / masqué) |
| Bonus du véhicule selon le niveau | à l'entrée dans le véhicule et chaque minute de jeu : vitesse max +0 à +30 %, freinage +0 à +40 %, bruit moteur +0 à +30 % | oui | oui |
| Réduction des dégâts de collision | sur `OnPlayerGetDamage("CARCRASHDAMAGE")` : compare l'état des pièces à un instantané, rend 0 à 50 % des points perdus | oui | oui |
| 5 livres de compétence | items `DrivingSkill.BookDriving1..5` (niveaux 1-2 … 9-10), table `SkillBook["Driving"]` (multiplicateurs ×3 à ×16, comme le vanilla) | oui | oui |
| Livres dans le monde | `ProceduralDistributions` : 9 listes (librairies, garages, bibliothèques, poste, tenue de mécanicien…) ; les 9 listes existent en 42.23 [J] | oui | oui |
| Trait `Driver` (+1 Conduite, coût 2) | `TraitFactory.addTrait` (API supprimée) | **cassé** (voir plus bas) | `character_trait_definition` [J : même format que le vanilla] |
| Métier `cabdriver` (Mécanique 2, Conduite 2) | — | **commenté** (texture et traductions inutilisées) | `character_profession_definition`, coût +2 (rapporte 2 points) + magazine `Base.MechanicMag1` au départ |
| Réglages sandbox | 48 options (11 niveaux × 4 bonus + 3 d'XP + `MultiplierConfig.Driving`) | oui | oui |

### Ce qui marche réellement en 42.23

| Point | Driving Skill | Portage |
|---|---|---|
| Traductions | **aucune** : seuls les `.json` sont lus depuis 42.15 ([translations.md](translations.md)) → nom du perk, options sandbox, trait : clés brutes à l'écran | `IG_UI.json`, `Sandbox.json`, `UI.json` présents ; **pas d'`ItemName.json`** → noms des livres pris dans `DisplayName` (lu par `Item.DoParam` [J]) |
| Livres lisibles | **non** [J] : `Type = Literature` n'est plus un paramètre connu de `Item.DoParam` en 42.23 (seul `ItemType` l'est) ; il part en avertissement + `defaultModData` → les livres n'ont pas le type littérature. Effet exact en jeu [?] | oui (`ItemType = base:literature`) |
| Trait | **erreur Lua au démarrage** : `TraitFactory` et `ProfessionFactory` n'existent plus dans le jar 42.23 [J] | oui |
| `MultiplierConfig.Driving` | déclaré : **obligatoire** pour un perk de mod [J] — si « multiplicateur global » est décoché, `IsoGameCharacter$XP.AddXP` lit `getOptionByName("MultiplierConfig.<perk>")` **sans tester `nil`** → exception à chaque gain d'XP si l'option manque | idem |

**Conclusion : en 42.23, seul le portage est utilisable.** Le mod d'origine garde le gain d'XP et les bonus
de véhicule, mais sans aucun texte traduit, sans trait et avec des livres probablement inutilisables.

## Bugs (communs aux deux, le Lua est identique)

Par gravité décroissante.

1. **Le moteur du véhicule est réécrit de façon permanente** [J]. `UpdateCar` appelle
   `setEngineFeature(qualité, round(bruit_script × bonus), getScript():getEngineForce())`. Le vanilla
   (`server/Vehicles/Vehicles.lua`, `Create.Engine`) calcule la puissance `force_script × max(0,6 ;
   qualité × 1,6 / 100)` et le bruit `bruit_script × ZombieAttractionMultiplier`. Le mod **efface** donc
   le malus de qualité (jusqu'à +67 % de puissance pour un moteur médiocre) et le multiplicateur sandbox
   d'attraction des zombies. `BaseVehicle.save` écrit qualité, bruit et puissance [J]. Le bruit (et le
   freinage) sont recalculés par `updatePartStats`, appelé par `createPhysics` au chargement du véhicule
   [J] ; la **puissance**, elle, ne l'est pas : elle reste dans la sauvegarde, même après désinstallation
   du mod. En multi, le serveur renvoie qualité, bruit et puissance au client à chaque changement d'état
   du moteur (`VehicleUpdatePacket` → champ `network.fields.vehicle.VehicleEngine` → `setEngineFeature`)
   [J] : la valeur posée par le client est écrasée.
2. **Le bonus de « bruit » augmente le bruit** [O]. Le multiplicateur vaut `1 + x %` (comme pour la vitesse
   et le freinage), alors que l'infobulle annonce une **réduction** du bruit. Un conducteur de niveau 10
   fait 30 % de bruit en plus. En multi, sans effet sur les zombies : le bruit qui les attire est émis par
   `VehicleEngine.updateWorldSounds`, appelé seulement côté serveur (`VehicleEngine.update` sort si
   `GameClient.client`) [J].
3. **La force de freinage d'origine est mal lue** [O + J]. `originalBrakingForce = vehicle:getEngineQuality()`
   au lieu de `getBrakingForce()`. Les deux sont sur la même échelle (60-95 dans les scripts vanilla), d'où
   un bug discret : le freinage dépend de la qualité du moteur, tirée au hasard. Si le moteur est absent à la
   première entrée, `getEngineQuality()` rend 0 [J], la valeur 0 est mémorisée dans le `modData` du véhicule,
   et le freinage vaut **0 pour toujours**, même après pose d'un moteur.
4. **Valeurs « d'origine » figées** [O]. `originalMaxSpeed` et `originalBrakingForce` ne sont lues qu'une
   fois par véhicule puis gardées dans son `modData` : elles ne suivent plus aucun changement ultérieur.
5. **Le passager impose son niveau** [O]. `OnEnterVehicle` appelle `UpdateCar` quel que soit le siège :
   un passager applique son propre niveau au véhicule jusqu'à la minute suivante.
6. **Réduction de dégâts : solo seulement** [J]. En multijoueur, `BaseVehicle.crash` côté client envoie la
   collision au serveur, et `damagePlayers` (qui déclenche `OnPlayerGetDamage("CARCRASHDAMAGE")`) s'arrête
   d'emblée si `GameClient.client`. Le code du mod, entièrement dans `lua/client/`, ne voit donc jamais
   l'événement. En solo, il faut aussi l'option sandbox `PlayerDamageFromCrash` (sinon `damagePlayers` sort
   aussi) ; l'ordre est bon (`addDamageFront/Rear` avant `damagePlayers`). Même s'il voyait l'événement,
   `part:setCondition` côté client ne serait pas autorité : le vanilla passe par
   `sendClientCommand('vehicle', 'setPartCondition')` (`client/Vehicles/ISUI/ISVehicleMechanics.lua`,
   traité dans `server/Vehicles/VehicleCommands.lua`) [J].
7. **Gain d'XP lié à la vitesse du jeu** [J]. `getInvMultiplier()` = `1 / getMultiplier()`, multiplicateur
   *par image* (dépend du FPS verrouillé, du sommeil, de l'avance rapide). Il servait sans doute à compenser
   un appel à chaque image (la fonction s'appelle encore `OnPlayerUpdate`) ; dans un événement par minute
   de jeu, il fausse la probabilité. `XPgainChance = 0` (minimum autorisé) donne `ZombRand(0)` [?].
8. **Magazine de départ donné à chaque chargement** (portage) [O + J]. `StartingItems.lua` utilise
   `OnCreatePlayer`, qui se déclenche à chaque création de l'objet joueur, donc aussi au chargement d'une
   partie (le vanilla y crée ses interfaces : `ISSearchManager.createUI`, `ISPlayerData`). Un chauffeur de
   taxi reçoit un magazine de plus à chaque session. En multi, ajout côté client non autorité [?]. Le test
   du métier marche : `CharacterProfession:getName()` rend le chemin sans espace de noms (`cabdriver`) [J].
9. **Clés de traduction des livres fausses** [O]. `ItemName_EN.txt` utilise
   `ItemName_DrivingSkill.DrivingSkill_BookDriving1` (item réel `DrivingSkill.BookDriving1`, et le format
   42.23 est `"Module.Item"` dans `ItemName.json`, ex. `"Base.BookMechanic1"`) et contient des guillemets
   non échappés. Sans effet aujourd'hui (fichier `.txt` ignoré), mais à ne pas reprendre.
10. **Joueur 1 seulement** [O]. `EveryOneMinute` lit `getPlayer()` : rien pour l'écran partagé, et pas de
    garde si le joueur est `nil` [?].

## Qualité du code

- **Globales** : `Driving` (nom très générique), `DrivingModVersion`, `DS_OnCreatePlayer`, `addSkillBooks`.
  Les deux mods définissent les mêmes globales, le même perk et le même module d'items.
- **Les deux mods peuvent être activés ensemble** (ids différents) : perk défini deux fois, deux boucles
  d'XP (XP doublée), livres ajoutés deux fois aux distributions. À ne jamais faire.
- Code mort : `local function round` déclarée **après** son usage (le code appelle donc le `round` global de
  `shared/env.lua`, qui existe [J]) ; `DrivingSkill_InitializeXPMultiplier.lua` vide ; `DriveXpTicks` et
  `DrivingModVersion` (« resets the player data » : rien ne remet à zéro) ; variables `playerData` inutilisées ;
  métier commenté (mod 1) ; `StartingItems.lua.bak`, traductions `.txt` à côté des `.json`, `mod.info` et
  poster en double (portage).
- Instantané d'état des pièces rangé dans le `modData` **du joueur** (indexé par numéro de pièce), donc
  sauvegardé avec lui ; il n'a de sens que pendant la conduite.
- `vehicle:update()` appelé à la main chaque minute : c'est la mise à jour par image du véhicule ; inutile
  (les setters écrivent juste un champ [J]) et risque une double mise à jour [?].
- Description « Passive Skill » alors que `passive = false` ; infobulle « In Pct » pour `XPgainChance` alors
  que c'est un « 1 chance sur N ».
- Le commentaire géant dans `DrivingProfessions.txt` (portage) documente bien un vrai problème de 42.13
  (`GrantedTraits` instables en création de personnage), à retenir [O, non vérifié].

## Performance

Négligeable : tout tourne une fois par **minute de jeu** (2,5 s réelles avec des journées d'une heure) et à
l'entrée dans un véhicule ; une boucle sur une trentaine de pièces. Rien sur `OnTick`/`OnPlayerUpdate`.
Coût persistant minime : deux champs dans le `modData` de chaque véhicule conduit.

## Équilibre

- Vitesse +30 % au niveau 10 est un gros bonus (le mod modifie `maxSpeed`, plafond du véhicule).
- Progression, défauts du mod 1 : 60 / 25 ≈ 2,4 tirages par heure de jeu × 2 XP. Défauts du portage :
  2 tirages × 8 XP. Le multiplicateur que le jeu applique ensuite (l'infobulle du mod dit « 1 = 0,25 XP »)
  n'est pas vérifié [?] ; avec ×0,25, le niveau 1 demande ~42 h de conduite (mod 1) ou ~12 h (portage), le
  niveau 10 des milliers d'heures : les livres sont indispensables.
- `isDriving()` exige un véhicule qui roule (`!isStopped()`) [J] : pas d'XP à l'arrêt moteur tournant.
- Métier `cabdriver` : coût **+2** (il rapporte des points, comme `burgerflipper`) pour Mécanique 2 +
  Conduite 2 + un magazine ; le vanilla fait payer Mécanique (`mechanics` : −4 pour Mécanique 4). Généreux.

## Compatibilité

- Tout mod qui règle lui-même le moteur, la vitesse max ou le freinage est écrasé chaque minute.
  Parmi nos copies locales, seul W900 appelle `setEngineFeature` (`MSW_Common_Commands.lua`, restauration
  d'un véhicule depuis un instantané, qui recopie aussi tout le `modData` du véhicule, y compris les valeurs
  « d'origine » de Driving Skill). Aucun conflit avec Vehicle Snap (impulsions, pas de setters).
- Serveur dédié : le serveur doit avoir le mod (perk, items, sandbox), mais toute la logique est client.

## Idées à retenir pour un mod à nous

- Perk de mod : `perks.txt` + `MultiplierConfig.<perk>` obligatoire (sinon exception dans `AddXP`).
- Ne jamais réécrire `setEngineFeature` avec les valeurs du script : partir des valeurs actuelles, ou mieux,
  ne pas toucher aux données sauvegardées du véhicule et appliquer un effet temporaire.
- Effet lié au conducteur : l'appliquer **à l'entrée côté conducteur** et le **retirer à la sortie**
  (aujourd'hui, le véhicule garde le bonus du dernier conducteur, et le bruit reste dans la sauvegarde).
- Logique de dégâts : côté serveur (`OnClientCommand` ou hook serveur), pas dans `lua/client/`.
- Objets de départ : `OnNewGame` (ou un drapeau dans le `modData` du joueur), pas `OnCreatePlayer`.
- Traductions en `.json` uniquement, clés `"Module.Item"` pour les objets ; `ItemType = base:literature`.
