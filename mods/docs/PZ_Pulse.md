# PZ Pulse — étude

Mod tiers qui affiche l'état du personnage dans une page web, sur un second écran. Copie d'étude dans
`mods/PZ_Pulse/`, hors git. **Aucune licence trouvée** : idées seulement, ne rien copier
([third-party-mods.md](third-party-mods.md)). Étude du 2026-12-15, jeu **42.23.0**, PZ Pulse **1.3.2**.

Méthode : lecture de `PZ_Pulse.lua` en entier, lecture ciblée des trois autres fichiers Lua et de la page,
`command grep`, vérification des API du jeu avec `../tools/pzclass.py`. Rien n'a été testé en jeu : le mod
n'a pas encore tourné ici (pas de dossier `mod_storage/pz_pulse/`). Les points marqués [O] viennent de la
lecture du code et de ses commentaires.

## Identité

| Point | Valeur |
|---|---|
| `id=` | `PZ_Pulse`, un seul dossier de version `42/` (`versionMin=42.0.0`), pas de `common/` |
| Version | `modversion=1.3.2` ; Workshop 3753700423, téléchargé le 2026-12-15 |
| Auteur | `qwerto` |
| Licence | aucune : ni fichier, ni mention dans le code (2026-12-15) |
| Taille | 1,2 Mo, dont 955 Ko pour la page `media/web/index.html` |

