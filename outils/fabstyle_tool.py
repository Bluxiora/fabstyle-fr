#!/usr/bin/env python3
"""Extrait et réinsère les textes de FabStyle (Nintendo DS).

    python3 fabstyle_tool.py extract MaROM.nds dossier/
    python3 fabstyle_tool.py insert  MaROM.nds dossier/ FabStyle_FR.nds

Le dossier contient deux fichiers JSON :
    dialogues.json  messages de Data/Msg/msgsec*.dat
    donnees.json    champs de taille fixe de Data/GameData/*.bin
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import ndspy.rom

ENCODAGE = "cp932"  # Shift-JIS de Microsoft
CODE_JEU = b"THMJ"
REMPLISSAGE = 0xFD

# fichier: (taille d'une fiche, {champ: (position dans la fiche, taille du champ)})
TABLES = {
    "itemdata": (40, {"nom": (4, 25)}),
    "designdata": (44, {"nom": (4, 25)}),
    "dictionarystrdata": (199, {"texte": (0, 198)}),
    "persondata": (176, {"nom": (128, 13), "metier": (141, 33)}),
    "MailData": (292, {"titre": (4, 32), "texte": (36, 256)}),
    "branddata": (56, {"nom": (4, 25), "lecture": (29, 25)}),
    "shopdata": (64, {"nom": (20, 17), "lecture": (37, 25)}),
    "categorydata": (39, {"nom": (0, 33)}),
    "strategydata": (56, {"nom": (16, 17)}),
    "hairstyledata": (38, {"nom": (4, 25)}),
    "haircolordata": (38, {"nom": (4, 25)}),
    "lipcolordata": (38, {"nom": (4, 25)}),
    "eyelashtypedata": (38, {"nom": (4, 25)}),
    "eyeshadowdata": (38, {"nom": (4, 25)}),
    "cheekcolordata": (38, {"nom": (4, 25)}),
    "eyecolordata": (38, {"nom": (4, 25)}),
    "skincolordata": (38, {"nom": (4, 25)}),
}


class Erreur(Exception):
    pass


def encoder(texte, ou):
    try:
        return texte.encode(ENCODAGE)
    except UnicodeEncodeError as e:
        raise Erreur(f"{ou} : le jeu ne connaît pas le caractère {texte[e.start]!r}")


# --- Dialogues : nombre de messages, table d'offsets, puis les messages ---

def lire_messages(data):
    (n,) = struct.unpack_from("<H", data)
    offsets = [*struct.unpack_from(f"<{n}H", data, 2), len(data)]
    return [data[a:b].decode(ENCODAGE) for a, b in zip(offsets, offsets[1:])]


def ecrire_messages(messages, ou):
    blocs = [encoder(m, f"{ou}, message {i}") for i, m in enumerate(messages)]
    offsets, position = [], 2 + 2 * len(blocs)
    for bloc in blocs:
        offsets.append(position)
        position += len(bloc)
    if offsets and offsets[-1] > 0xFFFF:
        raise Erreur(f"{ou} : fichier trop long, les offsets sont limités à 65535")
    return struct.pack(f"<H{len(offsets)}H", len(offsets), *offsets) + b"".join(blocs)


# --- Données : fiches de taille fixe, champs terminés par un zéro ---

def lire_table(data, nom):
    taille, champs = TABLES[nom]
    fiches = []
    for base in range(0, len(data), taille):
        fiche = {}
        for champ, (pos, place) in champs.items():
            brut = data[base + pos : base + pos + place]
            fiche[champ] = brut.split(b"\0", 1)[0].decode(ENCODAGE)
        fiches.append(fiche)
    return fiches


def ecrire_table(data, nom, fiches):
    taille, champs = TABLES[nom]
    if len(fiches) * taille != len(data):
        raise Erreur(f"{nom} : {len(data) // taille} fiches attendues, {len(fiches)} lues")
    data = bytearray(data)
    anciennes = lire_table(bytes(data), nom)
    for i, (fiche, ancienne) in enumerate(zip(fiches, anciennes)):
        for champ, (pos, place) in champs.items():
            if fiche[champ] == ancienne[champ]:
                continue
            brut = encoder(fiche[champ], f"{nom}, fiche {i}, {champ}") + b"\0"
            if len(brut) > place:
                raise Erreur(
                    f"{nom}, fiche {i}, {champ} : {len(brut) - 1} octets, maximum {place - 1}"
                )
            debut = i * taille + pos
            data[debut : debut + place] = brut.ljust(place, bytes([REMPLISSAGE]))
    return bytes(data)


# --- ROM ---

def ouvrir(chemin):
    rom = ndspy.rom.NintendoDSRom.fromFile(chemin)
    if bytes(rom.idCode) != CODE_JEU:
        raise Erreur(f"{chemin} n'est pas FabStyle (code {bytes(rom.idCode)!r})")
    return rom


def fichiers_messages(rom):
    noms = rom.filenames["Data/Msg"].files
    return sorted(n for n in noms if n.startswith("msgsec") and n.endswith(".dat"))


def extraire(rom):
    dialogues = {
        n[:-4]: lire_messages(bytes(rom.getFileByName(f"Data/Msg/{n}")))
        for n in fichiers_messages(rom)
    }
    donnees = {
        n: lire_table(bytes(rom.getFileByName(f"Data/GameData/{n}.bin")), n) for n in TABLES
    }
    return dialogues, donnees


def inserer(rom, dialogues, donnees):
    for nom, messages in dialogues.items():
        chemin = f"Data/Msg/{nom}.dat"
        attendu = len(lire_messages(bytes(rom.getFileByName(chemin))))
        if len(messages) != attendu:
            raise Erreur(f"{nom} : {attendu} messages attendus, {len(messages)} lus")
        rom.setFileByName(chemin, ecrire_messages(messages, nom))
    for nom, fiches in donnees.items():
        chemin = f"Data/GameData/{nom}.bin"
        rom.setFileByName(chemin, ecrire_table(bytes(rom.getFileByName(chemin)), nom, fiches))


def main():
    p = argparse.ArgumentParser(description="Textes de FabStyle (Nintendo DS)")
    sous = p.add_subparsers(dest="commande", required=True)
    e = sous.add_parser("extract", help="extraire les textes d'une ROM")
    e.add_argument("rom")
    e.add_argument("dossier", type=Path)
    i = sous.add_parser("insert", help="insérer les textes dans une copie de la ROM")
    i.add_argument("rom")
    i.add_argument("dossier", type=Path)
    i.add_argument("sortie", type=Path)
    a = p.parse_args()

    try:
        rom = ouvrir(a.rom)
        if a.commande == "extract":
            a.dossier.mkdir(parents=True, exist_ok=True)
            for nom, contenu in zip(("dialogues", "donnees"), extraire(rom)):
                texte = json.dumps(contenu, ensure_ascii=False, indent=1)
                (a.dossier / f"{nom}.json").write_text(texte + "\n", encoding="utf-8")
            print(f"Textes extraits dans {a.dossier}")
        else:
            if a.sortie.exists() and a.sortie.samefile(a.rom):
                raise Erreur("la sortie doit être différente de la ROM d'origine")
            lus = [
                json.loads((a.dossier / f"{n}.json").read_text(encoding="utf-8"))
                for n in ("dialogues", "donnees")
            ]
            inserer(rom, *lus)
            rom.saveToFile(str(a.sortie))
            print(f"ROM créée : {a.sortie}")
    except (Erreur, OSError) as err:
        sys.exit(f"Erreur : {err}")


if __name__ == "__main__":
    main()
