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
| Scripts de retouche des images | Non conservés, méthode expliquée dans [docs/4-images.md](docs/4-images.md) |
| Patch à appliquer sur sa propre ROM | À venir |

## Ce qui est traduit

- Les 16 879 messages de dialogue, répartis dans 147 fichiers.
- Les noms : 555 objets et vêtements, 282 personnages et métiers, plus les marques, boutiques, coiffures et maquillages.
- Les 304 entrées du glossaire et les mails.
- Les boutons, menus et étiquettes dessinés dans les images.

## Limites connues

- Le résultat **n'a pas été testé sur émulateur ni sur console** pendant la traduction. Des textes peuvent déborder à l'écran.
- Les textes sont **sans accents** : la police du jeu n'a pas été trouvée, et elle n'en contient probablement pas.
- Les voix et les 17 vidéos restent en japonais.
- Beaucoup de phrases sont raccourcies pour tenir dans les boîtes de dialogue.
- Quelques questions de quiz fondées sur des mots japonais perdent un peu de leur sens.

## La méthode

1. [Vue d'ensemble](docs/1-vue-d-ensemble.md)
2. [Les dialogues](docs/2-dialogues.md)
3. [Les noms, le glossaire et les mails](docs/3-donnees.md)
4. [Les images](docs/4-images.md)
5. [Les vérifications et les erreurs rencontrées](docs/5-verifications.md)

## Essayer

Avec sa propre ROM japonaise :

```
pip install -r outils/requirements.txt
python3 outils/fabstyle_tool.py insert MaROM.nds traduction/ FabStyle_FR.nds
```

On obtient les textes en français. Les boutons et menus dessinés restent en japonais, car l'outil ne modifie pas les images. L'outil n'a pas encore été essayé sur la ROM japonaise.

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
