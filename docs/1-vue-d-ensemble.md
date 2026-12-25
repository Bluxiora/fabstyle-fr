# 1. Vue d'ensemble

Une ROM Nintendo DS contient un système de fichiers, un peu comme une clé USB. On peut donc l'ouvrir, modifier certains fichiers et la reconstruire. La bibliothèque Python [ndspy](https://pypi.org/project/ndspy/) sait le faire.

## Où se trouvent les textes

| Emplacement dans la ROM | Contenu | Traité |
| --- | --- | --- |
| `Data/Msg/msgsec*.dat` | Dialogues, cours, quiz, messages système | Oui |
| `Data/GameData/*.bin` | Objets, personnages, boutiques, glossaire, mails | Oui |
| Fichiers graphiques (NCGR, NCER, NSCR…) | Boutons, menus et étiquettes dessinés | Oui |
| `Data/Script/*.eve` | Scripts du jeu, sans texte japonais | Rien à traduire |
| `Data/Voice` | Environ 2 000 clips vocaux (format AHX) | Non |
| `Data/movie/*.mods` | 17 vidéos | Non |

## Les étapes

1. Extraire les textes japonais vers un fichier JSON.
2. Traduire fichier par fichier.
3. Réinsérer le français et recalculer les positions des messages.
4. Traduire les données à taille fixe.
5. Redessiner les images qui contiennent du texte.
6. Reconstruire la ROM et vérifier sa structure.

Le programme du jeu (ARM9 et ARM7) n'est jamais modifié.
