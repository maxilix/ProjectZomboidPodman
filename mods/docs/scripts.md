# Scripts

Rubrique peu couverte ici : la référence complète des blocs de scripts est
[PZ-API-Docs — Scripts](https://pz-wiki-modding.github.io/PZ-API-Docs/) et
[PZwiki — Scripts](https://pzwiki.net/wiki/Scripts). Marques et version de référence : [README.md](README.md).

Fichiers dans `media/scripts/` (`item`, `craftRecipe`, véhicules, entités…).

- **Recettes** : bloc `craftRecipe <Nom> { time, timedAction, category, inputs { … }, outputs { … } }` [J]
  (exemples : `<jeu>/media/scripts/generated/entities/…/craftRecipes/`). L'ancien `recipe` B41 n'est plus
  la référence.
- **Tags d'objets avec espace de noms** : `tags[base:dullknife]` côté vanilla [J] ; un mod enregistre les
  siens dans `media/registries.lua` avec `ItemTag.register("<id>:<tag>")` [O : damnlib 42.20].
- **Traits** : définis dans `media/scripts/generated/characters/character_traits.txt`, ids en minuscules [J]
  (lecture en Lua : [java-api.md](java-api.md)).
- **Véhicules : échelle et dimensions** [J : bytecode et fichiers 42.23] :
  - `VehicleScript.Loaded` multiplie par `model { scale }` du véhicule (`getModelScale`) : `extents`,
    `physicsChassisShape`, `centerOfMassOffset`, `shadowExtents`/`shadowOffset`, `model { offset }`,
    attachements, formes physiques, roues (`offset`, `radius`), positions des passagers,
    `maxSuspensionTravelCm`, `suspensionRestLength`. Les valeurs du script sont donc en « unités modèle » :
    taille en jeu (m, 1 case ≈ 1 m) = valeur × `scale` (ex. Chevalier Nyala : `extents` 2.6044 × 1.82 = 4.74 m).
  - Taille du maillage rendu = sommets du FBX × transformation du nœud du maillage × `scale` du bloc
    `model <Nom>` (script de modèle, souvent 0.008 ou 0.01) × `scale` du véhicule. Le chargeur
    (`FileTask_LoadMesh.loadFBX`, Assimp sans `PRE_TRANSFORM_VERTICES`) garde la chaîne de nœuds
    (`ProcessedAiScene.initMeshTransform`) ; `UnitScaleFactor` du FBX n'intervient pas (vérifié : longueur
    du maillage ≈ `extents` à ±2 % pour toutes les voitures vanilla). Deux remorques (`vehicle_horsebox`,
    `vehicle_livestocktrailer`) ont un `Lcl Scaling` de 0.0254 sur le nœud.
  - `mesh = vehicles/<fichier>|<nom>` choisit un objet d'un FBX qui en contient plusieurs
    (`ProcessedAiScene.findMesh`) : maillage Assimp de ce nom (casse ignorée), sinon nœud de ce nom portant un
    seul maillage ; sans `|nom`, premier maillage qui a des os, sinon le premier maillage du fichier. Utilisé par W900 (`trailers_Van_Body|Body_mesh`,
    `ContainerTrailer|Container`…) et par deux véhicules de développement vanilla jamais apparus
    (`ModernCar_Martin`, `SportsCar_ez`).
  - Le maillage de carrosserie n'inclut ni les roues (modèle `Vehicles_Wheel` à part) ni la garde au sol ; sa
    largeur inclut les rétroviseurs. Tableau des véhicules vanilla, W900 et poids lourds KI5 :
    `mods/vehicles_dimensions.csv` (hors git).
  - KI5 [O : M35A2 et variantes, Pierce Arrow, 42.23] : le modèle du véhicule n'est parfois que la cabine ; la
    benne, la citerne ou l'échelle sont des modèles de la pièce toujours présente `GloveBox` (décalage 0,
    échelle 1). Hypothèse [?] : ces modèles de pièce sont dessinés dans le repère du modèle du véhicule ; elle
    est cohérente avec la boîte physique (M35A2 : 6,09 m pour 5,98 m ; Pierce Arrow : 7,70 m pour 8,06 m). Les
    remorques KI5 ont une boîte physique bien plus courte que leur maillage (M127 : 3,80 m pour 7,69 m).
  - **Placement des modèles dans l'éditeur de véhicules** [J : `UI3DScene$VehicleRenderData.initVehicle`,
    `initVehicleModel`, `initPartModel`, `initWheelModel`, bytecode 42.23 ; rendu en jeu (`BaseVehicle`) non lu] :
    - carrosserie : `translation(model { offset }) × rotation × échelle(scale véhicule × scale du modèle)`, avec
      l'échelle X **multipliée par -1** (et encore par -1 si `invertX`), puis la transformation du nœud FBX ;
    - pièces et roues : sous un repère parent commun `translation(model { offset }) × échelle(scale véhicule)` ;
      pièce : `translation(offset de la pièce) × rotation × échelle(scale du modèle, X × -1)` ; roue :
      `translation(wheel { offset })` puis l'`offset`/`rotate` de son premier modèle, **sans** le -1 en X
      (seulement `invertX`). Les roues sont donc relatives à l'`offset` du modèle, **pas** à
      `centerOfMassOffset`. Confirmé sur le KI5 Ford B700 (bus scolaire) : avec cette règle, les essieux dessinés
      dans les FBX du châssis tombent sur les roues (z = 3,16 et -2,74 pour des `offset` de 3,18 et -2,68).
