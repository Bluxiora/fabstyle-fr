# Traduction

Les textes français, extraits de la ROM traduite.

- `dialogues.json` : les 16 879 messages, rangés par fichier du jeu (`msgsec000` à `msgsec184`).
- `donnees.json` : objets, personnages, boutiques, glossaire, mails, coiffures et maquillages.

## Corriger un texte

- Garder les codes comme `\u0005` ou `\u001b` : le jeu s'en sert pour les pauses et l'affichage.
- `\n` est un retour à la ligne.
- Ne pas ajouter ni supprimer de message : leur ordre compte.
- Ne pas mettre d'accents.
- Rester sous 3 lignes de 36 caractères par page de dialogue.
- Écrire `？ （ ） “ ” ％ ＋` en pleine largeur : les versions ordinaires ne s'affichent pas.

Le texte japonais du jeu n'est pas publié, car il appartient à Koei Tecmo Games. Chacun peut l'extraire de sa propre ROM avec l'outil de la branche `outils`.
