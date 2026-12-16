# `mod.info`

Référence externe : [PZwiki — Mod.info](https://pzwiki.net/wiki/Mod.info). Marques et version de
référence : [README.md](README.md). Emplacement du fichier : [mod-structure.md](mod-structure.md).

Format : une clé par ligne, `clé=valeur`, sans espaces autour de `=`. Clés reconnues par le parseur
(`zombie/gameStates/ChooseGameInfo.class`) [J] :

| Clé | Rôle | Remarques |
|---|---|---|
| `id=` | identifiant unique du mod | règles ci-dessous ; **c'est lui qu'on met dans `Mods=` côté serveur** |
| `name=` | nom affiché | traduisible : [translations.md](translations.md) |
| `description=` | texte affiché | traduisible : [translations.md](translations.md) |
| `poster=` | image affichée dans le menu Mods | peut être répétée (liste `posters`) ; 512×512 dans le modèle [T] et chez damnlib, KI5trailers [O] ; repli vers `common/` |
| `icon=` | icône de la liste des mods | ex. `icon=icon.png` ; repli vers `common/` ; absente → icône de la catégorie [J] ; détails ci-dessous |
| `author=` | auteur | |
| `modversion=` | version du mod (texte libre) | |
| `category=` | catégorie : filtre de la liste des mods **et** icône par défaut | `map` → `Item_Map`, `vehicle` → `Item_CarTire` (pneu), `features` → `Item_ElectronicsScrap`, `modpack` → `Item_SewingBox`, vide → aucune [J : `ModSelectorModel.lua` l. 5-10 et 73] |
| `url=` | lien | |
| `require=` | dépendances, séparées par `,` | B42 : `require=\damnlib` (antislash, F9 de `../../CLAUDE.md`) [O][C] |
| `incompatible=` | mods incompatibles, séparés par `,` | antislash facultatif (retiré à la lecture) [J : `ChooseGameInfo.readModInfoAux`, 42.23.0, bytecode] ; **contrôlé seulement par le menu Mods** : relation symétrique, un mod incompatible avec un mod actif ne peut pas être activé, infobulle « Incompatible avec : » [J : `client/OptionScreens/ModSelector/ModSelectorModel.lua`, `refreshMods`, `forceActivateMods`] ; aucun code Java n'appelle `getIncompatible()` (recherche dans le jar 42.23.0) → **pas de contrôle** pour une liste imposée par le serveur (`Mods=` du `.ini`) ni pour une partie chargée [J] |
| `loadModAfter=` / `loadModBefore=` | ordre de chargement | [?] effet exact sur le tri |
| `versionMin=` / `versionMax=` | bornes de version du jeu | format `42.13.0` ou `42.13` ; message `invalid versionMin:` si mal formé [J] |
| `pack=` | pack de textures | `pack= line requires a file name` ; option `type=` [J] |
| `tiledef=` | définitions de tuiles (cartes) | `tiledef=<nom> <numéro>`, numéro borné [J] |

## Règles de l'`id`

Messages du jeu [J] :
- seulement `A-Z`, `a-z`, `0-9` et les séparateurs `_` `.` `-` ;
- commence par une lettre ou un chiffre ;
- pas deux séparateurs consécutifs ;
- sinon le jeu avertit « broken modid … this mod cannot use mod storage ».

Notre convention : `id` en `PascalCase` ou `camelCase` sans séparateur, identique au nom du dossier.

## Icône et poster

- **Icône** : affichée **redimensionnée** à la hauteur d'un bouton dans la liste des mods (`ModListBox`,
  dépend de la police) et à 28 px dans l'ordre de chargement (`ModOrderListBox`) [J] → une image de
  64×64 reste nette. Les mods tiers utilisent 32×32 [O].
- **Poster** : 512×512, fond transparent possible (damnlib) ou illustration avec titre (KI5trailers) [O].
- Les deux sont cherchés dans le dossier de version puis dans `common/` [J] : voir
  [mod-structure.md](mod-structure.md#repli-vers-common).
