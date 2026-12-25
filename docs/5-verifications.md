# 5. Les vérifications et les erreurs rencontrées

## Ce qui a été vérifié

- La ROM se recharge et son en-tête est valide.
- Le programme du jeu n'a pas changé.
- Les 16 879 messages sont présents et leurs offsets sont valides.
- Plus aucun kana ni kanji dans les dialogues, hors guillemets japonais et espaces pleine largeur.
- Les fichiers de `GameData` gardent leur taille.
- 313 fichiers sur 3 737 ont changé : 147 fichiers de dialogues, 17 fichiers de données et 149 fichiers graphiques.
- Les fichiers graphiques modifiés se décompressent correctement.

## Ce qui n'a pas été vérifié

Le jeu n'a pas été lancé sur émulateur ni sur console. Ces contrôles portent sur les fichiers, pas sur l'affichage. Des essais sur melonDS ou DeSmuME sont la prochaine étape utile.

## Les erreurs à éviter

- **Repartir de la mauvaise image.** Un script relisait l'image d'origine au lieu de la version déjà traduite, et effaçait le travail précédent dans huit fichiers. Chaque étape doit partir du résultat de la précédente.
- **Se fier à un scan de texte.** Il ne voit pas le japonais dessiné dans les images.
- **Conclure trop vite.** Des données binaires ressemblent par hasard à du japonais, et l'inverse arrive aussi : il faut regarder.
- **Laisser passer des accents.** Ils ne font pas partie de l'ASCII. Un contrôle automatique les repère avant l'insertion.

## Signaler un problème

Ouvrez une *issue* avec le nom de l'écran et une capture.
