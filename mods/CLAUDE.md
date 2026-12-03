# CLAUDE.md — mods/ (création de mods Project Zomboid B42)

Ce fichier guide Claude Code (et tout contributeur) pour le travail sur les **mods** dans `mods/`.
Les règles générales du dépôt (`../CLAUDE.md` : langue, explication de chaque ligne, outils Edit/Write,
conventions bash/Python) s'appliquent aussi ici.

---

## 1. Rôle du dossier et politique git

| Chemin | Contenu | Suivi par git ? |
|---|---|---|
| `mods/CLAUDE.md` | ce guide | **Oui** |
| `mods/docs/` | notes et documentation de modding (les nôtres) | **Oui** |
| `mods/tools/` | outils internes de construction de mods (scripts, validateurs, packaging) | **Oui** |
| `mods/<id>/` | un mod : le nôtre en cours de travail **ou** une copie locale d'un mod tiers pour étude | **Non** (`.gitignore`) |

- Pour l'instant **tous les dossiers de mods sont exclus** de git (`/mods/*` dans `../.gitignore`, avec
  des exceptions pour `CLAUDE.md`, `docs/` et `tools/`). Un mod à nous qui devra être versionné sera
  ajouté explicitement plus tard (décision mainteneur).
- Mods tiers présents pour étude : `damnlib` et `KI5trailers` (KI5/bikinihorst). **Pas de licence libre
  connue → idées seulement**, ne jamais copier leur code ni leurs assets dans un de nos mods, ne jamais
  les commiter ni les redistribuer (même règle que `../CLAUDE.md` §8).

---

## 2. Sources et niveaux de confiance

| Marque | Signification |
|---|---|
| **[J]** | lu dans le **jeu installé** (code `projectzomboid.jar` ou fichiers `media/`) — version ci-dessous |
| **[T]** | **modèle officiel TIS** livré avec le jeu : `<jeu>/Workshop/ModTemplate/` |
| **[O]** | observé dans un mod tiers réel (`damnlib`, `KI5trailers`) |
| **[C]** | documentation communautaire (wiki, guides, GitHub) |
| **[?]** | à vérifier avant de s'appuyer dessus |

**Version de référence** (relevée le 2026-12-03) : client **42.22.2**, branche Steam `pre-release`,
buildid `27032869`, JRE Zulu 25. Jeu installé sur l'hôte (Steam flatpak) :
`~/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/ProjectZomboid/projectzomboid/`
(noté `<jeu>` ci-dessous). Si la version change, revérifier les points [J].

**La référence la plus fiable est le jeu lui-même** : les fichiers vanilla de `<jeu>/media/` (scripts,
Lua, traductions) montrent la syntaxe en vigueur pour la version installée. Les guides en ligne datent
souvent de B41 ou des premières 42.x.

Doc officielle TIS (non lisible par les outils automatiques : HTTP 403, à ouvrir dans un navigateur) :
- JavaDoc officielle de l'API Java : <https://projectzomboid.com/modding/> — [?] build documenté.
- Forum modding TIS : <https://theindiestone.com/forums/index.php?/forum/53-modding/>.
- PZwiki (communautaire, reconnu) : <https://pzwiki.net/wiki/Mod_structure>, <https://pzwiki.net/wiki/Mod.info>.