| Fichier | Lignes | Rôle |
|---|---|---|
| `media/lua/client/PZ_Pulse.lua` | 1 014 | boucle d'export, écriture des fichiers, URL, page d'options |
| `media/lua/client/PZ_Pulse_Collectors.lua` | 1 084 | 12 collecteurs qui lisent l'état du joueur |
| `media/lua/client/PZ_Pulse_Ext.lua` | 578 | API d'extension : d'autres mods ajoutent des panneaux |
| `media/lua/client/PZ_Pulse_Lang.lua` | 269 | traduction des textes de la page, résolus côté jeu |
| `media/web/index.html` | 5 828 | page autonome générée (CSS, JS, 637 images PNG en base64) |
| `media/lua/shared/Translate/{EN,STREW}/UI.json` | 223 chacun | traductions (STREW : [translations.md](translations.md#langue-de-test-strew)) |

Tout le code est dans `lua/client/` : le mod ne fait rien sur un serveur dédié et ne lit que le joueur
local (lecture seule, aucune commande ne remonte vers le jeu) [O].

## Principe : le jeu écrit des fichiers, le navigateur les relit

Le Lua du jeu n'a ni réseau ni socket. Le mod passe donc par le **disque** :

```
jeu (Lua client)                        Zomboid/mod_storage/pz_pulse/        navigateur (file://)
OnRenderTick, tous les 250-2000 ms ──►  heartbeat.txt  (à chaque passage)  ◄── index.html?d=<dossier>
                                        data.txt       (si l'état change)       recharge par <script>
OnGameStart ─────────────────────────►  lang.txt, ext.txt, ext_<id>.txt
```

1. **Écriture** (42.23) par `getModStorage():writer(nom)` dans `Zomboid/mod_storage/pz_pulse/` ; avant
   42.23, par `getFileWriter("PZ_Pulse/<nom>", true, false)` dans `Zomboid/Lua/PZ_Pulse/`. Le mod choisit
   selon la seule présence de la fonction globale `getModStorage`, sans comparer de numéros de version [O].
   L'API existe bien en 42.23 [J : `zombie.Lua.ModStorage`, voir [lua.md](lua.md#écrire-des-fichiers)].
2. **Format** : chaque fichier est du JavaScript (`window.PZ_DATA = {…};`) dans un fichier **`.txt`**. Le
   mod ne peut pas écrire de `.js` (refusé par `ModStorage` [J]), et un navigateur exécute un `.txt` chargé par
   `<script src>` depuis `file://` (`fetch()` y est interdit) [O, affirmé pour Chrome ; [?] Firefox].
3. **La page n'est pas écrite par le mod** : elle est livrée dans le mod (`42/media/web/index.html`) et
   reçoit le dossier des données dans l'URL : `file:///…/index.html?d=file:///…/mod_storage/pz_pulse/`.
   Avant 42.20, le mod écrivait la page lui-même ; il dépose encore un `MOVED.txt` pour les anciens favoris [O].
4. **Deux fichiers, deux rythmes** :
   - `heartbeat.txt` est réécrit **à chaque passage**, même au menu principal ou en pause : un compteur
     `beat` figé signifie « jeu fermé », `state` vaut `play`, `dead` ou `nochar` ;
   - `data.txt` n'est réécrit **que si le contenu sérialisé change** (comparaison de la chaîne JSON) ; le
     numéro `seq` du heartbeat dit à la page quand le relire.
5. **Cadence** : la fonction est inscrite sur `OnRenderTick` (qui tourne aussi en pause et au menu, au
   contraire d'`OnTick`) et sur `OnTickEvenPaused` en secours, avec un filtre `getTimestampMs()` qui
   limite l'export à l'intervalle choisi (curseur des options, 500 ms par défaut) [O].

## Données exportées

12 collecteurs, enregistrés dans une table `PC.COLLECTORS = { {key=, fn=}, … }`, chacun appelé sous
`pcall` : un getter cassé par une mise à jour du jeu ne vide qu'un panneau, pas la page [O].

| Clé | Contenu |
|---|---|
| `info` | nom, métier, sexe, poids et tendance, traits, arme favorite, zombies tués, temps de survie |
| `recent` | recettes apprises récemment (comparaison avec une liste de référence) |
| `encumbrance` | charge et niveau de surcharge |
| `health` | santé globale et par partie du corps (saignement, fracture, morsure, bandage…) |
| `protection` | protection des vêtements par partie du corps (morsure, griffure) |
| `clothing`, `weapon`, `quickload` | vêtements portés, arme et état, équipement rapide |
| `bodytemp` | température centrale et par partie |
| `needs` | faim, soif, fatigue, endurance, ennui, stress, panique, douleur, maladie… (12 jauges) |
| `moodles` | 24 moodles avec leur niveau |
| `skills` | niveaux et XP de chaque compétence |

Autres détails :

- Joueur suivi : `getSpecificPlayer(0)`, pas `getPlayer()` : en écran partagé, `getPlayer()` pointe tour à
  tour sur chaque joueur local [O].
- Les arrondis sont choisis pour que la valeur ne change pas à chaque passage, sinon `data.txt` serait
  réécrit en permanence (exemple : température de la peau à 0,1 près) [O].
- Mémoire : `collectgarbage("count")` donne la mémoire de la JVM entière. **Toute autre forme** de
  `collectgarbage` déclenche `System.gc()` [O : `BaseLib.collectgarbage`, non vérifié].

## Extensions (API v1)

Un autre mod ajoute un panneau en insérant **une table** dans le global partagé `PZ_Pulse_EXT` au chargement
du fichier : rien à `require`, donc aucun problème d'ordre de chargement. Champs : `api`, `mod`, `version`,
`id`, `title`, `js`, `css`, `render`, `collect`, `options`, `strings`, `cls` [O].

À `OnGameStart`, `PC.drainExtensions` valide chaque table (raison du refus écrite en clair dans la console),
préfixe l'`id` par l'id du mod (`<mod>__<id>`, pour qu'un mod ne puisse pas écraser la clé `health` d'un
autre), lit le JS et le CSS de l'extension dans **son propre mod** par `getModFileReader`, puis écrit un
`ext_<id>.txt` par extension (le JS est enveloppé dans une fonction appelée aussitôt) [O]. Un collecteur
d'extension qui échoue 10 fois de suite est désactivé pour la session ; un collecteur du mod lui-même ne
l'est jamais, pour ne pas cacher un bug [O].

## Traductions

La page ne peut pas appeler `getText`. Le mod traduit donc **côté jeu** : à `OnGameStart`, il résout chaque
clé de `PC.LANG_KEYS` (≈ 200) dans la langue du joueur et écrit `lang.txt`
(`window.PZ_LANG = {lang:"FR", s:{…}}`), avec seulement les textes différents de l'anglais [O]. Il utilise
`getTextOrNull` plutôt que `getText`, et repasse à l'anglais si la clé manque [O]. L'auteur affirme que
depuis 42.20.1, `getText` supprime tout texte contenant un `%` littéral [O : non vérifié].

## Page d'options et URL

- Page `PZAPI.ModOptions` : champ texte contenant l'URL, bouton « Copy dashboard URL », curseur
  d'intervalle (250 à 2000 ms) [O]. Les id d'options (`path`, `copy`, `rate`) ne doivent jamais changer, sinon
  la valeur enregistrée est perdue ([mod-options.md](mod-options.md)).
- Copie par `Clipboard.setClipboard(url)`, car `openUrl` n'accepte que quelques domaines de The Indie Stone
  (le `file://` est ignoré sans erreur) [O : non vérifié].
- Dossier du mod : `getModInfoByID("PZ_Pulse"):getDir()` [O].
- **Steam en Flatpak** (notre cas) : le jeu croit que `Zomboid/` est dans `~/` alors qu'il est dans
  `~/.var/app/com.valvesoftware.Steam/`. Le mod retrouve le préfixe `.var/app/<app>` dans le chemin du mod
  (`getDir()`) et corrige l'URL des données. Il prévient aussi que le navigateur doit avoir le droit de lire
  ce dossier [O] — **[?]** à vérifier ici, surtout si le navigateur est lui aussi en Flatpak.
- **Proton** : chemins Wine (`C:/users/steamuser/`) détectés, mais non traduits ; un texte explique quoi faire.

## Qualité et sécurité

- **Aucun réseau** : la page ne contient aucune URL `http(s)` (une seule mention, dans un commentaire sur une
  expression régulière), et les deux mots `fetch` sont dans des commentaires. Les données restent sur le disque
  local ; seul `localStorage` du navigateur garde la mise en page.
- Interrupteurs de développement présents, mais désactivés : `CHURN = false` (mesure de la fréquence
  d'écriture), `CORE_FAULT_TEST = false` (collecteur qui échoue exprès).
- Code très défensif et très commenté (chaque contournement explique pourquoi). Le commentaire dépasse souvent
  le code lui-même.
- La page est **générée** (`tools/build_web_assets.py`, cité en tête de la page mais non livré) : le source
  n'est pas lisible tel quel. Elle embarque 637 images PNG, a priori des icônes extraites du jeu (moodles,
  traits, objets).
- Une extension installée par un autre mod exécute son propre JS dans la page. La page s'ouvre en `file://`
  et n'a pas de réseau, donc le risque est limité ; mais c'est du code tiers exécuté hors du jeu.
- Coût disque : une écriture de `heartbeat.txt` par intervalle (deux par seconde par défaut), même au menu.

## Idées à retenir (à réécrire, jamais à copier)

- **Canal de sortie** du jeu vers un autre programme : `ModStorage` + `.txt` relu en boucle. Utile pour un
  outil de débogage externe (par exemple suivre l'état de Vehicle Snap pendant un essai).
- **Pulsation séparée des données** : distingue « jeu fermé », « en menu » et « rien n'a changé ».
- **Écrire seulement si le contenu change**, en comparant la chaîne sérialisée.
- **Chaque lecteur sous `pcall`** avec coupure après N échecs de suite : une mise à jour du jeu ne casse
  qu'une partie du mod.
- **`getSpecificPlayer(0)`** plutôt que `getPlayer()` quand on veut un seul joueur fixe en écran partagé.
- **Choisir une API selon sa présence** (`type(getModStorage) == "function"`) plutôt que selon un numéro de
  version.
