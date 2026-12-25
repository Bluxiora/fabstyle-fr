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

## Ce qui a été testé

- Sur la ROM française, extraire puis réinsérer redonne un fichier identique, octet pour octet.
- Si l'on remplace tous les textes par « X » avant de réinsérer le français, tous les dialogues et toutes les données reviennent à l'identique. Seul le remplissage des mails vides change.
- Sur la ROM japonaise d'origine, insérer les textes français donne exactement les mêmes fichiers de textes que dans la ROM française.

Cet outil est une réécriture : les scripts utilisés pendant la traduction n'ont pas été conservés. Il ne modifie pas les images, donc les boutons dessinés restent en japonais. Pour la version complète, utiliser le [patch](../patch/README.md).

Voir [la méthode pour les dialogues](../docs/2-dialogues.md).
