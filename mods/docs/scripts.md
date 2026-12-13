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
