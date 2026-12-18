# Documentation de modding Project Zomboid B42

Notes vérifiées pour créer des mods Build 42. Elles complètent la documentation officielle sans la
remplacer : chaque affirmation dit d'où elle vient (marques ci-dessous) et pour quelle version du jeu.

## Organisation

Calquée sur les deux documentations de référence :

- la **JavaDoc officielle** de The Indie Stone (<https://projectzomboid.com/modding/>, organisation décrite
  dans `help-doc.html`) : l'API Java est rangée **par paquet puis par classe**, sous le nom complet de la
  classe (`zombie.vehicles.BaseVehicle`) → même règle dans [java-api.md](java-api.md) ;
- **PZ-API-Docs** (<https://github.com/PZ-Wiki-Modding/PZ-API-Docs>, documentation communautaire
  « fully open-source ») : un index par **couche de données du jeu** (Scripts, Mapping, Translations,
  Java, XML) → mêmes rubriques ici, plus les pages propres à la fabrication d'un mod.

Pas de page vide : une rubrique sans contenu vérifié renvoie seulement vers la référence externe.

| Rubrique | Page | Contenu |
|---|---|---|
| Fabriquer un mod | [mod-structure.md](mod-structure.md) | dossiers B42 (`42.x/`, `common/`), repli vers `common/`, contenu de `media/` |
| | [mod-info.md](mod-info.md) | clés de `mod.info`, règles de l'`id`, icône et poster |
| | [workshop.md](workshop.md) | emplacements des mods, disposition Workshop, serveur |
| Lua | [lua.md](lua.md) | ordre de chargement, événements, ce que Lua peut appeler, écrire des fichiers (`ModStorage`) |
| | [mod-options.md](mod-options.md) | options joueur `PZAPI.ModOptions` : grisage, infobulles |
| | [sandbox-options.md](sandbox-options.md) | options serveur `sandbox-options.txt` |
| Scripts | [scripts.md](scripts.md) | recettes, tags d'objets (peu couvert : voir PZ-API-Docs) |
| Translations | [translations.md](translations.md) | `Translate/<LANG>/*.json`, nom et description du mod |
| Java | [java-api.md](java-api.md) | classes Java utilisées, par paquet |
| Mapping, XML | — | non couverts : [PZ-API-Docs](https://pz-wiki-modding.github.io/PZ-API-Docs/) |
| Méthode | [game-sources.md](game-sources.md) | lire le jeu installé (`media/`, jar, bytecode), vérifier une licence |
| | [third-party-mods.md](third-party-mods.md) | mods tiers étudiés et leurs licences |
| Bibliothèques tierces | [tsarslib.md](tsarslib.md) | Tsar's Common Library (dépendance de W900) : structure, rôle, qualité, API |
| | [damnlib.md](damnlib.md) | that DAMN Library et damnlibGlass (KI5) : structure, rôle, qualité, sécurité multijoueur |
| Autres mods tiers | [PZ_Pulse.md](PZ_Pulse.md) | PZ Pulse : tableau de bord web du personnage, export par fichiers (`ModStorage`), API d'extension |
| | [DrivingSkill.md](DrivingSkill.md) | Driving Skill et son portage 42.13 : perk de mod, bonus de véhicule, bugs, multijoueur, équilibre |
| Nos mods | [VehicleSnap.md](VehicleSnap.md) | conception, décisions et essais de Vehicle Snap |
| | [VehicleSnap-vs-wiggly.md](VehicleSnap-vs-wiggly.md) | analyse comparée de Vehicle Snap et No more wiggly Vehicle (structure, physique, conditions, qualité) |
| | [MaxeDrivingSkill.md](MaxeDrivingSkill.md) | Driving Skill : conception (compétence calquée sur Running, table des effets, client/serveur), tests solo et multi |
| Nos mods | [rSemiTruckMaxePatch.md](rSemiTruckMaxePatch.md) | variante personnelle de W900 (hors git) : différences avec l'original, état |

Outils : [`../tools/`](../tools/README.md).

## Niveaux de confiance

| Marque | Signification |
|---|---|
| **[J]** | lu dans le **jeu installé** (code `projectzomboid.jar` ou fichiers `media/`), version ci-dessous |
| **[T]** | **modèle officiel TIS** livré avec le jeu : `<jeu>/Workshop/ModTemplate/` |
| **[O]** | observé dans un mod tiers réel ([third-party-mods.md](third-party-mods.md)) |
| **[C]** | documentation communautaire (wiki, guides, GitHub) |
| **[?]** | à vérifier avant de s'appuyer dessus |

**Version de référence** (relevée le 2026-12-03) : client **42.22.2**, branche Steam `pre-release`,
buildid `27032869`, JRE Zulu 25. Jeu installé (Steam flatpak), noté `<jeu>` dans toutes les pages :
`~/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/ProjectZomboid/projectzomboid/`.
Si la version change, revérifier les points [J].

**La référence la plus fiable est le jeu lui-même** : les fichiers vanilla de `<jeu>/media/` (scripts,
Lua, traductions) et le jar montrent ce qui est en vigueur pour la version installée. Les guides en
ligne datent souvent de B41 ou des premières 42.x. Méthode : [game-sources.md](game-sources.md).

## Références externes

Officielles (HTTP 403 pour les outils automatiques : à ouvrir dans un navigateur) :
- JavaDoc TIS : <https://projectzomboid.com/modding/> — [?] build documenté.
- Forum modding TIS : <https://theindiestone.com/forums/index.php?/forum/53-modding/>.
- PZwiki : <https://pzwiki.net/wiki/Modding>, <https://pzwiki.net/wiki/Mod_structure>,
  <https://pzwiki.net/wiki/Mod.info>, <https://pzwiki.net/wiki/Lua_event>.

Communautaires, lisibles par les outils :
- PZ-API-Docs (scripts, traductions, données Java) : <https://pz-wiki-modding.github.io/PZ-API-Docs/>.
- JavaDoc B42 non officielle : <https://demiurgequantified.github.io/ProjectZomboidJavaDocs/> — [?] build.
- LuaDocs et événements : <https://demiurgequantified.github.io/ProjectZomboidLuaDocs/md_Events.html>
  (ancien dépôt PZEventDoc archivé le 2026-11-27, suite sur <https://codeberg.org/albion/pz-event-doc>).
- Typages Lua (EmmyLua) pour l'éditeur : <https://github.com/asledgehammer/Umbrella>.
- Traductions officielles : <https://github.com/TheIndieStone/ProjectZomboidTranslations>.
