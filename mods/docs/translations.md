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
- **Seuls les `.json` sont lus** : le `Translator` ne cherche que `%s/media/lua/shared/Translate/%s/%s.json`,
  aucun chemin `.txt` dans la classe [J : `zombie.core.Translator`, 42.23.0, bytecode]. Les anciens fichiers
  B41 `<Domaine>_<LANG>.txt` encore livrés par des mods (W900, tsarslib) sont donc **ignorés**.
- **Repli vers la langue par défaut** : `forLanguageStack` empile la langue du joueur, sa langue de base
  (`Language.base()`, ex. `ES_MX` → `ES`), puis la langue par défaut (`getDefaultLanguage()`), et les charge
  dans l'ordre inverse : la langue du joueur écrase l'anglais clé par clé [J : `zombie.core.Translator`,
  42.23.0, bytecode] — **[?]** que la langue par défaut soit bien `EN` (`Languages.getDefaultLanguage`, non lu).
  Une clé absente partout (y compris en `EN`) s'affiche telle quelle (nom de la clé) [C].
- Conséquence : toute clé doit exister en **`EN`** ; une autre langue peut être incomplète.

### Langue de test STREW

Le jeu livre une pseudo-langue **`STREW`** (`language_name` : « Strewberrie ») : 44 fichiers, les mêmes
domaines que `EN`, où chaque mot est remplacé par « Strewberrie » (les mots courts comme `the`, `a`, et la
ponctuation restent) [J : `<jeu>/media/lua/shared/Translate/STREW/`, 42.23.0]. Elle sert à repérer les textes
**qui ne passent pas par la traduction** : tout ce qui reste lisible en anglais est écrit en dur. Le mod PZ
Pulse fournit sa propre traduction STREW pour cette raison [O]. **[?]** si elle est choisissable dans les
options du jeu sans mode debug (rien de particulier vu dans `zombie.core.Translator`).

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
