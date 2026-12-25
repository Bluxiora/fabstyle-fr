# Installer la traduction

[Télécharger le patch](https://github.com/Bluxiora/fabstyle-fr/raw/main/patch/FabStyle_FR.xdelta) (environ 0,7 Mo)

Le patch contient les différences entre le jeu japonais et la version française : textes, boutons et menus dessinés. Il ne contient pas le jeu. **Il faut avoir sa propre copie de FabStyle.**

## Dans le navigateur (Mac, Windows, Linux)

1. Ouvrir [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
2. « ROM file » : choisir sa copie japonaise, le fichier `.nds` sorti du zip.
3. « Patch file » : choisir `FabStyle_FR.xdelta`.
4. Cliquer sur « Apply patch » et enregistrer le fichier obtenu.

## En ligne de commande

```
xdelta3 -d -s "FabStyle (Japan).nds" FabStyle_FR.xdelta FabStyle_FR.nds
```

## Vérifier les fichiers

| Fichier | Taille | SHA-1 |
| --- | --- | --- |
| ROM japonaise de départ | 268 435 456 octets | `aea593b674b8c463cf1506cce2b4ce122da60f8e` |
| ROM française obtenue | 249 524 936 octets | `387d610a1b9128061f62e8ae3c216b438f8c85dd` |

Sur Mac, la commande `shasum fichier.nds` affiche le SHA-1. Si le patch est refusé, la ROM de départ n'est probablement pas la même.

Le patch a été testé avec xdelta3 et avec le code de Rom Patcher JS : le résultat est identique à la ROM française. Le jeu lui-même n'a pas été testé sur émulateur.
