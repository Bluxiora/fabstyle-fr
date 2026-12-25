# 5. Les vérifications et les erreurs rencontrées

## Ce qui a été vérifié

- La ROM se recharge et son en-tête est valide.
- Le programme du jeu n'a pas changé.
- Les 16 879 messages sont présents et leurs offsets sont valides.
- Plus aucun kana ni kanji dans les dialogues, hors guillemets japonais et espaces pleine largeur.
- Les fichiers de `GameData` gardent leur taille.
- 328 fichiers sur 3 737 ont changé : 147 fichiers de dialogues, 17 fichiers de données et 164 fichiers graphiques.
- Les fichiers graphiques modifiés se décompressent correctement.
- Aucun code de format (`%s`…) n'a été ajouté par rapport au japonais.
- Sur DeSmuME : titre, introduction, choix du nom, création du personnage, tutoriel et ouverture de la boutique.

## Ce qui n'a pas été vérifié

Le jeu n'a pas été rejoué en entier. Après l'ouverture de la boutique, les contrôles portent sur les fichiers et non sur l'écran.

## Les erreurs à éviter

- **Repartir de la mauvaise image.** Un script relisait l'image d'origine au lieu de la version déjà traduite, et effaçait le travail précédent dans huit fichiers. Chaque étape doit partir du résultat de la précédente.
- **Se fier à un scan de texte.** Il ne voit pas le japonais dessiné dans les images.
- **Conclure trop vite.** Des données binaires ressemblent par hasard à du japonais, et l'inverse arrive aussi : il faut regarder.
- **Laisser passer des accents.** Le jeu ne les affiche pas. Un contrôle automatique (`python3 outils/qa_linter.py`) repère les accents, les codes de contrôle corrompus, les dépassements binaires et les écarts au glossaire avant l'insertion.
- **Ne vérifier que les fichiers.** La première version du patch était valide, mais des milliers de pages dépassaient de la boîte de dialogue et les points d'interrogation étaient invisibles. Il faut regarder l'écran du jeu.

## Signaler un problème

Ouvrez une *issue* avec le nom de l'écran et une capture.
