# Options joueur (`PZAPI.ModOptions`)

Marques et version de référence : [README.md](README.md). Options serveur :
[sandbox-options.md](sandbox-options.md).

## Choisir : option joueur ou option serveur

Une **règle de jeu** (équilibre, interaction avec un trait, plafond) va dans la **sandbox** (fixée par le
créateur du monde en solo, par l'admin en multi). Une **préférence de ressenti** va dans les options
joueur. Une option joueur qui limite le joueur lui-même n'a pas de sens comme règle (exemple : « désactiver
pour Sunday Driver » côté client dans No more wiggly Vehicle).

## API

API vanilla `<jeu>/media/lua/client/PZAPI/ModOptions.lua` [J], affichée dans l'onglet **Options → Mods**
(présent seulement si au moins un mod déclare des options).

- `local o = PZAPI.ModOptions:create("<id>", "<titre>")`, puis `o:addTickBox(id, nom, défaut, infobulle)`,
  `o:addSlider(id, nom, min, max, pas, défaut, infobulle)`, `o:addComboBox(id, nom, infobulle)` +
  `:addItem(texte, sélectionné)`, `addTextEntry`, `addMultipleTickBox`, `addKeyBind`, `addColorPicker`,
  `addButton`, `addTitle`, `addDescription`, `addSeparator`. Chaque `add…` **renvoie l'option**.
- Noms, éléments de liste et descriptions peuvent être des **clés de traduction** : l'écran les traduit
  ([translations.md](translations.md)).
- `o:getOption(id):getValue()` (ou `option:getValue()` sur l'objet gardé) ; une liste renvoie
  **l'indice** choisi, pas le texte.
- `o.apply = fonction` : appelée quand le joueur clique **Appliquer** (`MainOptions.lua` ~l. 3722) [J].
- Sauvegarde : `<Zomboid>/Lua/ModOptions.ini`, une ligne `type|<id du mod>|<id option>|valeur` [J], une
  seule fois par PC (commune aux joueurs d'un écran partagé). `<Zomboid>` = `~/Zomboid`, ou
  `~/.var/app/com.valvesoftware.Steam/Zomboid` avec Steam flatpak. Une ligne d'option inconnue est recopiée
  telle quelle à la sauvegarde (`OtherOptions`) [J].
- Les bornes d'un curseur sont fixées à la création (menu principal, avant de connaître la sandbox du
  monde) : un plafond venant de la sandbox s'applique au moment de l'utilisation, pas dans le curseur.

## Cycle de vie de l'écran

[J : `PZAPI/ModOptions.lua`, `OptionScreens/MainOptions.lua`, `OptionScreens/GameOption.lua`,
`OptionScreens/MainScreen.lua`]

- L'écran est construit sur `OnMainMenuEnter` et de nouveau sur `OnGameStart`, juste après
  `ModOptions:load()` (lecture de `ModOptions.ini`). `option.element` (le widget) n'existe qu'à partir de là.
- `MainOptions:toUI()` est appelé à **chaque ouverture** de l'écran : il remet les valeurs sauvegardées
  (un clic sans Appliquer est perdu) **sans appeler `onChange`**. Pour un état qui dépend d'une valeur
  (grisage, infobulles), envelopper `toUI` : garder la fonction d'origine, l'appeler, puis faire le reste
  (exemple : Vehicle Snap, `common/media/lua/client/VehicleSnap/Options.lua`).
- `option.onChange = function(self, valeur)` est appelée **au clic**, avant Appliquer
  (case → `GameOption.onChangeTickBox` → `option:onChange(selected)`).

## Griser une option

`option:setEnabled(bool)` grise ou dégrise le widget (et garde l'état pour sa création) [J].

## Changer la valeur affichée

Sans toucher à la valeur sauvegardée, agir sur `option.element` :
- curseur : `element:setCurrentValue(v)` met aussi à jour l'étiquette et signale un changement à
  appliquer, mais **ne fait rien si le curseur est grisé** (`ISSliderPanel:setCurrentValue` commence par
  `if self.disabled then return end`) → donner la valeur **avant** de griser ;
- liste : `element.selected = i`.

`option:setValue(v)` change en plus la valeur gardée en mémoire (pas annulée si on quitte sans Appliquer).

## Infobulles

[J : `MainOptions:addModOptionsPanel`, `ISUIRadio/ISSliderPanel.lua`, `ISUI/ISComboBox.lua`,
`ISUI/ISToolTip.lua`]

L'API accepte `_tooltip` partout, mais l'écran ne l'applique **qu'aux cases, champs texte, boutons et
couleurs** ; pour un curseur ou une liste, il est ignoré. Les widgets savent pourtant en montrer une, à
poser soi-même sur `option.element` une fois l'écran construit (depuis l'enveloppe de `toUI`) :

- **curseur** (`ISSliderPanel`) : `element.toolTipText`, affiché au survol des **flèches ◀ ▶** seulement.
  Les curseurs du jeu y montrent `UI_Radio_IncreaseStepSize` (« Hold "Shift" key to increase step
  size. ») : le garder sur une deuxième ligne. Texte enrichi : ` <LINE> ` accepté. Le chiffre affiché à
  côté (`element.label`, un `ISLabel`) accepte aussi `.tooltip` ;
- **liste** (`ISComboBox`) : `element:setToolTipMap({ [texte affiché du choix] = infobulle,
  defaultTooltip = … })`, affichée au survol de la liste **fermée**, pour le choix sélectionné. La clé est
  le texte **traduit**. La liste ouverte (`ISComboBoxPopup`) n'en montre pas.

## Descriptions

`addDescription(clé)` est affichée par un `ISRichTextPanel` (`MainOptions:addDescription`) : retour à la
ligne automatique, balise ` <LINE> ` pour forcer un saut de ligne [J]. Elle s'affiche à l'endroit où elle
est ajoutée dans le menu.
