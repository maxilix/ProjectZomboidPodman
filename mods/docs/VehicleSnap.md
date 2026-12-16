# Vehicle Snap

Mod du dépôt : [`mods/VehicleSnap/`](../VehicleSnap/). Inspiré de No more wiggly Vehicle (idée seulement,
code réécrit : [third-party-mods.md](third-party-mods.md) ; analyse comparée :
[VehicleSnap-vs-wiggly.md](VehicleSnap-vs-wiggly.md)). Décisions du mainteneur des 2026-12-12 et
2026-12-13. Marques : [README.md](README.md).

## Cadre

- B42 seul : `42.22/mod.info` (`versionMin=42.22`, seule version testable ici), tout le reste dans
  `common/`, y compris l'icône et le poster (repli : [mod-structure.md](mod-structure.md#repli-vers-common)).
- Version publiée : `modversion=0.1.0` (pas encore sur le Workshop).
- Langues : anglais (`Translate/EN/`) et français (`Translate/FR/`). **Le FR fait foi** : l'EN est aligné
  sur lui. FR en UTF-8 sans BOM, vocabulaire du jeu (« régulateur de vitesse », « volant »), **vouvoiement**
  comme le jeu. Toute clé ajoutée dans une langue doit l'être dans l'autre ; autres langues = nouveaux
  dossiers.
- Licence : **MIT** (`LICENSE`, copyright « Maxe », comme `author=` du `mod.info` : nom d'auteur du projet,
  partout). Aucun code de No more wiggly Vehicle, auteur cité dans `Snap.lua` et `CREDITS.txt`.
- Images : `common/icon.png` (64×64, `icon=icon.png`) et `common/poster.png` (512×512, `poster=poster.png`,
  panneau + « VEHICLE SNAP » blanc cerclé de noir en DejaVu Sans Condensed Bold, comme les posters de
  damnlib et KI5trailers). Rendues depuis `France road sign A4.svg` (panneau A4 « chaussée glissante ») de
  **Roulex_45**, Wikimedia Commons, **CC BY-SA 3.0** : attribution obligatoire et images sous CC BY-SA (le
  MIT ne les couvre pas). Crédits dans `CREDITS.txt`, **à reprendre dans la description Workshop**.
- Suivi par git (exception `!/mods/VehicleSnap/` dans `.gitignore`, 2026-12-13).

## Options

**Aucune option serveur** (pas de `sandbox-options.txt` ni de `Sandbox.json`) : un serveur qui installe le
mod accepte que les joueurs l'utilisent, chacun choisit dans ses options. Retirés le 2026-12-12 : `Enabled`
serveur, `HelpSundayDrivers` (le mod ignore le trait Sunday Driver), `ForceMin`/`ForceMax`/`AngleMax`.

Options joueur, dans l'ordre du menu (`common/media/lua/client/VehicleSnap/Options.lua`) :

| Option | Type | Plage, pas | Défaut |
|---|---|---|---|
| `Enabled` | case | — | true |
| `CruiseControl` | case | — | true |
| `Force` | curseur | 0.1–3, 0.1 | 1 |
| `PushCap` | curseur | 0.5–5°, 0.5 | 3.5 |
| `MinSpeed` | curseur | 0–120 km/h, 1 | 20 |
| `SteerDelay` | curseur | 0–2 s, 0.05 | 0.25 |
| `AlwaysSnap` | case | — | false |
| `Angle` | curseur | 0.5–15°, 0.5 | 5 |
| `Directions` | liste | 4 / 8 / 16 | 16 |

- Chaque option a une infobulle, clé `UI_VehicleSnap_<Nom>_tooltip` (pas de ligne de description) : cases
  par l'API ; curseurs sur leurs flèches ◀ ▶ (notre texte, puis l'astuce Maj du jeu) ; directions, une par
  choix (4, 8, 16), au survol de la liste fermée. Curseurs et liste : posées par `setTooltips()` depuis
  l'enveloppe de `MainOptions:toUI()` ([mod-options.md](mod-options.md#infobulles)).
