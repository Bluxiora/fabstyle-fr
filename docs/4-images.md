# 4. Les images

Beaucoup de menus ne sont pas du texte mais des **dessins**. Il faut les redessiner. 164 fichiers graphiques ont été modifiés.

## Comment la DS range ses images

Une image est découpée en tuiles de 8 × 8 pixels, réparties entre plusieurs fichiers :

- **NCGR** : les tuiles ;
- **NCER** : la façon d'assembler les tuiles en boutons ;
- **NSCR** : la disposition des tuiles d'un décor de fond ;
- une palette de couleurs.

## La méthode

1. Décompresser le fichier.
2. Reconstituer le bouton à partir du NCER.
3. Repérer le texte japonais avec une reconnaissance de texte, puis relire à l'œil.
4. Effacer le texte et écrire le français avec les couleurs de la palette d'origine.
5. Redécouper en tuiles, recompresser et vérifier que la taille décompressée est la même.

Chaque bouton existe souvent en trois versions (normal, appuyé, grisé) : il faut toutes les refaire.

## Les difficultés

- **Bulles de la carte** : elles utilisent un adressage de tuiles différent. Lues avec la règle habituelle, elles paraissent mélangées.
- **« Juste ! » et « Faux ! »** : le texte est découpé en morceaux qui apparaissent l'un après l'autre. Le français suit le même découpage.
- **Petites étiquettes** : certains noms sont abrégés, comme « Bcp » ou « Intell. ».
- **Texte sur un calque séparé** : certains boutons partagent le même fond. Il faut alors modifier seulement le calque du texte, sinon tous les boutons changent.
- **Fichiers sans palette du même nom** : le placard et le menu de la boutique utilisent la palette d'un autre fichier. Avec la mauvaise, l'image s'affiche en rose vif.
- **Images fixes** : les schémas des cours et les vignettes du tutoriel ne sont pas dans des NCGR mais dans `Data/Still/*.bin`, sous forme de tuiles brutes sans en-tête. Une recherche limitée aux formats graphiques les oublie.
- **Fausses alertes** : la reconnaissance de texte prend parfois des bordures ou des icônes pour du japonais.
