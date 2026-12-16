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

### Règles de TIS et niveaux de permission

**Modding Policy de TIS** (<https://projectzomboid.com/blog/modding-policy/>, « Last Updated: 04/10/2022 ») ;
HTTP 403 pour les outils : texte lu le 2026-12-15 dans une copie de la page faite par le mainteneur. Points utiles :
- §3.1 : l'auteur possède son mod (« You own mods that you create ») ; §3.2 : il accorde à TIS une licence large,
  **pas aux autres joueurs** ; citation reprise des règles de Valve : seul l'auteur peut autoriser l'usage de son
  travail (« They and they alone can give you permission to use their work »).
- §1.1.2 : reprendre des assets ou du code d'un autre mod exige sa permission.
- **§4.1 : « Modification of other users' workshop submissions is allowed under personal use, but you are NOT
  allowed to submit work that is not your own, without permission of the mod owner. »** → modifier pour soi :
  toléré par TIS ; publier : jamais sans permission.
- §7.1.3 : un pack de mods **privé** (usage personnel, non téléchargeable) n'a pas besoin de permission ; dès qu'il
  est accessible au public, ou en « Unlisted » (§7.1.2), il en faut une pour chaque mod. Une **collection** Workshop
  est l'alternative conseillée (§7.1.1).
- §8 (mods abandonnés ou cassés) : prévenir la modération Steam de PZ, avoir tout tenté pour joindre l'auteur,
  **respecter ses consignes** s'il a interdit la reprise ou le ré-upload, lui laisser tout le crédit.

**Niveaux de permission du forum TIS** (topic 2530 « Mod Permissions », lien cité par damnlib ; HTTP 403 :
connu seulement par les extraits des résultats de recherche, 2026-12-15, [C]). Ils s'adressent aux autres modders, pas à TIS :
- **On Lockdown** (`p=36479`) : « This mod cannot be modified by anyone else, for anything else, at all, ever. Even
  if the user disappears… »
- **Ask for permission** (`p=36478`) : extension seulement avec l'accord exprès de l'auteur ; sans réponse, traiter
  le mod comme « On Lockdown ».
- **Credit Where It's Due** : niveau **par défaut** d'un mod sans permission déclarée : extensible par tous, avec
  crédit dans les fichiers du mod. [?] Ce défaut du forum n'est pas repris par la Modding Policy (§3, §4.1) ni par
  le droit d'auteur : on garde notre règle « sans licence = idées seulement ».
