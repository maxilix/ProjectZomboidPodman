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

## Écrire des fichiers

- **Depuis 42.23 : `getModStorage()`** rend un objet `zombie.Lua.ModStorage` propre au mod appelant, avec
  `writer(nom)`, `appender(nom)`, `reader(nom)`, `dataOutput`, `dataInput`, `exists`, `delete`, `list` [J :
  `../tools/pzclass.py methods zombie.Lua.ModStorage`, 42.23.0].
- Le mod est déduit de la **pile d'appels** (« No calling mod found in stack ») ; `getModStorage("<id>")`
  refuse un mod qui n'est pas sur la pile (« … may not use the storage of mod %s, which is not on the call
  stack ») [J : chaînes du bytecode].
- Extensions **refusées** (« Forbidden storage file name ») : `exe com bat cmd msi scr pif lnk reg dll ps1 vbs
  vbe js jse wsf wsh jar sh command app dylib so` [J : chaînes du bytecode, liste peut-être incomplète]. Un
  `.txt`, `.json` ou `.ini` passe.
- Dossier : `Zomboid/mod_storage/<id du mod en minuscules>/` [O : PZ Pulse] ; on y voit déjà `damnlib/` et
  `tsarslib/` (en Flatpak : `~/.var/app/com.valvesoftware.Steam/Zomboid/mod_storage/`) [J].
- `getFileWriter` existe toujours, mais renvoie vers `writer(name) or appender(name)` [J : chaînes du
  bytecode] ; d'après PZ Pulse, son écriture est redirigée vers `mod_storage/` en 42.23 [O]. Avant 42.23,
  `getFileWriter` écrivait sous `Zomboid/Lua/` et n'acceptait que `ini cfg txt log` [O, non vérifiable avec
  42.23].
- Pour qu'un mod fonctionne aussi avant 42.23 : tester `type(getModStorage) == "function"` plutôt que le
  numéro de version [O : PZ Pulse, [PZ_Pulse.md](PZ_Pulse.md)].

## Écran partagé et multijoueur

- Jusqu'à 4 joueurs locaux (écran partagé) : `player:getPlayerNum()` donne 0 à 3 ; garder l'état d'un mod
  **par joueur local** [J, usage Vehicle Snap].
- Les options d'un mod (`ModOptions.ini`) sont **communes à tous les joueurs locaux** d'un même PC
  ([mod-options.md](mod-options.md)).
- `vehicle:addImpulse` appelé par le client du conducteur fonctionne en multi, sans code serveur
  [O : No more wiggly Vehicle, constaté par le mainteneur].
