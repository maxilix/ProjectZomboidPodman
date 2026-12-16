# Vehicle Snap et No more wiggly Vehicle — analyse comparée

Comparaison de notre mod **Vehicle Snap** ([VehicleSnap.md](VehicleSnap.md), `mods/VehicleSnap/`, v0.1.0) et de
**No more wiggly Vehicle** de STHuman (`id=drivestraight`, Workshop 3523472206, copie d'étude
`mods/No more wiggly Vehicle/`, sans licence : idées seulement, [third-party-mods.md](third-party-mods.md)).
Étude du 2026-12-15, jeu **42.23.0** : lecture complète des deux codes, vérification dans le jar (`tools/pzclass.py`)
et dans `<jeu>/media/lua/`. Les comportements en jeu viennent de [VehicleSnap.md](VehicleSnap.md) (essais du
mainteneur) ; le reste est de la lecture de code.

## En bref

Les deux mods font la même chose avec **la même physique** : une impulsion latérale proportionnelle à l'écart
d'angle, appliquée côté client par le conducteur. Vehicle Snap a repris ce modèle (idée, code réécrit) et l'a
étendu : délai après un coup de volant, poussée plafonnée, 16 directions dont les routes obliques, plus d'options,
infobulles, français. Wiggly est plus court et plus simple, mais il a quelques limites réelles (clavier seulement,
reste B41, angle fixe).

## Fiche d'identité

| | No more wiggly Vehicle | Vehicle Snap |
|---|---|---|
| Auteur | STHuman | Maxe |
| Licence | aucune | MIT (code, textes) + CC BY-SA 3.0 (images), `CREDITS.txt` |
| Lua chargé en B42 | 2 fichiers, 146 lignes (`direction.lua` 97, `Options.lua` 49) | 2 fichiers, 259 lignes (`Snap.lua` 142, `Options.lua` 117) |
| Langues | EN, KO | EN, FR (le FR fait foi) |
| Commentaires | quelques-uns, en coréen | à chaque bloc, en anglais, avec le *pourquoi* ; hypothèses marquées `UNVERIFIED:` |
| Globales | `drivestraight` (réglages + cache du trait) | `VehicleSnap` (une fonction) |
| Fonctions vanilla redéfinies | aucune | 1, emballée : `MainOptions:toUI` (infobulles, grisage) |
| Code serveur, réseau | aucun | aucun |

## Structure du mod

| | No more wiggly Vehicle | Vehicle Snap |
|---|---|---|
| Dossiers | racine B41 (`mod.info`, `media/`, `poster.png`) + `42.0/` (code B42) + `common/` (poster seul) | `42.22/` (`mod.info` seul) + `common/` (tout le reste) |
| Code en double | oui : `media/` (B41) et `42.0/media/` diffèrent seulement par l'appel du trait Sunday Driver (`player:HasTrait`, API B41) | non |
| `mod.info` B42 | pas de `versionMin`, pas d'`icon=` ; **trois lignes `description=`** ([?] sans doute seule la dernière compte ; le `Mod.json` traduit fournit de toute façon la description) | `versionMin=42.22`, `icon=`, `poster=`, `modversion`, `category` |
| `mod.info` racine | `require=modoptions` (mod Mod Options de B41) | — |

Wiggly garde la disposition B41 pour rester compatible ; en B42 seuls `42.0/` et `common/` sont lus
([mod-structure.md](mod-structure.md)). Vehicle Snap est B42 seul, rangé selon notre règle (`common/` + un
dossier de version minimal).

## La physique, commune aux deux

Formule identique :
`impulsion = force × masse × écart (degrés) × getGameTime():getMultiplier()`,
vecteur `(0, 0, impulsion)` appliqué à `(2, 0, 0)` par `vehicle:addImpulse` : une poussée sur le côté, à 2 m du
centre, qui fait tourner le véhicule autour de son axe vertical. Cap calculé par `atan2(x, -z)` du vecteur avant ;
écart signé par `(cible − cap + 180) % 360 − 180`. Correcteur **purement proportionnel, sans amortissement** :
seuls les pneus freinent la rotation, une grande force fait osciller (constaté en jeu, essais 3 et 4 de
[VehicleSnap.md](VehicleSnap.md)).