- `AlwaysSnap` cochée → 16 directions, aucun angle limite (`angle = math.huge`), `Angle` et `Directions`
  grisés. Au clic, les widgets passent aussi à 15° et 16 directions (gardés si on décoche), **avant** de
  griser. Grisage : `onChange` de la case (au clic) + `MainOptions:toUI()` enveloppé (à chaque ouverture,
  d'après la valeur sauvegardée, sans forcer de valeur, sinon l'ouverture compterait comme un changement à
  appliquer). Voir [mod-options.md](mod-options.md#cycle-de-vie-de-lécran).

## Fonctionnement (`common/media/lua/client/VehicleSnap/Snap.lua`)

- **Conditions** : joueur local conducteur, moteur allumé, vitesse > 0 et ≥ `MinSpeed`, volant au neutre
  (|steering| ≤ 0.01) depuis au moins `SteerDelay` secondes, puis régulateur actif (seule l'option
  `CruiseControl` décide) ou accélérateur enfoncé (`vehicle:isGasPedalPressed()`).
- **Délai après un coup de volant** : en **secondes de temps réel** (pas en frames : le nombre d'images par
  seconde varie ; pas en temps de jeu : il s'accélère, pas les réflexes du joueur). Cumulé frame par frame
  (`getRealworldSecondsSinceLastUpdate`, au plus 0.25 s par frame), un compteur par joueur local (écran
  partagé), compté même quand l'aide ne peut pas agir (trop lent…), remis à 0 par un coup de volant et à la
  sortie du véhicule.
- **Directions** : 4 = axes ; 8 = + diagonales ; 16 = + routes obliques à ±atan(1/2) = 26.57° de chaque axe
  (mesuré sur une capture : pente écran 1/6 dans la vue isométrique 2:1, axes 0.5, diagonale 0 → 2 tuiles
  pour 1). Écarts inégaux (26.57° / 18.43°) → liste `DIRECTION_ANGLES` et recherche de la plus proche.
  Autres pentes de route : non observées, à signaler si on en croise.
- **Poussée** = modèle de No more wiggly Vehicle, **sans amortissement** : impulsion = force × masse × écart
  plafonné × multiplicateur, latérale à 2 m du centre (couple de lacet). Écart plafonné à ±`PushCap` : un
  grand `Angle` élargit la zone d'action sans pousser plus fort. Aucun état entre deux frames, à part le
  compteur du délai.
- **Multijoueur** : même mécanisme que No more wiggly Vehicle, qui fonctionne en multi (constaté par le
  mainteneur, 2026-12-13) : code client seul, `OnPlayerUpdate` filtré par `isLocalPlayer()`, seul le
  conducteur agit, `addImpulse` appliqué par le client du conducteur, aucun échange avec le serveur. Ne pas
  ajouter de `sendClientCommand` ni de code serveur sans raison mesurée.
- **Aucun code de debug** (trace `console.txt` retirée le 2026-12-12) : pour régler, ajouter une trace
  temporaire hors du mod publié.

## Historique des essais en jeu

1. (2026-12-12) `getController():isGasPedalPressed()` → erreur (`CarController` non exposé) ; remplacé par
   `vehicle:isGasPedalPressed()`.
2. (2026-12-12) « Ça marche pas trop mal » (8 directions).
3. et 4. (2026-12-12) Grosse force + grand angle → oscillation gauche-droite rapide. Amortissements essayés
   (terme de vitesse filtré, puis correcteur en cascade validé en simulation seulement) puis abandonnés :
   retour au modèle de wiggly + `PushCap`.
5. (2026-12-12) Modèle de wiggly + `PushCap` « pas mal ». Ensuite : plages resserrées, fausses diagonales
   passées de 22.5° à 26.57° (routes), `AlwaysSnap`, nouveaux défauts, `SteerDelay`.
6. (2026-12-13) Infobulles des curseurs et des directions, icône, poster, traduction FR : validés en jeu.

## À vérifier en jeu

Valeurs imposées au clic sur `AlwaysSnap` (15°, 16 directions), aussi depuis le menu Échap ; valeurs déjà
sauvegardées au-delà des nouvelles bornes ; sens et repère de `addImpulse` ; manette
(`isGasPedalPressed`) ; marche arrière avec régulateur ; `MinSpeed` 0 ; frame longue (saccade : grand
multiplicateur, donc grande poussée) ; effet du menu pause sur le délai ; multi (attendu OK, même mécanisme
que wiggly), à confirmer une fois.