Doc communautaire lisible :
- Événements Lua : <https://demiurgequantified.github.io/ProjectZomboidLuaDocs/md_Events.html>
  (ancien dépôt PZEventDoc archivé le 2026-11-27, suite sur <https://codeberg.org/albion/pz-event-doc>).
- JavaDoc communautaire : <https://demiurgequantified.github.io/ProjectZomboidJavaDocs/> — [?] build.
- Typages Lua (EmmyLua) pour l'éditeur : <https://github.com/asledgehammer/Umbrella>.
- Traductions officielles : <https://github.com/TheIndieStone/ProjectZomboidTranslations>.

---

## 3. Structure d'un mod B42

```
<id>/                       # dossier du mod (nom = id conseillé)
├── mod.info                # facultatif : ancienne disposition B41 à la racine [O]
├── media/                  # facultatif : contenu B41 [O]
├── common/                 # contenu partagé par toutes les versions B42 [J][O]
│   └── media/…
├── 42.0/                   # dossier de version : mod.info + contenu propre à >= 42.0 [J][O]
│   ├── mod.info
│   ├── poster.png
│   ├── icon.png
│   └── media/…
└── 42.13/                  # autre dossier de version, utilisé à partir de 42.13 [O]
    └── …
```

- Le jeu lit **un dossier de version** (le « meilleur » pour la version du jeu) **plus `common/`** [J] :
  `ZomboidFileSystem.getModVersionDirName` (variables `gameVersion`, `bestVersion`, `versionDirName`),
  `ChooseGameInfo$Mod` (`commonDir`, `versionDir`). Règle déduite : le dossier de version le plus élevé
  qui reste **≤ version du jeu** [O : damnlib a `42.0/`, `42.13/`, `42.17/`, `42.20/` avec un `versionMin`
  égal au nom du dossier] — **[?]** règle exacte de comparaison non lue dans le bytecode.
- `mod.info` se trouve dans le dossier de version (`42.x/mod.info`) [O]. [?] cas où il n'est que dans
  `common/` (F10 de `../CLAUDE.md`).
- Nom du dossier de version : format `X.Y` comme `42.0` [O]. Les versions sont analysées par la regex
  `([0-9]+)\.([0-9]+)(?:\.([0-9]+))?(suffixe)?` de `GameVersion` [J] → **préférer `42.0/` à `42/`**
  ([?] `42/` seul est cité par des guides [C], non vérifié en 42.22).
- Fichiers à la racine du mod (`mod.info`, `media/`, `preview.png`) dans damnlib/KI5trailers : ancienne
  disposition B41 conservée pour la compatibilité [O][C].
- Fusion `common/` + version : en cas de fichier présent aux deux endroits, lequel gagne ? **[?]**

---

## 4. `mod.info`

Format : une clé par ligne, `clé=valeur`, sans espaces autour de `=`. Clés reconnues par le parseur
(`zombie/gameStates/ChooseGameInfo.class`) [J] :

| Clé | Rôle | Remarques |
|---|---|---|
| `id=` | identifiant unique du mod | voir règles ci-dessous ; **c'est lui qu'on met dans `Mods=` côté serveur** |
| `name=` | nom affiché | |
| `description=` | texte affiché | |
| `poster=` | image affichée dans le menu Mods | peut être répétée (liste `posters`) ; 512×512 dans le modèle [T] |
| `icon=` | icône | |
| `author=` | auteur | |
| `modversion=` | version du mod (texte libre) | |
| `category=` | catégorie | ex. `vehicle` [O] |
| `url=` | lien | |
| `require=` | dépendances, séparées par `,` | B42 : `require=\damnlib` (antislash, F9) [O][C] |
| `incompatible=` | mods incompatibles, séparés par `,` | |
| `loadModAfter=` / `loadModBefore=` | ordre de chargement | [?] effet exact sur le tri |
| `versionMin=` / `versionMax=` | bornes de version du jeu | format `42.13.0` ou `42.13` ; message `invalid versionMin:` si mal formé [J] |
| `pack=` | pack de textures | `pack= line requires a file name` ; option `type=` [J] |
| `tiledef=` | définitions de tuiles (cartes) | `tiledef=<nom> <numéro>`, numéro borné [J] |

**Règles de l'`id`** (messages du jeu) [J] :
- seulement `A-Z`, `a-z`, `0-9` et les séparateurs `_` `.` `-` ;
- commence par une lettre ou un chiffre ;
- pas deux séparateurs consécutifs ;
- sinon le jeu avertit « broken modid … this mod cannot use mod storage ».

Notre convention : `id` en `PascalCase` ou `camelCase` sans séparateur, identique au nom du dossier.

---

## 5. Contenu de `media/`

Disposition calquée sur `<jeu>/media/` : un fichier du mod au même chemin relatif complète ou remplace
le vanilla ([C] ; [?] règles exactes de remplacement en B42).

| Chemin | Contenu |
|---|---|
| `media/lua/shared/` | Lua chargé côté client **et** serveur |
| `media/lua/client/` | Lua client (UI, menus contextuels) |
| `media/lua/server/` | Lua serveur (logique, distributions) |
| `media/lua/shared/Translate/<LANG>/*.json` | traductions — **JSON depuis 42.15** [C], `.json` partout en 42.22 [J] |
| `media/scripts/` | scripts de données : `item`, `craftRecipe`, véhicules, entités… |
| `media/registries.lua` | enregistrement d'identifiants (ex. tags d'objets) — chemin lu par le jeu [J] |
| `media/sandbox-options.txt` | options sandbox du mod [O] |
| `media/maps/<carte>/` | cartes : `map.info`, `spawnpoints.lua`, `thumb.png` [T] |
| `media/textures/`, `models_X/`, `anims_X/`, `AnimSets/`, `sound/`, `ui/`, `clothing/` | assets [O] |