**Indépendant du nombre d'images par seconde** [J] : `GameTime.getMultiplier()` = `multiplier × fpsMultiplier ×
multiplierBias × perObjectMultiplier × slomo × 0,8` (et × avance rapide en multi), et
`getRealworldSecondsSinceLastUpdate()` = `fpsMultiplier / 30` → `fpsMultiplier` = durée de la frame × 30
(`pzclass.py disasm zombie.GameTime getMultiplier`, `getRealworldSecondsSinceLastUpdate`, 42.23.0). Une impulsion
par frame proportionnelle à la durée de la frame donne la même poussée par seconde à 30 ou à 144 images par
seconde. Conséquences communes aux deux mods :
- une **frame très longue** (saccade, chargement) donne **une très grosse impulsion d'un coup** : aucun des deux
  ne la plafonne (Vehicle Snap plafonne le pas du *délai*, pas la poussée) ;
- le facteur `multiplier` (vitesse du jeu) entre aussi dans la poussée [?] : effet si on accélère le temps en
  conduisant non mesuré.

## Quand l'aide agit

| Condition | No more wiggly Vehicle | Vehicle Snap |
|---|---|---|
| Joueur | local, conducteur, moteur allumé | idem |
| Vitesse | ≥ seuil (20–60 km/h, défaut 30) ; jamais en marche arrière (vitesse négative) | > 0 et ≥ seuil (0–120 km/h, défaut 20) ; jamais en marche arrière |
| Accélérateur | `isKeyDown(getCore():getKey("Forward"))` : **clavier seulement** ; touche mise en cache au début de la partie, **pas relue si on la réassigne** en cours de partie | `vehicle:isGasPedalPressed()` : état de la pédale du véhicule ([?] manette supposée couverte, à vérifier) |
| Régulateur | option (défaut non) : régulateur actif **ou** touche avant enfoncée | option (défaut oui) : régulateur actif → **seule l'option décide** |
| Volant au neutre | \|steering\| ≤ 0,01, **dès la frame où le volant revient** | idem, **depuis au moins `SteerDelay` secondes** (défaut 0,25 s, temps réel, un compteur par joueur local) |
| Zone d'action | écart < **5° fixe** | écart < `Angle` (0,5–15°, défaut 5°), ou toujours (`AlwaysSnap`) |
| Directions | 8 (axes + diagonales, tous les 45°) | 4, 8 ou **16** (+ routes obliques à ±26,57°, mesurées sur la carte) |
| Poussée maximale | bornée de fait par les 5° : 5 × force × masse | écart plafonné à `PushCap` (0,5–5°, défaut 3,5°) : un grand angle élargit la zone sans pousser plus fort |
| Trait Sunday Driver | option : désactiver pour ce trait | ignoré (décision mainteneur, 2026-12-12) |

Ce que change le délai : sans lui, wiggly pousse dès que le volant revient au centre, donc pendant la fin d'un
virage qui se termine près d'un axe ; Vehicle Snap attend que le conducteur ait vraiment lâché le volant.

## Options

| | No more wiggly Vehicle | Vehicle Snap |
|---|---|---|
| Nombre | 4 : régulateur, Sunday Driver, force (liste de 6 valeurs 0,5–2), vitesse (liste de 5 valeurs) | 9 : activé, régulateur, force (curseur 0,1–3), plafond, vitesse, délai, toujours, angle, directions |
| Infobulles | 2 (cases à cocher) | toutes, y compris curseurs et liste (contournement de l'écran vanilla) |
| Lecture | valeurs copiées dans la globale `drivestraight` par `options.apply` et `Events.OnInitGlobalModData` | relues à chaque frame (`VehicleSnap.getPlayerSettings()`, table réutilisée pour ne pas créer de déchets) |
| Libellés | `getText(…)` appelé au chargement | clés passées à l'API, traduites par l'écran ([mod-options.md](mod-options.md)) |
| Ergonomie | — | `AlwaysSnap` grise et règle `Angle` et `Directions` |

[?] Wiggly : si `OnInitGlobalModData` ne se déclenche pas dans un cas (client multijoueur ?), les réglages restent
aux défauts jusqu'au premier « Appliquer » ; non vérifié.

## Qualité du code

**No more wiggly Vehicle** [O]
- Court et lisible : une fonction d'environ 75 lignes, conditions en sortie rapide, vecteurs empruntés et rendus
  (`allocVector3f` / `releaseVector3f`), trait B42 appelé correctement (`CharacterTrait.get(ResourceLocation…)`).
- Constantes en dur (angle 5°, seuil 0,01, bras de levier 2 m) ; la tolérance d'angle n'est pas réglable.
- Accélération au clavier seulement, touche jamais relue (voir plus haut).
- Restes : version B41 complète à la racine, trois `description=`, test `targetAngle == 360` inutile (l'écart est
  déjà calculé modulo 360).
- Aucun commentaire en anglais, aucune hypothèse signalée.

**Vehicle Snap**
- Découpé en petites fonctions nommées (`headingDegrees`, `gapToNearest`, `steeringDelayPassed`, `shouldSnap`,
  `snap`, `applyYawImpulse`) ; chaque constante et chaque choix est commenté ; les hypothèses non vérifiées sont
  marquées `UNVERIFIED:` (plage du volant, repère d'`addImpulse`, manette, menu pause).
- Directions calculées une fois au chargement (`DIRECTION_ANGLES`), aucun déchet par frame.
- Auteur d'origine cité dans `Snap.lua` et `CREDITS.txt`, licences propres.
- Points faibles :
  - même trou que wiggly sur les **frames longues** (poussée non plafonnée) ;
  - `getPlayerSettings()` : les réglages sont **communs à tous les joueurs locaux** (écran partagé), le nom
    laisse croire l'inverse ;
  - une fonction vanilla emballée (`MainOptions:toUI`) pour les infobulles : propre (l'original est appelé),
    mais c'est un point de contact de plus avec le jeu si l'écran des options change ;
  - deux fois plus de lignes que wiggly : le prix des options, des infobulles et des commentaires.

## Multijoueur

Identique : code client seul, `OnPlayerUpdate` filtré par `isLocalPlayer()`, seul le conducteur agit, l'impulsion
est appliquée par son client, rien n'est envoyé au serveur. Wiggly fonctionne en multi (constaté par le
mainteneur, 2026-12-13) ; Vehicle Snap utilise le même mécanisme (attendu OK, à confirmer une fois).

## Ce que Vehicle Snap pourrait encore reprendre ou corriger

- **Plafonner la poussée sur une frame longue** (par exemple borner le multiplicateur), comme on le fait déjà pour
  le délai : corrige le défaut commun aux deux mods.
- Renommer `getPlayerSettings` (ou rendre les réglages vraiment propres à chaque joueur, si l'écran partagé compte).
- Option Sunday Driver : retirée volontairement ; à rediscuter seulement si des joueurs la demandent.
