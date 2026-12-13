# API Java (classes utilisées)

Rangement de la JavaDoc officielle : **par paquet, puis par classe**, sous le nom complet. Seules les
méthodes que nous avons vérifiées sont listées ; la liste complète d'une classe :
`../tools/pzclass.py methods <classe>` ([game-sources.md](game-sources.md)). Références externes :
[JavaDoc TIS](https://projectzomboid.com/modding/),
[JavaDoc B42 non officielle](https://demiurgequantified.github.io/ProjectZomboidJavaDocs/).
Marques et version de référence : [README.md](README.md).

« Exposée » = méthodes appelables depuis Lua ([lua.md](lua.md#ce-que-lua-peut-appeler)).

## Paquet `zombie`

### `zombie.GameTime` — exposée

Obtenue par `getGameTime()`.

| Méthode | Remarques |
|---|---|
| `getMultiplier()` | facteur de temps de la frame : à multiplier aux effets appliqués à chaque frame [J] |
| `getRealworldSecondsSinceLastUpdate()` | durée réelle de la frame, en secondes [J] |
| `getPhysicsSecondsSinceLastUpdate()` | durée du pas physique [J] |

## Paquet `zombie.vehicles`

### `zombie.vehicles.BaseVehicle` — exposée

| Méthode | Remarques |
|---|---|
| `getForwardVector(Vector3f)` | direction avant du véhicule (on n'utilise que x et z) [J] |
| `addImpulse(Vector3f impulse, Vector3f relPos)` | impulsion appliquée au point `relPos` (un point décalé sur le côté crée une rotation). [?] repère monde ou véhicule. Appelée par le client du conducteur, elle marche en multi [O] |
| `getMass()` | masse [J] |
| `getCurrentSpeedKmHour()` | vitesse signée (négative en marche arrière) [J] |
| `getCurrentSteering()` | position du volant, [?] plage supposée −1..1 |
| `isGasPedalPressed()` | accélérateur enfoncé [J, appel validé en jeu 42.22.2] ; [?] manette. `isKeyDown(getCore():getKey("Forward"))` ne voit que le clavier |
| `isRegulator()` | régulateur de vitesse actif [J] |
| `isEngineRunning()`, `getDriver()`, `getThrottle()` | [J] |
| `setAngles(x, y, z)` | publique [J] ; [?] effet sur la physique et en multi, non testé |
| `allocVector3f()` / `releaseVector3f(v)` (statiques) | vecteurs réutilisés, sans allocation [J] |

**Pas d'accesseur de vitesse angulaire** : l'estimer par différence de cap entre deux mises à jour.

## Paquet `zombie.core.physics`

### `zombie.core.physics.CarController` — **non exposée**

`vehicle:getController()` rend l'objet, mais tout appel de méthode échoue en Lua [J, erreur en jeu ;
`pzclass.py exposed` le confirme]. Utiliser les méthodes de `BaseVehicle` (ex. `isGasPedalPressed`).

## Paquets `zombie.scripting.objects` et `zombie.characters.traits`

### Traits : `zombie.scripting.objects.CharacterTrait`, `zombie.scripting.objects.ResourceLocation`, `zombie.characters.traits.CharacterTraits` — exposées

- `CharacterTrait.get(ResourceLocation.of("base:sundaydriver"))` puis
  `player:getCharacterTraits():get(trait)` (`getCharacterTraits()` rend un `CharacterTraits`) [J].
- Les ids des traits sont en minuscules (`media/scripts/generated/characters/character_traits.txt`) ;
  `ResourceLocation` appelle `toLowerCase` ([?] normalisation exacte) → écrire l'id en minuscules.
- `player:HasTrait("…")` est l'API B41.

## Paquet `zombie.gameStates`

### `zombie.gameStates.ChooseGameInfo` — lecture de `mod.info`

`readModInfoAux` lit `mod.info` (clés : [mod-info.md](mod-info.md)) et résout `icon=`, `poster=` et
`mod.info` lui-même dans le dossier de version puis dans `common/` [J, bytecode 42.22.2]. Détails :
[mod-structure.md](mod-structure.md#repli-vers-common).

## Paquet `zombie.Lua`

### `zombie.Lua.LuaManager$Exposer`

Liste les classes exposées au Lua : `pzclass.py exposed <classe>` cherche la classe dans ses références
[J].
