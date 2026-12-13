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
