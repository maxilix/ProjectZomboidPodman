# Lire le jeu installé

Le jeu installé est la référence la plus fiable ([README.md](README.md#niveaux-de-confiance)). Cette page
dit comment le lire et comment citer ce qu'on y trouve.

## Fichiers `media/`

`<jeu>/media/` contient le Lua, les scripts et les traductions vanilla en clair. Chercher un exemple
vanilla avant d'écrire du code (`grep -rn "<motif>" <jeu>/media/lua/`), et citer le fichier (et la ligne)
dans la doc : [J : `client/OptionScreens/MainOptions.lua` ~l. 3722].

## Classes Java du jar

Aucun JDK (`javap`) sur la machine, seulement des JRE : utiliser [`../tools/pzclass.py`](../tools/README.md).

- `pzclass.py methods <classe>` : méthodes **définies** par la classe. Ne pas se fier à `strings` sur un
  `.class` : il liste aussi les méthodes que la classe **appelle**.
- `pzclass.py exposed <classe>` : la classe est-elle exposée au Lua ? Une méthode publique d'une classe non
  exposée reste inutilisable ([lua.md](lua.md#ce-que-lua-peut-appeler)).
- `pzclass.py disasm <classe> [méthode]` : bytecode, avec appels, champs et chaînes résolus. Suffit pour
  suivre une logique simple (exemple : la résolution de `icon=`, [mod-structure.md](mod-structure.md)).
- Pour un coup d'œil rapide aux constantes et noms de variables :
  `unzip -p <jeu>/projectzomboid.jar zombie/<Classe>.class | strings`.

Citer le résultat avec la classe, la méthode et la version : [J : `ChooseGameInfo.readModInfoAux`, 42.22.2].

## Vérifier un point [?]

1. Chercher dans `media/` (exemple vanilla), sinon dans le jar.
2. Sinon, tester en jeu (mode debug : `-debug` dans les options de lancement Steam [C]) et noter ce qui
   est observé.
3. Mettre à jour la page concernée : marque, version du jeu, méthode.

## Vérifier la licence d'un mod tiers

- Fichiers du mod (`LICENSE`, `README`), description Workshop, dépôt de l'auteur.
- La page Workshop renvoie souvent HTTP 429 aux outils ; l'API publique sans clé marche :
  `curl -X POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/ --data-urlencode itemcount=1 --data-urlencode 'publishedfileids[0]=<id>'`
  (titre, créateur, dates, description, `banned`).
- Sans licence : tous droits réservés → idées seulement ([third-party-mods.md](third-party-mods.md)).
