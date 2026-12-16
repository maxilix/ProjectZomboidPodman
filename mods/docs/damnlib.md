# damnlib (that DAMN Library) et damnlibGlass — étude

Bibliothèques des mods de véhicules **KI5** (collection 2490220997, [third-party-mods.md](third-party-mods.md)).
Copies d'étude dans `mods/KI5/damnlib/` et `mods/KI5/damnlibGlass/`, hors git. Étude du 2026-12-15, jeu
**42.23.0**. Comparaison avec tsarslib : [tsarslib.md](tsarslib.md).

Méthode : la même que pour [tsarslib.md](tsarslib.md) (empreintes par dossier de version, comptage, fonctions
vanilla redéfinies, lecture des fichiers cités). Rien n'a été testé en jeu : les points [O] viennent de la
lecture du code.

## Identité

| Point | damnlib | damnlibGlass |
|---|---|---|
| `id=` | `damnlib` | `damnlibGlass` (`require=\damnlib`) |
| Nom | that DAMN Library | that DAMN Glass |
| Version (dossier lu en 42.23) | `0.9899b` (`42.20/mod.info`) | `0.90b` |
| Auteur | `author=KI5/bikinihorst` | idem |
| Workshop | 3171167894 (en-tête des fichiers Lua) | [?] |
| Utilisée par | **92 mods** de la collection KI5 (`require=\damnlib`) ; pas par W900 | — |
| Licence | **tous droits réservés, explicitement** : commentaire en tête (l. 1-7) de 27 des 33 fichiers de `42.20/media/lua/` (aussi dans `42.0/`, `42.13/`, `42.17/` et la racine B41 ; aucun dans `common/`, qui n'a pas de Lua) : « No permission is given for redistribution, repacking or modifying this or other files contained within the named workshop item… », mod déclaré « On Lockdown » (politique de modding TIS) ; exemple : `42.20/media/lua/client/Hooks/DAMN_VehicleMenu.lua` [O]. Le texte vise tout le mod, y compris les 6 fichiers sans en-tête (distributions, icônes, `DAMN_DepthSortingBase.lua`). Pas de fichier de licence ni de mention dans `mod.info` | même en-tête dans 1 fichier Lua sur 2 (`server/Fixes/DAMN_PartSorting.lua`), qui ne nomme que damnlib |

Conséquence : idées seulement ; rien ne doit être publié ni redistribué. La Modding Policy de TIS tolère la
modification **pour usage personnel** (§4.1, [game-sources.md](game-sources.md#règles-de-tis-et-niveaux-de-permission)),
mais l'auteur dit l'inverse (« regardless of visibility ») : une variante personnelle de damnlib irait contre sa
volonté déclarée. À éviter sans son accord, contrairement à W900, simplement sans licence.

## Ce que le jeu charge

| Dossier | Contenu | Lu en 42.23 ? |
|---|---|---|
| `common/` | **assets seulement**, aucun Lua : 831 fichiers, 22 Mo (textures, modèles, animations, interface, shaders) | oui |
| `42.0/`, `42.13/`, `42.17/` | Lua + scripts, **copie complète** par version (≈ 4 000–4 500 lignes chacune) ; leurs `mod.info` disent « deprecated and not receiving updates anymore » | non |
| `42.20/` | Lua (34 fichiers, 4 550 lignes) + scripts + `registries.lua` | oui |
| racine (`mod.info`, `media/`) | version **B41** (21 Mo : assets proches de `common/`, ancien Lua) | non [?] |

- Chargé en 42.23 : **938 fichiers, ≈ 4 500 lignes de Lua, ≈ 22 Mo d'assets** (433 textures, 53 modèles,
  15 animations, 247 images d'interface).
- Un seul fichier est présent à la fois dans `common/` et `42.20/` : **le partage est net** (`common/` = assets,
  dossier de version = code et scripts), à l'inverse de tsarslib.
- Coût : chaque version du jeu ajoute une copie complète du code (≈ 0,8 Mo) ; la racine B41 pèse 21 Mo pour
  rien en B42.

## À quoi elle sert

Lignes comptées par fichier dans `42.20/media/lua/`, classés d'après leur nom (classement approximatif).

| Bloc | Lua (≈ lignes) | Rôle |
|---|---|---|
| Infrastructure | 1 300 | espace de noms `DAMN`, aides (`DAMN_Helpers.lua`), commandes client → serveur (`that_damn_lib`), migration des anciennes données (`DAMN_BackCompat.lua`), accès aux coffres (galerie, râtelier), menu radial extensible, attelage des semi-remorques |
| Pièces et blindage | 1 200 | pièces des véhicules générées depuis une configuration (`DAMN.Parts:processConfigV…`), blindage (`DAMN.Armor`), infobulle de l'écran mécanique, ajout de skins aux scripts (`DAMN.ScriptTools`) |
| damnCraft | 1 000 | artisanat des pièces de véhicules : schémas, démontage, réparation, objets propres (`scripts/damnCraft/`) |
| Apparitions et butin | 600 | véhicules à des coordonnées fixes (`DAMN.Spawns:add`), contenu des boîtes à gants et des coffres |
| Animations et affichage | 400 | animations d'entrée par siège (`DAMN.EnterAnimations`), synchronisation des portes animées, tri de profondeur des véhicules décapotables |

Scripts : pièces communes à plusieurs véhicules (pneus, pare-buffles, galeries, familles Chevy C/K, Ford
F-series, CUCV…), modèles de pièces `airBrake`, gonflage centralisé des pneus (`CTIsystem`), pneus anti-crevaison
(`runFlat`), objets militaires (`USMIL`).

**Comment les 92 mods s'en servent** (nombre d'appels dans tous les Lua de la collection) :
`DAMN.Armor:setPartCondition` 4 734, `DAMN.Armor:add` 1 601, `DAMN.EnterAnimations:registerVehicleScript` 1 408,
`DAMN.MechOverlay:addParts` 455, `DAMN.Spawns:add` 318, `DAMN.Parts:processConfigV…` 304,
`DAMN.VehicleMenu:registerConditionalSlice` 25, `DAMN.SemiAttachmentHelper:registerVehicleScript` 6.
damnlib est une **bibliothèque d'API** : les véhicules s'y enregistrent au lieu de patcher le jeu eux-mêmes.

## Qualité

**Code propre et bien conçu** [O] :
- une seule globale, `DAMN`, avec des sous-tables par sujet (`DAMN.Armor`, `DAMN.Spawns`…) ;
- 155 fonctions d'API, dont les principales ont un exemple d'usage en commentaire ;
- seulement **3 fonctions vanilla redéfinies**, toutes en emballage (original gardé puis appelé) et **limitées
  aux véhicules gérés** par damnlib (`DAMN:vehicleIsManaged`) : `ISVehicleMenu.showRadialMenu`,
  `ISVehicleTrailerUtils.getTowableVehicleNear`, `ISEnterVehicle.start`. Dans ce dernier, le code vanilla
  recopié est encadré par `-- original code from …ISEnterVehicle.lua start / end` : on voit tout de suite ce qui
  change ;
- journalisation par interrupteurs (`DAMN["commandsDebug"]`, `["spawnerDebug"]`…), aucun `print` actif,
  aucun `TODO`, 247 lignes commentées seulement (≈ 5 %), tout en anglais ;
- dossiers `Hooks/`, `Kludges/`, `Fixes/` : les contournements sont nommés comme tels.

**Défauts** [O] :
- **Le serveur fait confiance au client.** Les commandes `that_damn_lib` n'ont aucun contrôle (ni distance, ni
  droits, ni coût) : un client modifié peut faire **créer n'importe quel objet en n'importe quelle quantité**
  (`addItemsToPlayerInventory`, `server/Commands/DAMN_Items.lua`, seulement noté dans un fichier
  `that_damn_item_spawn.log`), **installer n'importe quelle pièce** sur n'importe quel véhicule
  (`silentPartInstall`), **remettre à neuf** toutes ses pièces (`updatePartConditions`) ou écrire ses données
  (`setPartModData`, `setVehicleData`). C'est le modèle des mods d'avant B42 (la logique reste côté client, le
  serveur exécute) ; tsarslib 3.34 a justement corrigé ce point chez lui. **Important pour un serveur dédié
  public** (projet PZP) : avec des mods KI5, un tricheur peut s'en servir. [?] non testé.
- Fuite d'une globale : `vehicle = getVehicleById(…)` sans `local` (`server/DAMN_Server.lua` l. 26).
- Le tri d'affichage modifie l'altitude réelle du joueur à chaque frame (voir damnlibGlass) : astuce fragile.

Les **mods de véhicules** KI5 eux-mêmes sont moins soignés que la bibliothèque. Par exemple,
`87fordB700/42.20/media/lua/client/87fordBF700_client.lua` ajoute un `OnPlayerUpdate` qui ignore ses arguments,
appelle `getPlayer()` (joueur 0 seulement en écran partagé) et cherche le véhicule par `string.find` sur son nom.

## damnlibGlass

Module optionnel (2 fichiers, 344 lignes, 6 shaders) qui rend **transparentes les vitres** des véhicules gérés
par damnlib (« Requires a game restart »).
- `client/Fixes/DAMN_DepthSorting.lua` : tant que le joueur est assis dans un véhicule géré, son **altitude `Z`
  est relevée** d'un décalage propre à chaque véhicule (table de 271 véhicules, 0,15 par défaut, cas particulier
  en dur pour `Base.69miniMrB` siège 4) à chaque mise à jour du joueur, puis rétablie à chaque tick par
  `DAMN.DepthSorting.RestoreFloorZ`. C'est une astuce de tri d'affichage, que damnlib applique déjà aux
  décapotables (`client/Fixes/DAMN_DepthSortingBase.lua`). [?] effet en multijoueur (position synchronisée ?).
