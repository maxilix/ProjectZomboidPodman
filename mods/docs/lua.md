# Lua

Références externes : [PZwiki — Lua event](https://pzwiki.net/wiki/Lua_event),
[LuaDocs non officielles](https://demiurgequantified.github.io/ProjectZomboidLuaDocs/md_Events.html).
Marques et version de référence : [README.md](README.md).

## Dossiers et ordre de chargement

| Dossier | Chargé sur | Usage |
|---|---|---|
| `media/lua/shared/` | client **et** serveur | code commun, traductions |
| `media/lua/client/` | client seulement | UI, options joueur, tout ce qui agit pour un joueur local |
| `media/lua/server/` | serveur (et solo) | logique de monde, distributions |

- **Ordre** : `shared` → `client` → `server` [C]. Sur un client, les fichiers `lua/server/` ne sont pas
  encore chargés à `OnGameBoot` [C, doc des événements].
- `require "Dossier/Fichier"` (chemin relatif à `lua/<côté>/`, sans `.lua`) garantit qu'un fichier est
  chargé avant celui qui l'appelle [J : usage vanilla, ex. `require "OptionScreens/GameOption"`].
- Un mod qui doit tourner sur un serveur dédié ne doit pas dépendre de code `lua/client/`
  ([workshop.md](workshop.md)).

## Événements utiles

| Événement | Paramètres | Remarques |
|---|---|---|
| `OnPlayerUpdate` | `player` | à chaque mise à jour **de chaque joueur**, y compris distants en multi : filtrer `player:isLocalPlayer()` [J, usage Vehicle Snap] |
| `OnGameStart` | — | entrée dans une partie ; l'écran d'options est reconstruit à ce moment [J] |
| `OnMainMenuEnter` | — | menu principal ; construction de l'écran d'options [J : `MainScreen.lua`] |
| `OnInitGlobalModData` | — | données globales du mod [O] |

Inscription : `Events.OnPlayerUpdate.Add(fonction)`.

## Ce que Lua peut appeler

- Seules les classes Java **exposées** au Lua (référencées par `zombie/Lua/LuaManager$Exposer`) ont des
  méthodes appelables. Un objet d'une classe non exposée peut être obtenu, mais tout appel de méthode
  échoue : `attempted index: … of non-table: <classe>` [J, erreur en jeu avec `CarController`].
- Vérifier avant d'écrire le code : `../tools/pzclass.py exposed <classe>` et
  `../tools/pzclass.py methods <classe>` ([game-sources.md](game-sources.md)).
- Classes vérifiées : [java-api.md](java-api.md).

## Écran partagé et multijoueur

- Jusqu'à 4 joueurs locaux (écran partagé) : `player:getPlayerNum()` donne 0 à 3 ; garder l'état d'un mod
  **par joueur local** [J, usage Vehicle Snap].
- Les options d'un mod (`ModOptions.ini`) sont **communes à tous les joueurs locaux** d'un même PC
  ([mod-options.md](mod-options.md)).
- `vehicle:addImpulse` appelé par le client du conducteur fonctionne en multi, sans code serveur
  [O : No more wiggly Vehicle, constaté par le mainteneur].
