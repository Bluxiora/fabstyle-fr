# FabStyle en français

Traduction française non officielle de **FabStyle** (ファブスタイル), un jeu Nintendo DS sorti uniquement au Japon.
Ce dépôt explique comment la traduction a été faite, étape par étape.

> **La ROM n'est pas ici et n'y sera pas.** Le jeu appartient à Koei Tecmo Games. Il faut posséder sa propre copie.

## État du dépôt

| Partie | État |
| --- | --- |
| Explication de la méthode | Disponible dans [docs/](docs/) |
| Outil Python pour les textes | Disponible dans [outils/](outils/) |
| Textes français | Disponibles dans [traduction/](traduction/) |
| Scripts de retouche des images | Non publiés, méthode expliquée dans [docs/4-images.md](docs/4-images.md) |
| Patch à appliquer sur sa propre ROM | Disponible dans [patch/](patch/) |

## Ce qui est traduit

- Les 16 879 messages de dialogue, répartis dans 147 fichiers.
- Les noms : 555 objets et vêtements, 282 personnages et métiers, plus les marques, boutiques, coiffures et maquillages.
- Les 304 entrées du glossaire et les mails.
- Les boutons, menus et étiquettes dessinés dans les images.

## Limites connues

- Seul **le début du jeu a été rejoué** sur émulateur (DeSmuME) pour contrôler l'affichage. La suite a été vérifiée dans les fichiers : un défaut d'affichage reste possible.
- Les textes sont **sans accents** : le jeu ne les affiche pas.
- Les voix et les 17 vidéos restent en japonais.
- Les liens vers le glossaire fonctionnent, mais dans 183 messages le mot concerné n'est pas coloré.
- Quelques enseignes de décor restent en japonais.
- Les petites images du tutoriel et les schémas des cours sont encore en japonais (correction en cours).
- Beaucoup de phrases sont raccourcies pour tenir dans les boîtes de dialogue.
- Quelques questions de quiz fondées sur des mots japonais perdent un peu de leur sens.

## La méthode

1. [Vue d'ensemble](docs/1-vue-d-ensemble.md)
2. [Les dialogues](docs/2-dialogues.md)
3. [Les noms, le glossaire et les mails](docs/3-donnees.md)
4. [Les images](docs/4-images.md)
5. [Les vérifications et les erreurs rencontrées](docs/5-verifications.md)

## Jouer en français

1. [Télécharger le patch](https://github.com/Bluxiora/fabstyle-fr/raw/main/patch/FabStyle_FR.xdelta).
2. L'appliquer à sa propre copie du jeu japonais en suivant le [mode d'emploi](patch/README.md).

Pour modifier les textes soi-même, voir l'[outil Python](outils/README.md).

## Les branches

| Branche | Contenu |
| --- | --- |
| `main` | Tout ce qui est prêt : méthode, outil et textes |
| `outils` | Le travail sur l'outil d'extraction et de réinsertion |
| `traduction` | Le travail sur les textes français |
| `images` | Réservée aux futurs scripts pour les images |

## Crédits

Projet de [Bluxiora](https://github.com/Bluxiora). L'analyse de la ROM, le code et la traduction ont été réalisés avec Claude, l'IA d'Anthropic.

Projet de fan, sans lien avec Koei Tecmo Games ni Nintendo.
