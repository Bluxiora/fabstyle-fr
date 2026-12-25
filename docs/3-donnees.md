# 3. Les noms, le glossaire et les mails

Les fichiers `Data/GameData/*.bin` fonctionnent autrement que les dialogues : chaque texte occupe un **champ de taille fixe**. On ne peut pas l'agrandir sans décaler tout le reste. La traduction doit donc tenir dans la place d'origine.

| Fichier | Contenu |
| --- | --- |
| `itemdata.bin`, `designdata.bin` | Objets et vêtements |
| `dictionarystrdata.bin` | Glossaire |
| `persondata.bin` | Personnages et métiers |
| `categorydata.bin`, `branddata.bin` | Catégories et marques |
| `shopdata.bin`, `strategydata.bin` | Boutiques et promotions |
| `MailData.bin` | Mails |

Chaque fichier est une suite de fiches de même taille. Par exemple, une fiche de `itemdata.bin` fait 40 octets et le nom commence au 5e. Un texte se termine par un octet `00`, et la place restante est remplie avec des octets `FD`. Les tailles de toutes les fiches sont dans la table `TABLES` de [fabstyle_tool.py](../outils/fabstyle_tool.py).

## La règle

1. Lire le champ et décoder le texte japonais.
2. Écrire une traduction qui tient dans le champ (24 caractères pour les noms d'objets).
3. Vérifier que la taille du fichier n'a pas changé.

Certains noms sont donc abrégés, par exemple « Mauv. rumeur 1 » ou « C. Yoshimura ».

## Un piège

Les mails sont de longs textes sur plusieurs lignes. Un premier passage les avait coupés au mauvais endroit, ce qui mélangeait japonais et français dans un même mail. Il faut traiter le champ entier, pas ligne par ligne.
