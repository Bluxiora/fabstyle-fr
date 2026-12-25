# Outils

`fabstyle_tool.py` extrait les textes de FabStyle et les réinsère dans une copie de la ROM. Il faut Python 3 et sa propre ROM du jeu.

```
pip install -r outils/requirements.txt

# Sortir les textes d'une ROM
python3 outils/fabstyle_tool.py extract MaROM.nds textes/

# Insérer les textes français dans une copie de la ROM
python3 outils/fabstyle_tool.py insert MaROM.nds traduction/ FabStyle_FR.nds
```

L'outil refuse un texte trop long pour sa place, un caractère que le jeu ne connaît pas (comme « é ») ou un nombre de messages incorrect.

## Contrôle qualité (`qa_linter.py` & `glossaire.json`)

`qa_linter.py` vérifie `traduction/dialogues.json` et `traduction/donnees.json` sans dépendance externe (bibliothèque standard Python uniquement) :

```
# Vérification standard (code retour 1 uniquement sur erreur bloquante)
python3 outils/qa_linter.py

# Mode strict : les écarts au glossaire deviennent bloquants
python3 outils/qa_linter.py --strict

# Sortie structurée JSON (utile pour la CI ou les agents IA)
python3 outils/qa_linter.py --json
```

Le linter contrôle :
- **Erreurs bloquantes** : caractères de contrôle interdits (`\x00`, `\t`), balises `\x1bK`/`\x1bH` résiduelles ou `\x1bC*`/`\x1bh*` mal formées, échec d'encodage `cp932`, kana/kanji résiduels et dépassement de taille binaire.
- **Avertissements** : lignes longues (> 40 car. ou monolignes > 35 car., suivi Issue #2) et écarts terminologiques définis dans `outils/glossaire.json`.

## Pipeline images Nitro2D (`images_tool.py`)

`images_tool.py` gère l'extraction, la réinjection et l'inventaire des ressources graphiques Nitro2D (`.ncgr` et `.nnstga` au format `NTGA`, avec décompression/recompression **LZ10** et appariement automatique de la palette `.nclr`). Dépendances : `ndspy` et `Pillow` (inclus dans `outils/requirements.txt`).

```
# Générer le manifeste (161 fichiers déjà traduits + 175 candidats UI)
python3 outils/images_tool.py manifest MaROM_JP.nds --rom-fr MaROM_FR.nds -o images/manifest.json

# Extraire les 175 images UI candidates en PNG
python3 outils/images_tool.py extract MaROM_JP.nds dossier_png/ --manifest images/manifest.json --only-candidates

# Réinjecter les PNG modifiés dans une copie de la ROM (palettes NCLR/NTGA, géométrie et LZ10 préservés)
python3 outils/images_tool.py repack MaROM_FR.nds dossier_png/ FabStyle_FR_img.nds
```

Garde-fous intégrés :
- Les `.ncgr` sont extraits en PNG indexés (`mode P`, transparence sur l'index `0`) pour un round-trip sans perte ; les PNG édités en RVB/RVBA sont strictement quantifiés sur la palette `NCLR` d'origine.
- Les `.nnstga` (`A3I5`, `A5I3`, `PLTT16`) conservent exactement leur en-tête `NTGA` de 48 octets et leur palette BGR555 intégrée.
- Chaque fichier compressé LZ10 est vérifié après recompression (taille décompressée strictement identique à l'original).

Voir aussi [images/README.md](../images/README.md) et [docs/4-images.md](../docs/4-images.md).

## Ce qui a été testé

- Sur la ROM française, extraire puis réinsérer redonne un fichier identique, octet pour octet.
- Si l'on remplace tous les textes par « X » avant de réinsérer le français, tous les dialogues et toutes les données reviennent à l'identique. Seul le remplissage des mails vides change.
- Sur la ROM japonaise d'origine, insérer les textes français donne exactement les mêmes fichiers de textes que dans la ROM française.

Cet outil est une réécriture : les scripts utilisés pendant la traduction n'ont pas été conservés. Il ne modifie pas les images, donc les boutons dessinés restent en japonais. Pour la version complète, utiliser le [patch](../patch/README.md).

Voir [la méthode pour les dialogues](../docs/2-dialogues.md).
