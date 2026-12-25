# 6. La police dans `arm9.bin` et le support des accents

> Analyse statique du binaire `arm9.bin` (ARMv5TE little-endian, base RAM `0x02000000`, décompressé BLZ = `959 736` octets) réalisée avec `capstone`. **Ce document décrit l'architecture constatée et le plan de patch technique (aucun patch n'est encore appliqué à `arm9.bin` ni à `patch/FabStyle_FR.xdelta`).**

## Où se trouve la police du jeu

Contrairement aux jeux Nintendo DS classiques, FabStyle ne contient **aucun fichier `.NFTR`** ni archive `.NARC`. La police est propriétaire (moteur Koei Tecmo) et compilée en dur dans la section `.rodata` d'`arm9.bin` :

| Composant | Adresse RAM | Taille | Format |
| --- | --- | ---: | --- |
| Table de codes demi-chasse | `0x020BBF50` | `71` car. | ASCII : `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789\,&-/:'.!` |
| Bitmaps demi-chasse | `0x020BBF98` | `640` o. | **6×12 px, 1bpp** (`9` octets/glyphe, flux continu MSB en premier) |
| Bitmaps pleine chasse (Shift-JIS) | `0x020BC218` | `74 648` o. | **12×12 px, 1bpp** (`18` octets/glyphe × `4 147` glyphes) |
| Table d'index Shift-JIS | `0x020CE5B0` | `21 088` o. | `uint16_t[10 544]` (`0xFFFF` = absent, `gid` max `4 146`) |

## Fonctionnement du moteur `Font.cpp`

Le module `Font.cpp` regroupe cinq routines clés :
- **`GetPutWH` (`0x02041E74`)**, **`Puts` (`0x02042038`)**, **`PutsSub` (`0x02042A50`)** et le moteur d'affichage progressif des dialogues (**`0x0207B92C`**) classifient tous chaque octet selon la même règle :
  - `[0x81..0x9F]` ou `[0xE0..0xFC]` → caractère Shift-JIS 2 octets, avance de **`+12` px** (`is_half = 0`).
  - `[0x20..0x7F]` ou **`[0xA0..0xDF]`** → caractère 1 octet, avance de **`+6` px** (`is_half = 1`).
- **`DrawGlyph` (`0x02042DB8`)** rend le bitmap 1bpp en 4bpp (avec contour, ombre via `0x020BBF10` et soulignement optionnel à `y + 12` via `\x1bU`/`\x1bu`).
- **`GetGlyphBitmap` (`0x020434C8`)** résout le pointeur du bitmap :
  - En demi-chasse (`is_half == 1`) : accès direct pour `A–Z`, `a–z`, `0–9`, puis boucle linéaire (`0x02043530`–`0x0204354C`) sur le pointeur `[0x02043598]` (`0x020BBF50`) de longueur **`0x47` (71)** (`0x02043548: cmp ip, #0x47`), avant de retourner `[0x0204359C] + idx * 9`.
  - En pleine chasse (`is_half == 0`) : appel à `LookupSJIS` (`0x020433F0`), puis `0x020BC218 + gid * 18`.

## Codes de contrôle des dialogues (`0x02056E4C` & `0x02057164`)

Avant d'arriver dans `Font.cpp`, chaque dialogue passe par le préprocesseur **`0x02057164`** et son répartiteur **`0x02056E4C`** :
- **`\x1bC<d>`**, **`\x1bU`** / **`\x1bu`** : recopiés dans le tampon pour être interprétés au rendu (`PutsSub` @ `0x02042AE0` et boîte de dialogue @ `0x0207BA00`).
- **`\x1bh####`** (`0x02057030`) : consomme 4 chiffres décimaux et enregistre jusqu'à 6 IDs de glossaire (`uint16_t`) dans `[obj+0xE0..0xEA]`.
- **`\x1bK` / `\x1bH` / `\x1bk`** : commandent le mode du décompresseur de kana demi-chasse (`0x02056CD8`).
- **`\x02*`** (`0x02057114`) : résout les variables dynamiques (noms d'objets/marques/boutiques) via le même chemin que `%`.

### Point critique identifié sur `0xA6..0xDF`

Dans le préprocesseur de dialogues à **`0x020571B4`**, tout octet compris dans `[0xA6..0xDF]` est intercepté et envoyé à `0x02056CD8` pour être converti en kana japonais Shift-JIS 2 octets. Pour utiliser cette plage pour les accents français, il faut donc neutraliser ce branchement en un seul mot ARM (`0x020571B4: b #0x20571e8`).

## Stratégie retenue pour les accents français 6×12

Les accents français en **6×12 demi-chasse** (largeur identique aux lettres latines, 1 octet par caractère = zéro surcoût de taille dans `msgsec*.dat` et `GameData`) sont **entièrement faisables** avec une empreinte binaire minimale :

1. **Plage d'octets :** **`0xA1..0xDF`** (octets 1-byte valides en `cp932`, jamais présents dans les textes FR, déjà reconnus en `+6` px par tout `Font.cpp` et par la boîte de dialogue) pour les accents (`é è ê ë à â ä ç ù û ü î ï ô ö œ` + majuscules et `« »`), complétés au besoin par la ponctuation ASCII manquante (`?`, `"`, `(`, `)`, `;`, `+`, `%`) sur ses octets natifs.
2. **Zone mémoire (sans changer la taille d'`arm9.bin`) :** réutilisation des `1 280` derniers octets de la table des bitmaps kanji 12×12 (**`0x020CE0B0`–`0x020CE5B0`**, correspondant aux `71` kanji JIS Niveau 2 `gid 4076..4146`, jamais utilisés en FR — la traduction complète n'utilise que `19` symboles Shift-JIS de `gid <= 85`), en mettant leurs `71` entrées à `0xFFFF` dans `0x020CE5B0` :
   - `0x020CE0B0` (`128` o.) : table de codes étendue (`71` originaux conservés aux indices `0..70` + jusqu'à `57` nouveaux caractères).
   - `0x020CE130` (`1 152` o.) : bitmaps 6×12 1bpp (`128 × 9` o.).
3. **Modifications ASM (4 mots = 16 octets au total) :**
   - `0x02043548` : `cmp ip, #0x47` → `cmp ip, #N` (`N <= 128`, ex. `0x67` pour 103 glyphes).
   - `0x02043598` : pointeur `0x020BBF50` → `0x020CE0B0`.
   - `0x0204359C` : pointeur `0x020BBF98` → `0x020CE130`.
   - `0x020571B4` : `cmp r7, #0xa6` (`0xE35700A6`) → `b #0x20571e8` (`0xEA00000B`).
4. **Impact outils :** ajouter une table de transcodage bijective UTF-8 ↔ `0xA1..0xC2` dans `outils/fabstyle_tool.py` (afin de garder les JSON en UTF-8 accentué lisible), recompresser `arm9.bin` en BLZ (`ndspy.codeCompression`), et activer les accents correspondants dans `outils/qa_linter.py`.
