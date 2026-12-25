# Images Nitro2D & Manifeste (`manifest.json`)

Ce dossier recense les ressources graphiques Nitro2D de **FabStyle** (`.ncgr` et `.nnstga` ; aucun fichier `.narc` n'existe dans la ROM) sans stocker aucune image extraite de la ROM dans le dépôt.

## Contenu de `images/manifest.json`

Généré par [`outils/images_tool.py`](../outils/images_tool.py) à partir des `1 226` ressources Nitro2D de la ROM :

| Catégorie | Fichiers | Détail |
| --- | ---: | --- |
| **`translated`** | **161** | `66` `.ncgr` + `95` `.nnstga` déjà modifiés dans `patch/FabStyle_FR.xdelta` |
| **`candidates`** | **175** | `99` `.ncgr` + `76` `.nnstga` UI encore identiques à la ROM JP (hors `Data/BgData2D`, `Data/Effect` et `Data/debug/*`) |

Chaque entrée du manifeste précise :
- le chemin NitroFS exact (`path`), le format (`ncgr` ou `nnstga`) et la compression (`compressed_lz10`),
- les dimensions du tampon graphique (`width` × `height`) et la profondeur couleur (`bpp` 4/8 pour `.ncgr` ; `A3I5` / `A5I3` / `PLTT16` pour `.nnstga`),
- les fichiers compagnons associés automatiquement : palette `.nclr`, tilemap `.nscr` ou cellules OAM `.ncer`.

## Workflow recommandé

```bash
# 1. Extraire les 175 candidats UI en PNG hors du dépôt
python3 outils/images_tool.py extract MaROM_JP.nds ../work_images/raw_candidates \
    --manifest images/manifest.json --only-candidates

# 2. Extraire une ressource déjà traduite depuis une ROM patchée (pour correction)
python3 outils/images_tool.py extract MaROM_FR.nds ../work_images/edit \
    --filter Data/Title/title_d_000.ncgr

# 3. Réinjecter les PNG modifiés dans une copie de la ROM patchée
python3 outils/images_tool.py repack MaROM_FR.nds ../work_images/edit FabStyle_FR_out.nds
```

> **Règle d'or :** pour retoucher une image déjà traduite, toujours repartir d'une ROM déjà patchée (ou du PNG français précédent), jamais de la ROM japonaise d'origine, afin d'éviter toute régression.

Voir [outils/README.md](../outils/README.md) et [docs/4-images.md](../docs/4-images.md).
