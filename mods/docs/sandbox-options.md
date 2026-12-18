# Options serveur (`sandbox-options.txt`)

Marques et version de référence : [README.md](README.md). Quand choisir une option serveur plutôt
qu'une option joueur : [mod-options.md](mod-options.md#choisir--option-joueur-ou-option-serveur).

Fichier `media/sandbox-options.txt`, lu dans le dossier de version **et** dans `common/` [J] :

```
VERSION = 1,

option MonMod.MonOption = {
    type = boolean, default = true, page = MonMod, translation = MonMod_MonOption,
}
```

- Types reconnus [J] (`CustomSandboxOptions.parseOption`) : `boolean`, `double`, `integer` (avec `min`,
  `max`, `default`), `enum` (`numValues`, `valueTranslation`), `string`.
- `VERSION` obligatoire (sinon `invalid or missing VERSION`) ; l'id ne doit pas contenir `=` [J].
- Traductions dans `Translate/<LANG>/Sandbox.json` : `Sandbox_<page>` (titre de la page),
  `Sandbox_<translation>`, `Sandbox_<translation>_tooltip` [J : convention vanilla ; O : damnlib].
- Lecture en Lua : `SandboxVars.MonMod.MonOption` (même motif que le vanilla, ex.
  `SandboxVars.Map.AllowMiniMap` dans `ISMiniMap.lua`) [J]. [?] envoi au client en multi : supposé (le
  vanilla lit `SandboxVars` côté client), à vérifier sur un vrai serveur.
- **Page** : l'écran des réglages ajoute une option de mod à la **page vanilla** dont le nom (ou le titre)
  est égal à son `page =`, à la fin de ses réglages ; sinon il crée une page à part, titrée
  `Sandbox_<page>` [J : `client/OptionScreens/ServerSettingsScreen.lua`, fin du fichier, 42.23.0]. Exemple :
  `page = Character` place l'option après les multiplicateurs d'XP vanilla (Driving Skill,
  [MaxeDrivingSkill.md](MaxeDrivingSkill.md)). Noms des pages vanilla : `name = "…"` de `SettingsTable`
  dans le même fichier (`Zombie`, `Loot`, `WorldOptions`, `NatureOptions`, `Meta`, `Character`, `Vehicle`,
  `Animal`…).
- En solo, une partie en cours se règle par le menu Debug → « Sandbox Settings »
  (`ISServerSandboxOptionsUI`) [J].