Points B42 utiles :
- **Ordre Lua** : `shared` → `client` → `server` [C]. Sur un client, les fichiers `lua/server/` ne sont pas
  encore chargés à `OnGameBoot` [C, doc des événements].
- **Traductions** : objet JSON plat `"Clé": "Texte"` ; un fichier par domaine (`ContextMenu.json`,
  `IG_UI.json`, `ItemName.json`, `Recipes.json`, `Sandbox.json`…) [J]. Le vanilla a aussi
  `language.json` (`version`, `language_name`) [J].
- **Recettes** : bloc `craftRecipe <Nom> { time, timedAction, category, inputs { … }, outputs { … } }` [J]
  (exemples : `<jeu>/media/scripts/generated/entities/…/craftRecipes/`). L'ancien `recipe` B41 n'est
  plus la référence.
- **Tags d'objets avec espace de noms** : `tags[base:dullknife]` côté vanilla [J] ; un mod enregistre les
  siens dans `media/registries.lua` avec `ItemTag.register("<id>:<tag>")` [O : damnlib 42.20].

---

## 6. Emplacements, Workshop et serveur

- Mods locaux (client) : `~/Zomboid/mods/<id>/` ; dossiers Workshop à publier : `~/Zomboid/Workshop/` [C].
- Ordre de recherche des dossiers de mods : `workshop,steam,mods` (`modFoldersOrder`) [J] ;
  [?] lequel gagne si un même `id` existe à deux endroits.
- Disposition d'un item Workshop [T] :
  ```
  <Nom>/
  ├── workshop.txt          # version=1, title=, description= (une ligne par ligne de texte), tags=, visibility=
  ├── preview.png           # 256×256
  └── Contents/mods/<id>/   # le mod (structure §3)
  ```
  Après la première publication, le jeu ajoute l'identifiant Workshop dans `workshop.txt` [C][?].
- Côté serveur PZP (voir `../CLAUDE.md`) : `WorkshopItems=` (IDs numériques Workshop) et
  `Mods=\<id>;\<autre>` (antislash, F9) ; le serveur ne télécharge les mods qu'au démarrage (F11) ;
  un mod qui doit tourner sur le serveur ne doit pas dépendre de code `lua/client/`.

---

## 7. Comment travailler ici (consignes pour Claude Code)

- **Expliquer chaque ligne** de code écrite (Lua, scripts, outils), comme à la racine.
- Avant d'affirmer un comportement du jeu : vérifier dans `<jeu>/media/` ou le jar et citer le chemin ;
  sinon marquer [?] (commentaire `-- UNVERIFIED:` en Lua, `# UNVERIFIED:` ailleurs).
- Pour lire le jar sans le décompresser sur disque :
  `unzip -p <jeu>/projectzomboid.jar zombie/<Classe>.class | strings` (constantes et noms de variables).
- Code, commentaires, clés de traduction et identifiants en **anglais** ; traductions `EN` obligatoires,
  `FR` souhaitée.
- Outils de `mods/tools/` : mêmes conventions que `../container/` (bash `set -Eeuo pipefail` + shellcheck,
  Python stdlib typé + ruff/pytest), écriture atomique, testés dans l'image d'outils (`make lint`/`make test`).
- Ne jamais modifier les mods tiers d'étude ; travailler sur une copie dans un dossier à nous.
- Mettre à jour ce fichier quand un point [?] est tranché (avec la version du jeu et la méthode).
