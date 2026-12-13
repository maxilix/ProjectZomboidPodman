# Emplacements, Workshop et serveur

Références externes : [PZwiki — Creating a flier mod](https://pzwiki.net/wiki/Creating_a_flier_mod)
(disposition Workshop). Marques et version de référence : [README.md](README.md).

## Où le jeu cherche les mods

- Mods locaux (client) : `~/Zomboid/mods/<id>/` ; dossiers Workshop à publier : `~/Zomboid/Workshop/` [C].
  Avec Steam flatpak, `~/Zomboid` est `~/.var/app/com.valvesoftware.Steam/Zomboid` [J].
- Pour tester un mod du dépôt : le copier (ou le lier) dans `<Zomboid>/mods/`, puis **recopier après
  chaque modification** : une copie ne suit pas le dépôt.
- Mods Workshop abonnés (copie locale à étudier) :
  `<Steam>/steamapps/workshop/content/108600/<id Workshop>/mods/<dossier du mod>/` [J].
- Ordre de recherche des dossiers de mods : `workshop,steam,mods` (`modFoldersOrder`) [J] ;
  [?] lequel gagne si un même `id` existe à deux endroits.

## Disposition d'un item Workshop

[T : `<jeu>/Workshop/ModTemplate/`]

```
<Nom>/
├── workshop.txt          # version=1, title=, description= (une ligne par ligne de texte), tags=, visibility=
├── preview.png           # 256×256
└── Contents/mods/<id>/   # le mod (structure : mod-structure.md)
```

Après la première publication, le jeu ajoute l'identifiant Workshop dans `workshop.txt` [C][?].

Une image sous licence à attribution (CC BY, CC BY-SA) utilisée dans le mod doit aussi être créditée dans
la description Workshop.

## Côté serveur

- Fichier `.ini` du serveur (voir `../../CLAUDE.md`, projet PZP) : `WorkshopItems=` (IDs numériques
  Workshop) et `Mods=\<id>;\<autre>` (antislash, F9) ; le serveur ne télécharge les mods qu'au démarrage
  (F11).
- Un mod qui doit tourner sur le serveur ne doit pas dépendre de code `lua/client/`. Un mod purement client
  (options joueur, impulsions appliquées par le client du conducteur) n'a besoin d'aucun code serveur
  ([lua.md](lua.md#écran-partagé-et-multijoueur)).
