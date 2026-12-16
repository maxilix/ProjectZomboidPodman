# Structure d'un mod B42

Référence externe : [PZwiki — Mod structure](https://pzwiki.net/wiki/Mod_structure). Marques et version
de référence : [README.md](README.md).

## Arborescence

```
<id>/                       # dossier du mod (nom = id conseillé)
├── mod.info                # facultatif : ancienne disposition B41 à la racine [O]
├── media/                  # facultatif : contenu B41 [O]
├── common/                 # contenu partagé par toutes les versions B42 [J][O]
│   ├── icon.png            # images communes, trouvées par repli (ci-dessous)
│   └── media/…
├── 42.0/                   # dossier de version : mod.info + contenu propre à >= 42.0 [J][O]
│   ├── mod.info
│   └── media/…
└── 42.13/                  # autre dossier de version, utilisé à partir de 42.13 [O]
    └── …
```

## Dossier de version et `common/`

- Le jeu lit **un dossier de version** (le « meilleur » pour la version du jeu) **plus `common/`** [J] :
  `ZomboidFileSystem.getModVersionDirName` (variables `gameVersion`, `bestVersion`, `versionDirName`),
  `ChooseGameInfo$Mod` (`commonDir`, `versionDir`). Règle déduite : le dossier de version le plus élevé
  qui reste **≤ version du jeu** [O : damnlib a `42.0/`, `42.13/`, `42.17/`, `42.20/` avec un
  `versionMin` égal au nom du dossier] — **[?]** règle exacte de comparaison non lue dans le bytecode.
- Nom du dossier de version : format `X.Y` comme `42.0` [O]. Les versions sont analysées par la regex
  `([0-9]+)\.([0-9]+)(?:\.([0-9]+))?(suffixe)?` de `GameVersion` [J] → **préférer `42.0/` à `42/`**
  ([?] `42/` seul est cité par des guides [C], non vérifié en 42.22).
- Fichiers à la racine du mod (`mod.info`, `media/`, `preview.png`) dans damnlib/KI5trailers : ancienne
  disposition B41 conservée pour la compatibilité [O][C].
- Fusion `common/` + version : en cas de fichier présent aux deux endroits, lequel gagne ? **[?]** Le jeu le
  signale dans `console.txt` : `mod "tsarslib" overrides media/lua/client/commontemplates/isui/iscommonmenu.lua`
  (fichier présent dans `common/` et `42.23/` de tsarslib) [J : 42.23.0] — probablement le dossier de version.
- **Même chemin dans deux mods** : un seul fichier est gardé, le journal l'annonce (`mod "<id>" overrides
  <chemin>`) ; vu avec W900 qui remplace `lua/shared/TsarSpawnList.lua` et
  `mapszones/Muldraugh, KY/tsarzones.lua` de tsarslib, chargé avant lui [J : `console.txt`, 42.23.0] —
  **[?]** le mod chargé en dernier gagne (déduit, non lu dans le code). Les traductions `.json` font exception :
  le `Translator` lit chaque mod séparément et fusionne les clés [J : `Translator.tryFillMapFromMods`]. Ne jamais
  nommer un fichier comme celui d'une dépendance sans le vouloir.

## Repli vers `common/`

`mod.info`, `poster=` et `icon=` : le fichier est cherché d'abord dans le dossier de version, **puis dans
`common/`** s'il n'existe pas [J : `ChooseGameInfo.readModInfoAux`, 42.22.2, bytecode : `getVersionDir()`
\+ nom, si `!exists()` alors `getCommonDir()` + nom ; à revoir avec
`../tools/pzclass.py disasm zombie.gameStates.ChooseGameInfo readModInfoAux`]. Une image commune à toutes
les versions va donc dans `common/` (exemples : le poster de No more wiggly Vehicle, l'icône et le poster
de Vehicle Snap).

Lus dans **les deux** dossiers (version **et** `common/`) [J] : `sandbox-options.txt`
(`zombie/sandbox/CustomSandboxOptions` : `getVersionDir`, `getCommonDir`) et les traductions
(`zombie/core/Translator` : `%s/media/lua/shared/Translate/%s/%s.json` sur les deux dossiers).

## Contenu de `media/`

Disposition calquée sur `<jeu>/media/` : un fichier du mod au même chemin relatif complète ou remplace le
vanilla ([C] ; [?] règles exactes de remplacement en B42).

| Chemin | Contenu | Page |
|---|---|---|
| `media/lua/shared/` | Lua chargé côté client **et** serveur | [lua.md](lua.md) |
| `media/lua/client/` | Lua client (UI, menus contextuels) | [lua.md](lua.md) |
| `media/lua/server/` | Lua serveur (logique, distributions) | [lua.md](lua.md) |
| `media/lua/shared/Translate/<LANG>/*.json` | traductions | [translations.md](translations.md) |
| `media/scripts/` | scripts de données : `item`, `craftRecipe`, véhicules, entités… | [scripts.md](scripts.md) |
| `media/registries.lua` | enregistrement d'identifiants (ex. tags d'objets), chemin lu par le jeu [J] | [scripts.md](scripts.md) |
| `media/sandbox-options.txt` | options sandbox du mod [O] | [sandbox-options.md](sandbox-options.md) |
| `media/maps/<carte>/` | cartes : `map.info`, `spawnpoints.lua`, `thumb.png` [T] | — |
| `media/textures/`, `models_X/`, `anims_X/`, `AnimSets/`, `sound/`, `ui/`, `clothing/` | assets [O] | — |
