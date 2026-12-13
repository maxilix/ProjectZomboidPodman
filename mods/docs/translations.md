# Translations

Références externes : [PZ-API-Docs — Translations](https://pz-wiki-modding.github.io/PZ-API-Docs/),
[traductions officielles](https://github.com/TheIndieStone/ProjectZomboidTranslations). Marques et
version de référence : [README.md](README.md).

## Fichiers

- Chemin : `media/lua/shared/Translate/<LANG>/<Domaine>.json`, lu dans le dossier de version **et** dans
  `common/` (`zombie/core/Translator` : `%s/media/lua/shared/Translate/%s/%s.json`) [J].
- **JSON depuis 42.15** [C], `.json` partout en 42.22 [J] : objet plat `"Clé": "Texte"`.
- Un fichier par domaine, comme le vanilla : `UI.json`, `ContextMenu.json`, `IG_UI.json`, `ItemName.json`,
  `Recipes.json`, `Sandbox.json`… [J]. Le vanilla a aussi `language.json` (`version`, `language_name`) [J].
- Codes de langue : noms des dossiers de `<jeu>/media/lua/shared/Translate/` (`EN`, `FR`, `DE`, `PTBR`…) [J].
- Encodage : **UTF-8 sans BOM**, accents écrits tels quels (comme `Translate/FR/` du vanilla) [J].
- [?] Repli quand une clé manque dans la langue du joueur (vers `EN` ?) : non vérifié. En attendant, toute
  clé d'une langue doit exister dans les autres.

## Nom et description du mod

`Translate/<LANG>/Mod.json` avec les clés `name` et `description` [O : No more wiggly Vehicle] ; le
`Translator` a bien `setName`/`setDescription` pour les mods [J] — [?] nom de fichier exact non lu dans le
bytecode, mais l'affichage est constaté en jeu avec Vehicle Snap.

## Texte enrichi

Les textes affichés par un panneau enrichi (`ISRichTextPanel`, infobulles `ISToolTip`) acceptent la balise
` <LINE> ` (saut de ligne) [J : traductions vanilla, ex. `UI_mainscreen_TutorialControllerWarn`].

## Réutiliser une clé du jeu

`getText("<clé vanilla>")` rend le texte du jeu déjà traduit dans la langue du joueur (exemple :
`UI_Radio_IncreaseStepSize`, l'astuce de Maj des curseurs) [J]. Reprendre aussi le **vocabulaire** du jeu
dans chaque langue (FR : « régulateur de vitesse », « volant » ; le jeu **vouvoie**) [J].
