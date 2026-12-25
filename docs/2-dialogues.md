# 2. Les dialogues

## Le format

Les fichiers `Data/Msg/msgsec*.dat` contiennent des messages encodés en **Shift-JIS**. Le fichier commence par le nombre de messages, puis la liste de leurs positions, puis les messages eux-mêmes. Les nombres sont codés sur 2 octets.

Chaque message est repéré par un **offset**, c'est-à-dire sa position dans le fichier. Si une phrase change de longueur, tous les offsets suivants changent aussi : il faut les recalculer, sinon le jeu lit au mauvais endroit.

## Les codes de contrôle

Les messages contiennent des codes que le jeu interprète. Il faut les conserver.

| Code | Rôle |
| --- | --- |
| `\n` | Retour à la ligne |
| `\x1bK` … `\x1bH` | Affiche les kana en katakana, puis revient aux hiragana |
| `\x1bC9` … `\x1bC1` | Met un mot en couleur, puis revient à la couleur normale |
| `\x1bh0001` | Lien vers une entrée du glossaire (ici la n° 1, « Academie ») : il fait apparaître le bouton « Glossaire » |
| `\x05\x05\x05` | Pause ou fin de réplique |
| `\x02` | Compteurs et codes de nom |
| `%s` | Texte inséré par le jeu, comme le nom du joueur |

Les codes K et H ne servent qu'au japonais : ils ont disparu avec lui. Les codes de couleur et de glossaire avaient d'abord été retirés faute de connaître leur rôle. Une fois ce rôle compris en comparant les deux ROM, les 1 218 liens ont été remis.

## La taille de la boîte de dialogue

La boîte affiche **3 lignes d'environ 36 caractères**. Au-delà, le texte est coupé ou la ligne ne se voit pas. Les pages trop longues ont été redécoupées, et 252 ont été raccourcies.

## Les signes que la police n'a pas

En demi-largeur, la police contient les lettres, les chiffres et `! & ' , - . / :`. Les autres signes ne s'affichent pas du tout. Il faut leur version pleine largeur : `？`, `（`, `）`, `“`, `”`, `％`, `＋`.

## Le travail

- **Extraction** : `fabstyle_tool.py extract` produit un fichier JSON avec tous les messages.
- **Traduction par lots** : un ou plusieurs fichiers à la fois, avec une ROM regénérée après chaque lot.
- **Mémoire de traduction** : un message identique est traduit une seule fois, puis recopié. Les 16 879 messages se réduisent ainsi à 15 808 messages uniques.
- **Réinsertion** : `fabstyle_tool.py insert` remplace les messages et recalcule les offsets.

```
pip install -r outils/requirements.txt
python3 outils/fabstyle_tool.py insert MaROM.nds traduction/ FabStyle_FR.nds
```

Le script est dans [outils/](../outils/). C'est une version réécrite après la traduction.

## Les choix de traduction

- Des phrases courtes, en gardant le sens et l'histoire.
- Dans les quiz, l'ordre des réponses ne change pas, pour que la bonne réponse reste au même endroit.
- Quand une question porte sur un mot japonais, le mot reste écrit en lettres latines (keigo, kaiseki…).
- Pas d'accents, car le jeu ne les affiche pas.
