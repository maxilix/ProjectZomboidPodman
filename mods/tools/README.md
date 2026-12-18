# Outils de modding

Outils internes pour les mods de `mods/`. Conventions de `../../CLAUDE.md` : Python stdlib typé, `ruff`,
`mypy --strict`, tests `pytest` à côté du code ; contrôlés par `make lint` et `make test` (image d'outils)
depuis la racine du dépôt.

## `pzclass.py` : lire une classe Java du jeu

Sans JDK (la machine n'a que des JRE). Lit directement `projectzomboid.jar`.

```
./pzclass.py methods zombie.vehicles.BaseVehicle            # méthodes publiques définies par la classe
./pzclass.py methods zombie.vehicles.BaseVehicle --all      # y compris non publiques
./pzclass.py exposed zombie.core.physics.CarController      # appelable depuis Lua ? (code 1 si non)
./pzclass.py disasm zombie.gameStates.ChooseGameInfo readModInfoAux   # bytecode d'une méthode
```

- `CLASS` : nom avec points ou barres, classes internes avec `$` (`zombie.gameStates.ChooseGameInfo$Mod`,
  entre apostrophes dans le shell).
- Jar : `--jar <chemin>`, sinon `$PZ_GAME_DIR/projectzomboid.jar`, sinon l'installation Steam flatpak.
- Usage dans la doc et règles de citation : [`../docs/game-sources.md`](../docs/game-sources.md).
- Tests : `test_pzclass.py` (classes construites en mémoire, ni JDK ni jeu nécessaires).

## `pzvehicles.py` : tableau CSV des stats de tous les véhicules

```
./pzvehicles.py --mods ../KI5 -o ../vehicles.csv        # jeu de base + mods KI5
./pzvehicles.py --game-version 42.22 -o base.csv        # jeu de base seul, version imposée
```

- Lit les scripts du jeu (`media/scripts`) et de chaque mod des dossiers `--mods` (option répétable ; un
  sous-dossier sans `mod.info` est ignoré) : `common/` + le dossier de version le plus élevé ≤ version
  du jeu, lue dans le jar (`zombie.core.Core`, via `pzclass.py`) sauf `--game-version`.
- Résout les modèles comme `VehicleScript.Load` [J : bytecode 42.23] : `template! = X` charge tout le
  corps de X à cet endroit ; `template = X` copie ses pièces, passagers et roues ;
  `template = X/part/Y` seulement les pièces `Y` (motif `*` accepté).
- Colonnes : source (`Base` ou dossier du mod), id, nom anglais, stats du véhicule (case vide = non
  définie, valeur par défaut du jeu), roues, portes, carburant (plage si le réservoir est tiré parmi
  plusieurs pièces), rangement des sièges, autre rangement (**maximum** : compte les pièces optionnelles).
- Hypothèses marquées `UNVERIFIED` dans le code (modèle ou véhicule défini deux fois, suffixe
  `mechanicType` des pièces, motif `part Seat*`).
- Tests : `test_pzvehicles.py` (jeu et mods factices dans `tmp_path`).

## `pzvehicle3d.py` + `pzvehicle3d_blender.py` : aperçu 3D texturé d'un véhicule

Assemble un véhicule de mod (carrosserie, pièces, roues) avec ses textures, d'après ses scripts, en un
`.glb` qu'on peut ouvrir dans VSCodium (extension « 3D Mesh Viewer ») ou dans Blender, plus deux rendus PNG.

```
./pzvehicle3d.py ../KI5/87fordB700/42.20/media/scripts/vehicles 87fordB700school   # liste des pièces
blender -b --factory-startup --python pzvehicle3d_blender.py -- \
    ../KI5/87fordB700 ../KI5/87fordB700/42.20/media/scripts/vehicles 87fordB700school ../87fordB700school.glb
```

- `pzscript.py` lit les scripts ; `pzvehicle3d.py` résout les pièces (modèles des `template` du mod, pièces
  du véhicule, roues des blocs `wheel`) ; `--full` ajoute les pièces optionnelles (blindage, galerie,
  aileron : liste de mots-clés, car KI5 les choisit en Lua au moment de l'apparition).
- Placement : règle de [`../docs/scripts.md`](../docs/scripts.md) (éditeur de véhicules, 42.23), validée
  sur le KI5 Ford B700 et la 63 Beetle. FBX et PNG cherchés dans le mod puis dans les mods voisins
  (bibliothèques comme damnlib) ; FBX ASCII convertis par la commande `assimp` (à installer).
- Limites : seulement les modèles définis dans le mod (pas les pièces du jeu de base, ni les véhicules
  vanilla en `template!`) ; seulement la texture de base (ni rouille, ni dégâts, ni masque) ; vitres à
  opacité fixe ; `rotate` ignoré (avertissement).
- Tests : `test_pzvehicle3d.py` (script factice, sans jeu ni Blender) ; la partie Blender se vérifie à la
  main sur un vrai mod.