- `server/Fixes/DAMN_PartSorting.lua` : emballe `ISInstallVehiclePart:complete` pour **tous** les véhicules,
  pas seulement ceux de KI5 : à chaque pièce installée, chaque vitre du véhicule est retirée puis remise, avec un
  `print` par vitre.
- Style différent de damnlib (pas de `;`, `print` actifs, pas de restriction aux véhicules gérés) : sans doute un
  autre contributeur. Qualité nettement en dessous de damnlib.

## damnlib et tsarslib

| Critère | damnlib | tsarslib |
|---|---|---|
| Organisation des dossiers | nette : `common/` = assets, version = code | mélangée : code et assets dans `common/` **et** les versions, ≈ 17 400 lignes jamais lues |
| Lua chargé (42.23) | ≈ 4 500 lignes | ≈ 14 400 lignes |
| Conception | API d'enregistrement, une globale | modèles de pièces et fonctions globales, nombreuses globales |
| Patchs du vanilla | 3, emballés, limités à ses véhicules | 28, surtout emballés, quelques remplacements |
| Lisibilité | bonne, anglais, debug par interrupteurs | faible pour l'ancien code (bruit, russe), bonne pour 3.33–3.34 |
| Sécurité multijoueur | **aucun contrôle serveur** | contrôles ajoutés en 3.34 pour 4 commandes |
| Maintenance | auteur d'origine, versions régulières | ré-upload anonyme, temporaire |
| Licence | interdiction explicite (« On Lockdown ») | aucune |

## Pertinence pour nous

- Pour **apprendre** : damnlib est le meilleur modèle étudié pour l'organisation d'une bibliothèque B42
  (partage `common/`/version, espace de noms unique, emballage limité aux véhicules gérés, API
  d'enregistrement). Idées seulement.
- Pour **PZP** (serveur dédié) : la confiance aveugle envers le client est à documenter pour quiconque héberge des
  mods KI5 en public.
- Pour W900 : aucun lien direct (W900 ne dépend pas de damnlib) ; seule la conversion des pneus KI5
  (`shared/rSemiTruck_KI5_TireConvert.lua`) touche aux objets KI5.
