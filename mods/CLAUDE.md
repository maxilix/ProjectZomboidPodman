# CLAUDE.md — mods/ (création de mods Project Zomboid B42)

Ce fichier guide Claude Code (et tout contributeur) pour le travail sur les **mods** dans `mods/`.
Les règles générales du dépôt (`../CLAUDE.md` : langue, explication de chaque ligne, outils Edit/Write,
conventions bash/Python) s'appliquent aussi ici.

**La documentation technique est dans [`docs/`](docs/README.md)** (structure d'un mod, `mod.info`, Lua,
options, traductions, API Java, Workshop, méthode pour lire le jeu). Lire la page concernée avant de
coder ; ce fichier ne garde que l'organisation, les consignes et l'état des mods.

---

## 1. Rôle du dossier et politique git

| Chemin | Contenu | Suivi par git ? |
|---|---|---|
| `mods/CLAUDE.md` | ce guide | **Oui** |
| `mods/docs/` | documentation de modding (la nôtre), une page par sujet | **Oui** |
| `mods/tools/` | outils internes (lecture du jeu, puis validateurs, packaging) | **Oui** |
| `mods/VehicleSnap/` | notre mod Vehicle Snap | **Oui** (exception dans `.gitignore`, 2026-12-13) |
| `mods/<id>/` | autre mod : le nôtre en cours de travail **ou** une copie locale d'un mod tiers pour étude | **Non** (`.gitignore`) |

- Les dossiers de mods sont **exclus par défaut** (`/mods/*` dans `../.gitignore`, avec des exceptions pour
  `CLAUDE.md`, `docs/`, `tools/` et nos mods versionnés). Un mod à nous entre dans git par une ligne
  `!/mods/<id>/` explicite (décision mainteneur) ; jamais un mod tiers.
- Mods tiers présents pour étude : **pas de licence libre connue → idées seulement**, ne jamais copier
  leur code ni leurs assets, ne jamais les commiter ni les redistribuer (même règle que `../CLAUDE.md` §8).
  Liste, licences et ce qu'on en a appris : [docs/third-party-mods.md](docs/third-party-mods.md).
- **Exception (décision mainteneur, 2026-12-14)** : `mods/rSemiTruckMaxePatch/` est une copie complète du
  code et des assets de W900 Semi-Truck (sans licence), autorisée pour un **usage personnel uniquement** :
  on peut la modifier librement, mais **jamais** la commiter (le dépôt est sur GitHub), la publier sur le
  Workshop ni la redistribuer.

---

## 2. Documentation (`docs/`)

- Organisation calquée sur la JavaDoc officielle TIS (API Java par paquet puis par classe) et sur
  PZ-API-Docs (rubriques Scripts, Translations, Java…) : index et sources dans
  [docs/README.md](docs/README.md). Pages en **français**, comme `../docs/references/`.
- Chaque affirmation porte une **marque de confiance** ([J] jeu installé, [T] modèle TIS, [O] mod tiers,
  [C] communauté, [?] à vérifier) et la version du jeu de référence (42.22.2) : définitions dans
  [docs/README.md](docs/README.md#niveaux-de-confiance).
- Une page par sujet, pas de page vide : un sujet sans contenu vérifié renvoie vers la référence externe.
- Un mod à nous a sa page `docs/<id exact>.md` (conception, décisions, essais en jeu, points à vérifier).

---

## 3. Comment travailler ici (consignes pour Claude Code)

- **Expliquer chaque ligne** de code écrite (Lua, scripts, outils), comme à la racine.
- Avant d'affirmer un comportement du jeu : vérifier dans `<jeu>/media/` ou le jar
  ([docs/game-sources.md](docs/game-sources.md), outil `tools/pzclass.py`) et citer le chemin ; sinon
  marquer [?] (commentaire `-- UNVERIFIED:` en Lua, `# UNVERIFIED:` ailleurs).
- **Tenir la doc à jour** : un fait mesuré ou un point [?] tranché va dans la page `docs/` concernée (avec
  la version du jeu et la méthode) ; une décision ou un essai d'un de nos mods va dans sa page
  `docs/<id>.md`.
- Code, commentaires, clés de traduction et identifiants en **anglais** ; traductions `EN` obligatoires,
  `FR` souhaitée (règles : [docs/translations.md](docs/translations.md)).
- **Tout texte affiché au joueur passe par une clé de traduction** (`getText`), avec au moins sa valeur `EN` ;
  aucun texte d'interface écrit en dur, même en anglais (décision mainteneur, 2026-12-14). Le texte de
  **débogage** (journaux, `print`, messages d'erreur pour le développeur) est **obligatoirement en anglais**
  et peut rester écrit en dur.
- Outils de `mods/tools/` : mêmes conventions que `../container/` (bash `set -Eeuo pipefail` + shellcheck,
  Python stdlib typé + ruff/mypy, tests pytest à côté du code), écriture atomique, contrôlés par
  `make lint`/`make test`. Ne garder que des outils réellement utiles ; les essais jetables restent dans le
  scratchpad.
- Ne jamais modifier les mods tiers d'étude ; travailler sur une copie dans un dossier à nous.
- Nom d'auteur et de copyright : **« Maxe »** partout (`LICENSE`, `author=` du `mod.info`, crédits).
- Tester en jeu : le jeu charge une **copie** dans `<Zomboid>/mods/<id>/` ([docs/workshop.md](docs/workshop.md)) ;
  la recopier après chaque modification.

---

## 4. Nos mods (état d'avancement)

Mettre à jour à chaque étape. Légende : ✅ fait, 🔄 en cours, ⏳ à faire.

| Mod | Dossier | État | Documentation |
|---|---|---|---|
| **Vehicle Snap** | `mods/VehicleSnap/` | 🔄 v0.1.0, validé en jeu (solo, 2026-12-13) ; Workshop ⏳ (pas pour l'instant) | [docs/VehicleSnap.md](docs/VehicleSnap.md) |
| **Driving Skill** (`id=MaxeDrivingSkill`) | `mods/MaxeDrivingSkill/` (suivi par git) | 🔄 étape 1 écrite (1a données, 1b configuration/journal, 1c XP + exclusion, 2026-12-18) ; S1 ✅, S2 ✅ sauf la partie « Multiplicateur de conduite » (global décoché) ; **prochaine séance** : finir S2, puis S3 (exclusion), puis étape 2 ; tests solo d'abord, multi reportés | [docs/MaxeDrivingSkill.md](docs/MaxeDrivingSkill.md) |
| **W900 Semi-Truck MaxePatch** (usage personnel, hors git) | `mods/rSemiTruckMaxePatch/` | 🔄 copie fidèle de W900 1.74 sans Oshkosh (2026-12-14) ; pas encore testée en jeu | [docs/rSemiTruckMaxePatch.md](docs/rSemiTruckMaxePatch.md) |
