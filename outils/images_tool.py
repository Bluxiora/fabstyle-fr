#!/usr/bin/env python3
"""Pipeline Nitro2D (NCGR / NNSTGA / NCLR / NSCR) pour FabStyle (Nintendo DS).

Sous-commandes :
    python3 outils/images_tool.py extract  <ROM.nds> <dossier_png/> [options]
    python3 outils/images_tool.py repack   <ROM_base.nds> <dossier_png/> <ROM_sortie.nds>
    python3 outils/images_tool.py manifest <ROM_JP.nds> [--rom-fr <ROM_FR.nds> | --diff-report <rapport.json>] [-o images/manifest.json]

Conventions :
- Préserve strictement les palettes NCLR / NTGA, la géométrie des tuiles et la compression LZ10.
- Les fichiers .ncgr sont extraits en PNG indexés (mode P, transparence index 0) afin de garantir
  un round-trip sans perte et une réinjection fidèle à la palette NCLR d'origine.
- Les fichiers .nnstga (format NTGA : A3I5, A5I3, PLTT16) conservent leur en-tête de 48 octets
  et leur palette BGR555 intégrée lors de la réinjection.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import struct
import sys
from pathlib import Path
from typing import Any

import ndspy.lz10
import ndspy.rom
from PIL import Image

CODE_JEU = b"THMJ"

# Dossiers exclus des candidats UI (décors 2D plein écran, effets, debug)
DOSSIERS_EXCLUS_UI = ("Data/BgData2D", "Data/Effect")
PREFIXES_EXCLUS_UI = ("Data/debug/",)

NOMS_FORMAT_NTGA = {
    1: "A3I5",
    3: "PLTT16",
    6: "A5I3",
}


class ErreurImage(Exception):
    """Erreur levée par le pipeline Nitro2D."""


# ---------------------------------------------------------------------------
# Utilitaires ROM / NitroFS / LZ10 / Couleurs
# ---------------------------------------------------------------------------

def ouvrir_rom(chemin: str | Path) -> ndspy.rom.NintendoDSRom:
    rom = ndspy.rom.NintendoDSRom.fromFile(str(chemin))
    if bytes(rom.idCode) != CODE_JEU:
        raise ErreurImage(f"{chemin} n'est pas FabStyle (code {bytes(rom.idCode)!r})")
    return rom


def lister_fichiers_rom(rom: ndspy.rom.NintendoDSRom) -> dict[str, int]:
    """Retourne un dictionnaire {chemin_nitrofs: file_id} pour toute la ROM."""
    resultat: dict[str, int] = {}

    def parcourir(dossier: Any, prefixe: str = "") -> None:
        for nom in dossier.files:
            chemin = f"{prefixe}/{nom}" if prefixe else nom
            resultat[chemin] = dossier.idOf(nom)
        for sous_nom, sous_dossier in dossier.folders:
            sous_prefixe = f"{prefixe}/{sous_nom}" if prefixe else sous_nom
            parcourir(sous_dossier, sous_prefixe)

    parcourir(rom.filenames)
    return resultat


def decompresser_si_lz10(brut: bytes, magics_attendus: tuple[bytes, ...]) -> tuple[bytes, bool]:
    """Décompresse un flux LZ10 (entête 0x10) si le résultat correspond à un magic attendu."""
    if len(brut) >= 4 and brut[:4] in magics_attendus:
        return brut, False
    if len(brut) >= 4 and brut[0] == 0x10:
        try:
            decomp = bytes(ndspy.lz10.decompress(brut))
        except Exception as exc:
            raise ErreurImage(f"Échec décompression LZ10 : {exc}") from exc
        if len(decomp) >= 4 and decomp[:4] in magics_attendus:
            return decomp, True
    raise ErreurImage(
        f"En-tête binaire non reconnu ({brut[:4]!r}), attendu parmi {magics_attendus}"
    )


def compresser_si_besoin(data: bytes, etait_compresse: bool, taille_attendue: int) -> bytes:
    """Recompresse en LZ10 si nécessaire et contrôle strictement la taille décompressée."""
    if len(data) != taille_attendue:
        raise ErreurImage(
            f"Taille décompressée modifiée : {len(data)} octets au lieu de {taille_attendue}"
        )
    if not etait_compresse:
        return data
    comp = bytes(ndspy.lz10.compress(data))
    verif = bytes(ndspy.lz10.decompress(comp))
    if len(verif) != taille_attendue:
        raise ErreurImage(
            f"Vérification LZ10 échouée : {len(verif)} octets décompressés au lieu de {taille_attendue}"
        )
    return comp


def bgr555_vers_rgb(val: int) -> tuple[int, int, int]:
    r = ((val & 0x1F) * 255 + 15) // 31
    g = (((val >> 5) & 0x1F) * 255 + 15) // 31
    b = (((val >> 10) & 0x1F) * 255 + 15) // 31
    return (r, g, b)


def palette_plate_pillow(couleurs: list[tuple[int, int, int]]) -> list[int]:
    plate: list[int] = []
    for r, g, b in couleurs[:256]:
        plate.extend((r, g, b))
    if len(plate) < 768:
        plate.extend([0] * (768 - len(plate)))
    return plate


def couleur_plus_proche(
    rgb: tuple[int, int, int],
    palette: list[tuple[int, int, int]],
    debut: int = 0,
) -> int:
    r0, g0, b0 = rgb
    meilleur_idx = debut
    meilleur_dist = 1 << 30
    for idx in range(debut, len(palette)):
        r1, g1, b1 = palette[idx]
        dist = (r0 - r1) * (r0 - r1) + (g0 - g1) * (g0 - g1) + (b0 - b1) * (b0 - b1)
        if dist < meilleur_dist:
            meilleur_dist = dist
            meilleur_idx = idx
            if dist == 0:
                break
    return meilleur_idx


def _puissance_de_deux_sup(n: int) -> int:
    v = max(8, n)
    return 1 << (v - 1).bit_length()


def _longueur_prefixe_commun(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


# ---------------------------------------------------------------------------
# Parseur NCLR (palettes) & appariement automatique
# ---------------------------------------------------------------------------

def parser_nclr(data: bytes) -> dict[str, Any]:
    if len(data) < 40 or data[:4] != b"RLCN" or data[16:20] != b"TTLP":
        raise ErreurImage("Fichier NCLR invalide (signature RLCN/TTLP absente)")
    sec_size, fmt, ext_pal, data_size, data_off = struct.unpack_from("<IIIII", data, 20)
    bpp = 4 if fmt == 3 else 8
    debut_pal = 24 + data_off
    fin_pal = min(len(data), debut_pal + data_size)
    nb_couleurs = (fin_pal - debut_pal) // 2
    couleurs = [
        bgr555_vers_rgb(struct.unpack_from("<H", data, debut_pal + 2 * i)[0])
        for i in range(nb_couleurs)
    ]
    return {
        "bpp": bpp,
        "ext_pal": ext_pal,
        "nb_couleurs": nb_couleurs,
        "couleurs": couleurs,
        "sec_size": sec_size,
    }


def indexer_nclr(
    rom: ndspy.rom.NintendoDSRom, fichiers: dict[str, int]
) -> dict[str, list[dict[str, Any]]]:
    """Indexe tous les .nclr de la ROM par répertoire parent."""
    par_dossier: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for chemin, fid in sorted(fichiers.items()):
        if not chemin.lower().endswith(".nclr"):
            continue
        brut = bytes(rom.files[fid])
        data, _ = decompresser_si_lz10(brut, (b"RLCN",))
        info = parser_nclr(data)
        info["path"] = chemin
        info["stem"] = Path(chemin).stem.lower()
        par_dossier[os.path.dirname(chemin)].append(info)
    return par_dossier


def trouver_meilleur_nclr(
    ncgr_path: str,
    bpp: int,
    nclr_par_dossier: dict[str, list[dict[str, Any]]],
) -> dict[str, Any] | None:
    """Apparie un .ncgr à la palette .nclr la plus pertinente du même dossier."""
    dossier = os.path.dirname(ncgr_path)
    stem = Path(ncgr_path).stem.lower()
    candidats = nclr_par_dossier.get(dossier, [])
    if not candidats:
        return None

    # 1. Correspondance exacte sur le nom de base (insensible à la casse)
    for pal in candidats:
        if pal["stem"] == stem:
            return pal

    # 2. Même bpp, trié par préfixe commun, non-BG, puis richesse de palette
    meme_bpp = [p for p in candidats if p["bpp"] == bpp]
    pool = meme_bpp if meme_bpp else candidats

    def score(pal: dict[str, Any]) -> tuple[int, int, int, str]:
        pstem = pal["stem"]
        pref = _longueur_prefixe_commun(stem, pstem)
        non_bg = 0 if pstem.startswith("bg_") else 1
        return (pref, non_bg, pal["nb_couleurs"], pal["path"])

    return max(pool, key=score)


# ---------------------------------------------------------------------------
# NCGR : décodage & réencodage (tuiles 8x8, 4bpp / 8bpp)
# ---------------------------------------------------------------------------

def parser_ncgr(data: bytes) -> dict[str, Any]:
    if len(data) < 48 or data[:4] != b"RGCN" or data[16:20] != b"RAHC":
        raise ErreurImage("Fichier NCGR invalide (signature RGCN/RAHC absente)")
    sec_size, h_tiles, w_tiles, fmt, map_flag, vram_mode, data_size, data_off = (
        struct.unpack_from("<IHHIIIII", data, 20)
    )
    if fmt not in (3, 4):
        raise ErreurImage(f"Format couleur NCGR non pris en charge : {fmt}")
    if vram_mode != 0:
        raise ErreurImage(f"Mode VRAM NCGR non tuilé ({vram_mode}) non pris en charge")

    bpp = 4 if fmt == 3 else 8
    octets_tuile = 32 if bpp == 4 else 64
    pix_debut = 24 + data_off
    pix_fin = pix_debut + data_size
    if pix_fin > len(data):
        raise ErreurImage(f"Données tuiles NCGR tronquées ({pix_fin} > {len(data)})")
    if data_size % octets_tuile != 0:
        raise ErreurImage(
            f"Taille tuiles NCGR ({data_size}) non multiple de {octets_tuile}"
        )

    nb_tuiles = data_size // octets_tuile
    if w_tiles != 0xFFFF and h_tiles != 0xFFFF:
        grid_w, grid_h = w_tiles, h_tiles
    else:
        grid_w = 16 if nb_tuiles >= 16 else max(1, nb_tuiles)
        grid_h = math.ceil(nb_tuiles / grid_w) if nb_tuiles else 1

    return {
        "w_tiles": w_tiles,
        "h_tiles": h_tiles,
        "grid_w": grid_w,
        "grid_h": grid_h,
        "width": grid_w * 8,
        "height": grid_h * 8,
        "bpp": bpp,
        "fmt": fmt,
        "map_flag": map_flag,
        "octets_tuile": octets_tuile,
        "nb_tuiles": nb_tuiles,
        "pix_debut": pix_debut,
        "pix_fin": pix_fin,
        "data_size": data_size,
        "sec_size": sec_size,
    }


def _sous_palette_nclr(
    nclr_info: dict[str, Any] | None, bpp: int, palette_index: int = 0
) -> list[tuple[int, int, int]]:
    taille = 16 if bpp == 4 else 256
    if nclr_info is None or not nclr_info["couleurs"]:
        return [(i * (255 // max(1, taille - 1)),) * 3 for i in range(taille)]
    couleurs = nclr_info["couleurs"]
    if bpp == 4:
        debut = palette_index * 16
        tranche = couleurs[debut : debut + 16]
        if not tranche:
            tranche = couleurs[:16]
        if len(tranche) < 16:
            tranche = tranche + [(0, 0, 0)] * (16 - len(tranche))
        return tranche
    tranche = couleurs[:256]
    if len(tranche) < 256:
        tranche = tranche + [(0, 0, 0)] * (256 - len(tranche))
    return tranche


def decoder_ncgr_en_image(
    ncgr_data: bytes,
    nclr_info: dict[str, Any] | None,
    palette_index: int = 0,
) -> Image.Image:
    meta = parser_ncgr(ncgr_data)
    grid_w, grid_h = meta["grid_w"], meta["grid_h"]
    w, h = meta["width"], meta["height"]
    bpp = meta["bpp"]
    pix = ncgr_data[meta["pix_debut"] : meta["pix_fin"]]

    indices = bytearray(w * h)
    nb_tuiles = meta["nb_tuiles"]

    if bpp == 4:
        for t in range(nb_tuiles):
            tx = (t % grid_w) * 8
            ty = (t // grid_w) * 8
            base_t = t * 32
            for py in range(8):
                ligne = (ty + py) * w + tx
                base_r = base_t + py * 4
                for px in range(4):
                    b = pix[base_r + px]
                    indices[ligne + px * 2] = b & 0x0F
                    indices[ligne + px * 2 + 1] = (b >> 4) & 0x0F
    else:
        for t in range(nb_tuiles):
            tx = (t % grid_w) * 8
            ty = (t // grid_w) * 8
            base_t = t * 64
            for py in range(8):
                ligne = (ty + py) * w + tx
                base_r = base_t + py * 8
                indices[ligne : ligne + 8] = pix[base_r : base_r + 8]

    img = Image.frombytes("P", (w, h), bytes(indices))
    subpal = _sous_palette_nclr(nclr_info, bpp, palette_index)
    img.putpalette(palette_plate_pillow(subpal))
    img.info["transparency"] = 0
    return img


def encoder_image_en_ncgr(
    img: Image.Image,
    orig_ncgr_data: bytes,
    nclr_info: dict[str, Any] | None,
    palette_index: int = 0,
) -> bytes:
    meta = parser_ncgr(orig_ncgr_data)
    w, h = meta["width"], meta["height"]
    if img.size != (w, h):
        raise ErreurImage(
            f"Dimensions PNG incompatibles pour NCGR : {img.size} au lieu de {(w, h)}"
        )

    bpp = meta["bpp"]
    max_val = 15 if bpp == 4 else 255

    if img.mode == "P":
        raw_idx = img.tobytes()
        if max(raw_idx, default=0) > max_val:
            raise ErreurImage(
                f"Indice palette hors bornes ({max(raw_idx)} > {max_val}) pour NCGR {bpp}bpp"
            )
    else:
        rgba = img.convert("RGBA")
        subpal = _sous_palette_nclr(nclr_info, bpp, palette_index)
        cache: dict[tuple[int, int, int, int], int] = {}
        buf = bytearray(w * h)
        pixels = rgba.getdata()
        debut_opaque = 1 if len(subpal) > 1 else 0
        for i, p in enumerate(pixels):
            idx = cache.get(p)
            if idx is None:
                if p[3] < 128:
                    idx = 0
                else:
                    idx = couleur_plus_proche((p[0], p[1], p[2]), subpal, debut=debut_opaque)
                cache[p] = idx
            buf[i] = idx
        raw_idx = bytes(buf)

    grid_w = meta["grid_w"]
    nb_tuiles = meta["nb_tuiles"]
    out_pix = bytearray(meta["data_size"])

    if bpp == 4:
        for t in range(nb_tuiles):
            tx = (t % grid_w) * 8
            ty = (t // grid_w) * 8
            base_t = t * 32
            for py in range(8):
                ligne = (ty + py) * w + tx
                base_r = base_t + py * 4
                for px in range(4):
                    lo = raw_idx[ligne + px * 2] & 0x0F
                    hi = raw_idx[ligne + px * 2 + 1] & 0x0F
                    out_pix[base_r + px] = lo | (hi << 4)
    else:
        for t in range(nb_tuiles):
            tx = (t % grid_w) * 8
            ty = (t // grid_w) * 8
            base_t = t * 64
            for py in range(8):
                ligne = (ty + py) * w + tx
                base_r = base_t + py * 8
                out_pix[base_r : base_r + 8] = raw_idx[ligne : ligne + 8]

    return (
        orig_ncgr_data[: meta["pix_debut"]]
        + bytes(out_pix)
        + orig_ncgr_data[meta["pix_fin"] :]
    )


# ---------------------------------------------------------------------------
# NSCR : aperçu composé (lecture seule pour planches-contact)
# ---------------------------------------------------------------------------

def composer_apercu_nscr(
    ncgr_data: bytes,
    nscr_data: bytes,
    nclr_info: dict[str, Any] | None,
) -> Image.Image:
    """Assemble un arrière-plan NCGR + NSCR + NCLR en RGBA pour l'inspection visuelle."""
    if len(nscr_data) < 36 or nscr_data[:4] != b"RCSN" or nscr_data[16:20] != b"NRCS":
        return decoder_ncgr_en_image(ncgr_data, nclr_info).convert("RGBA")

    meta = parser_ncgr(ncgr_data)
    bpp = meta["bpp"]
    pix = ncgr_data[meta["pix_debut"] : meta["pix_fin"]]
    nb_tuiles = meta["nb_tuiles"]

    _sec_size, w_px, h_px, _pad, data_size = struct.unpack_from("<IHHII", nscr_data, 20)
    map_w = max(1, w_px // 8)
    map_h = max(1, h_px // 8)
    entrees_off = 36
    nb_entrees = min(map_w * map_h, data_size // 2, (len(nscr_data) - entrees_off) // 2)

    couleurs = nclr_info["couleurs"] if nclr_info else []
    out = bytearray(map_w * 8 * map_h * 8 * 4)
    stride_px = map_w * 8

    for idx_e in range(nb_entrees):
        entree = struct.unpack_from("<H", nscr_data, entrees_off + 2 * idx_e)[0]
        tile_id = entree & 0x3FF
        hflip = (entree >> 10) & 1
        vflip = (entree >> 11) & 1
        pal_id = (entree >> 12) & 0x0F

        if tile_id >= nb_tuiles:
            continue

        tx = (idx_e % map_w) * 8
        ty = (idx_e // map_w) * 8

        if bpp == 4:
            base_t = tile_id * 32
            pal_base = pal_id * 16
            for py in range(8):
                sy = 7 - py if vflip else py
                base_r = base_t + sy * 4
                for px in range(8):
                    sx = 7 - px if hflip else px
                    b = pix[base_r + (sx >> 1)]
                    cidx = (b >> 4) & 0x0F if (sx & 1) else (b & 0x0F)
                    pos = ((ty + py) * stride_px + (tx + px)) * 4
                    if cidx == 0:
                        out[pos : pos + 4] = b"\x00\x00\x00\x00"
                    else:
                        ci = pal_base + cidx
                        r, g, b_c = couleurs[ci] if ci < len(couleurs) else (255, 0, 255)
                        out[pos] = r
                        out[pos + 1] = g
                        out[pos + 2] = b_c
                        out[pos + 3] = 255
        else:
            base_t = tile_id * 64
            for py in range(8):
                sy = 7 - py if vflip else py
                base_r = base_t + sy * 8
                for px in range(8):
                    sx = 7 - px if hflip else px
                    cidx = pix[base_r + sx]
                    pos = ((ty + py) * stride_px + (tx + px)) * 4
                    if cidx == 0:
                        out[pos : pos + 4] = b"\x00\x00\x00\x00"
                    else:
                        r, g, b_c = couleurs[cidx] if cidx < len(couleurs) else (255, 0, 255)
                        out[pos] = r
                        out[pos + 1] = g
                        out[pos + 2] = b_c
                        out[pos + 3] = 255

    return Image.frombytes("RGBA", (map_w * 8, map_h * 8), bytes(out))


# ---------------------------------------------------------------------------
# NNSTGA (format propriétaire NTGA : A3I5, PLTT16, A5I3)
# ---------------------------------------------------------------------------

def parser_nnstga(data: bytes) -> dict[str, Any]:
    if len(data) < 48 or data[:4] != b"NTGA":
        raise ErreurImage("Fichier NNSTGA invalide (signature NTGA absente)")
    (
        _magic,
        fmt,
        sw,
        sh,
        unk10,
        w,
        h,
        tex_off,
        tex_sz,
        u20,
        u24,
        pal_off,
        pal_sz,
    ) = struct.unpack_from("<4sIIIIHHIIIIII", data, 0)

    if fmt not in NOMS_FORMAT_NTGA:
        raise ErreurImage(f"Format NTGA inconnu : {fmt}")
    if tex_off + tex_sz > len(data) or pal_off + pal_sz > len(data):
        raise ErreurImage("Offsets NTGA hors bornes")

    buf_w = max(8 << sw, _puissance_de_deux_sup(w))
    buf_h = max(8 << sh, _puissance_de_deux_sup(h))
    attendu = (buf_w * buf_h // 2) if fmt == 3 else (buf_w * buf_h)
    if attendu != tex_sz:
        buf_h = (tex_sz * 2 // buf_w) if fmt == 3 else (tex_sz // buf_w)
        attendu = (buf_w * buf_h // 2) if fmt == 3 else (buf_w * buf_h)
        if attendu != tex_sz:
            raise ErreurImage(
                f"Dimensions tampon NTGA incohérentes : w={w}, h={h}, tex_sz={tex_sz}, fmt={fmt}"
            )

    nb_couleurs = pal_sz // 2
    palette = [
        bgr555_vers_rgb(struct.unpack_from("<H", data, pal_off + 2 * i)[0])
        for i in range(nb_couleurs)
    ]

    return {
        "fmt": fmt,
        "fmt_nom": NOMS_FORMAT_NTGA[fmt],
        "sw": sw,
        "sh": sh,
        "unk10": unk10,
        "w": w,
        "h": h,
        "buf_w": buf_w,
        "buf_h": buf_h,
        "tex_off": tex_off,
        "tex_sz": tex_sz,
        "u20": u20,
        "u24": u24,
        "pal_off": pal_off,
        "pal_sz": pal_sz,
        "palette": palette,
    }


def decoder_nnstga_en_image(data: bytes) -> Image.Image:
    meta = parser_nnstga(data)
    fmt = meta["fmt"]
    bw, bh = meta["buf_w"], meta["buf_h"]
    tex = data[meta["tex_off"] : meta["tex_off"] + meta["tex_sz"]]
    pal = meta["palette"]

    if fmt == 3:  # PLTT16 (4bpp)
        indices = bytearray(bw * bh)
        for i, b in enumerate(tex):
            indices[i * 2] = b & 0x0F
            indices[i * 2 + 1] = (b >> 4) & 0x0F
        img = Image.frombytes("P", (bw, bh), bytes(indices))
        img.putpalette(palette_plate_pillow(pal))
        img.info["transparency"] = 0
        return img

    rgba = bytearray(bw * bh * 4)
    if fmt == 1:  # A3I5 : 3 bits alpha (0..7) + 5 bits index (0..31)
        for i, b in enumerate(tex):
            idx = b & 0x1F
            a3 = (b >> 5) & 0x07
            a8 = (a3 * 255 + 3) // 7
            r, g, bl = pal[idx] if idx < len(pal) else (0, 0, 0)
            p = i * 4
            rgba[p] = r
            rgba[p + 1] = g
            rgba[p + 2] = bl
            rgba[p + 3] = a8
    elif fmt == 6:  # A5I3 : 5 bits alpha (0..31) + 3 bits index (0..7)
        for i, b in enumerate(tex):
            idx = b & 0x07
            a5 = (b >> 3) & 0x1F
            a8 = (a5 * 255 + 15) // 31
            r, g, bl = pal[idx] if idx < len(pal) else (0, 0, 0)
            p = i * 4
            rgba[p] = r
            rgba[p + 1] = g
            rgba[p + 2] = bl
            rgba[p + 3] = a8

    return Image.frombytes("RGBA", (bw, bh), bytes(rgba))


def encoder_image_en_nnstga(img: Image.Image, orig_data: bytes) -> bytes:
    meta = parser_nnstga(orig_data)
    fmt = meta["fmt"]
    bw, bh = meta["buf_w"], meta["buf_h"]
    if img.size != (bw, bh):
        raise ErreurImage(
            f"Dimensions PNG incompatibles pour NNSTGA : {img.size} au lieu de {(bw, bh)}"
        )

    pal = meta["palette"]
    if fmt == 3:  # PLTT16
        if img.mode == "P":
            raw_idx = img.tobytes()
            if max(raw_idx, default=0) > 15:
                raise ErreurImage(f"Indice palette > 15 pour NTGA PLTT16 ({max(raw_idx)})")
        else:
            rgba = img.convert("RGBA")
            cache: dict[tuple[int, int, int, int], int] = {}
            buf = bytearray(bw * bh)
            debut_opaque = 1 if len(pal) > 1 else 0
            for i, p in enumerate(rgba.getdata()):
                idx = cache.get(p)
                if idx is None:
                    idx = (
                        0
                        if p[3] < 128
                        else couleur_plus_proche((p[0], p[1], p[2]), pal, debut=debut_opaque)
                    )
                    cache[p] = idx
                buf[i] = idx
            raw_idx = bytes(buf)

        out_tex = bytearray(meta["tex_sz"])
        for i in range(meta["tex_sz"]):
            out_tex[i] = (raw_idx[i * 2] & 0x0F) | ((raw_idx[i * 2 + 1] & 0x0F) << 4)
    else:
        rgba = img.convert("RGBA")
        # Associe chaque couleur RGB exacte à son dernier index correspondant pour stabiliser
        # le round-trip sur les pixels transparents (souvent index 31 en A3I5 ou 7 en A5I3).
        rgb_cache: dict[tuple[int, int, int], int] = {}
        for idx, rgb in enumerate(pal):
            rgb_cache[rgb] = idx

        out_tex = bytearray(meta["tex_sz"])
        if fmt == 1:  # A3I5
            for i, (r, g, bl, a) in enumerate(rgba.getdata()):
                a3 = (a * 7 + 127) // 255
                idx = rgb_cache.get((r, g, bl))
                if idx is None:
                    idx = couleur_plus_proche((r, g, bl), pal, debut=0)
                    rgb_cache[(r, g, bl)] = idx
                out_tex[i] = ((a3 & 0x07) << 5) | (idx & 0x1F)
        elif fmt == 6:  # A5I3
            for i, (r, g, bl, a) in enumerate(rgba.getdata()):
                a5 = (a * 31 + 127) // 255
                idx = rgb_cache.get((r, g, bl))
                if idx is None:
                    idx = couleur_plus_proche((r, g, bl), pal, debut=0)
                    rgb_cache[(r, g, bl)] = idx
                out_tex[i] = ((a5 & 0x1F) << 3) | (idx & 0x07)

    return (
        orig_data[: meta["tex_off"]]
        + bytes(out_tex)
        + orig_data[meta["tex_off"] + meta["tex_sz"] :]
    )


# ---------------------------------------------------------------------------
# Helpers métadonnées & filtrage UI
# ---------------------------------------------------------------------------

def est_candidat_ui(chemin: str) -> bool:
    ext = os.path.splitext(chemin)[1].lower()
    if ext not in (".ncgr", ".nnstga"):
        return False
    dossier = os.path.dirname(chemin)
    if dossier in DOSSIERS_EXCLUS_UI:
        return False
    if any(chemin.startswith(pref) for pref in PREFIXES_EXCLUS_UI):
        return False
    return True


def decrire_asset(
    chemin: str,
    rom: ndspy.rom.NintendoDSRom,
    fichiers: dict[str, int],
    lower_map: dict[str, str],
    nclr_par_dossier: dict[str, list[dict[str, Any]]],
    statut: str,
) -> dict[str, Any]:
    brut = bytes(rom.files[fichiers[chemin]])
    ext = os.path.splitext(chemin)[1].lower()
    base = os.path.splitext(chemin)[0]

    if ext == ".ncgr":
        data, comp = decompresser_si_lz10(brut, (b"RGCN",))
        meta = parser_ncgr(data)
        pal = trouver_meilleur_nclr(chemin, meta["bpp"], nclr_par_dossier)
        nscr = lower_map.get((base + ".nscr").lower())
        ncer = lower_map.get((base + ".ncer").lower())
        return {
            "path": chemin,
            "status": statut,
            "format": "ncgr",
            "compressed_lz10": comp,
            "bpp": meta["bpp"],
            "width": meta["width"],
            "height": meta["height"],
            "tiles": meta["nb_tuiles"],
            "nclr": pal["path"] if pal else None,
            "nscr": nscr,
            "ncer": ncer,
        }

    data, comp = decompresser_si_lz10(brut, (b"NTGA",))
    meta = parser_nnstga(data)
    return {
        "path": chemin,
        "status": statut,
        "format": "nnstga",
        "compressed_lz10": comp,
        "ntga_format": meta["fmt_nom"],
        "width": meta["buf_w"],
        "height": meta["buf_h"],
        "declared_width": meta["w"],
        "declared_height": meta["h"],
        "palette_colors": len(meta["palette"]),
        "nclr": None,
        "nscr": None,
        "ncer": None,
    }


# ---------------------------------------------------------------------------
# Sous-commandes CLI : extract, repack, manifest
# ---------------------------------------------------------------------------

def cmd_extract(args: argparse.Namespace) -> None:
    rom = ouvrir_rom(args.rom)
    fichiers = lister_fichiers_rom(rom)
    lower_map = {k.lower(): k for k in fichiers}
    nclr_par_dossier = indexer_nclr(rom, fichiers)

    cibles: list[str]
    if args.manifest:
        man = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        cibles = []
        if args.only_candidates:
            cibles = [item["path"] for item in man.get("candidates", [])]
        elif args.only_translated:
            cibles = [item["path"] for item in man.get("translated", [])]
        else:
            cibles = [item["path"] for item in man.get("translated", [])] + [
                item["path"] for item in man.get("candidates", [])
            ]
    else:
        cibles = [
            p for p in sorted(fichiers)
            if os.path.splitext(p)[1].lower() in (".ncgr", ".nnstga")
        ]

    if args.filter:
        filtres = [f.lower() for f in args.filter]
        cibles = [p for p in cibles if any(f in p.lower() for f in filtres)]

    sortie = Path(args.sortie)
    sortie.mkdir(parents=True, exist_ok=True)

    extraits = 0
    for chemin in cibles:
        if chemin not in fichiers:
            raise ErreurImage(f"Fichier introuvable dans la ROM : {chemin}")
        brut = bytes(rom.files[fichiers[chemin]])
        ext = os.path.splitext(chemin)[1].lower()

        if ext == ".ncgr":
            data, _ = decompresser_si_lz10(brut, (b"RGCN",))
            meta = parser_ncgr(data)
            pal = trouver_meilleur_nclr(chemin, meta["bpp"], nclr_par_dossier)
            if args.preview_nscr:
                nscr_path = lower_map.get((os.path.splitext(chemin)[0] + ".nscr").lower())
                if nscr_path:
                    nscr_raw = bytes(rom.files[fichiers[nscr_path]])
                    nscr_data, _ = decompresser_si_lz10(nscr_raw, (b"RCSN",))
                    img = composer_apercu_nscr(data, nscr_data, pal)
                else:
                    img = decoder_ncgr_en_image(data, pal, palette_index=args.palette_index)
            else:
                img = decoder_ncgr_en_image(data, pal, palette_index=args.palette_index)
        else:
            data, _ = decompresser_si_lz10(brut, (b"NTGA",))
            img = decoder_nnstga_en_image(data)

        dest = sortie / f"{chemin}.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if img.mode == "P":
            img.save(dest, format="PNG", transparency=0)
        else:
            img.save(dest, format="PNG")
        extraits += 1

    print(f"Extraction terminée : {extraits} image(s) PNG écrite(s) dans {sortie}")


def cmd_repack(args: argparse.Namespace) -> None:
    rom = ouvrir_rom(args.rom_base)
    fichiers = lister_fichiers_rom(rom)
    lower_map = {k.lower(): k for k in fichiers}
    nclr_par_dossier = indexer_nclr(rom, fichiers)

    dossier_png = Path(args.dossier_png)
    if not dossier_png.is_dir():
        raise ErreurImage(f"Dossier PNG introuvable : {dossier_png}")

    pngs = sorted(dossier_png.rglob("*.png"))
    if not pngs:
        raise ErreurImage(f"Aucun fichier PNG trouvé dans {dossier_png}")

    reinjectes = 0
    for png_path in pngs:
        rel = png_path.relative_to(dossier_png).as_posix()
        if not rel.lower().endswith(".png"):
            continue
        nitro_rel = rel[:-4]  # retire ".png" -> ex. Data/Title/title_d_000.ncgr
        nitro_path = lower_map.get(nitro_rel.lower())
        if nitro_path is None:
            raise ErreurImage(
                f"Correspondance NitroFS introuvable pour {rel} (attendu : {nitro_rel})"
            )

        ext = os.path.splitext(nitro_path)[1].lower()
        if ext not in (".ncgr", ".nnstga"):
            continue

        fid = fichiers[nitro_path]
        brut = bytes(rom.files[fid])
        with Image.open(png_path) as img:
            img.load()
            if ext == ".ncgr":
                orig_data, comp = decompresser_si_lz10(brut, (b"RGCN",))
                meta = parser_ncgr(orig_data)
                pal = trouver_meilleur_nclr(nitro_path, meta["bpp"], nclr_par_dossier)
                nouv_data = encoder_image_en_ncgr(
                    img, orig_data, pal, palette_index=args.palette_index
                )
            else:
                orig_data, comp = decompresser_si_lz10(brut, (b"NTGA",))
                nouv_data = encoder_image_en_nnstga(img, orig_data)

        nouv_brut = compresser_si_besoin(nouv_data, comp, len(orig_data))
        rom.setFileByName(nitro_path, nouv_brut)
        reinjectes += 1

    sortie = Path(args.rom_sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    rom.saveToFile(str(sortie))
    print(f"Réinjection terminée : {reinjectes} ressource(s) Nitro2D écrite(s) dans {sortie}")


def cmd_manifest(args: argparse.Namespace) -> None:
    rom_jp = ouvrir_rom(args.rom_jp)
    fichiers_jp = lister_fichiers_rom(rom_jp)
    lower_map = {k.lower(): k for k in fichiers_jp}
    nclr_par_dossier = indexer_nclr(rom_jp, fichiers_jp)

    modifies_set: set[str] = set()
    source_diff = ""

    if args.rom_fr:
        rom_fr = ouvrir_rom(args.rom_fr)
        fichiers_fr = lister_fichiers_rom(rom_fr)
        for chemin, fid_jp in fichiers_jp.items():
            ext = os.path.splitext(chemin)[1].lower()
            if ext not in (".ncgr", ".nnstga"):
                continue
            fid_fr = fichiers_fr.get(chemin)
            if fid_fr is not None and bytes(rom_jp.files[fid_jp]) != bytes(rom_fr.files[fid_fr]):
                modifies_set.add(chemin)
        source_diff = f"comparaison directe ROM JP vs {Path(args.rom_fr).name}"
    elif args.diff_report:
        rapport = json.loads(Path(args.diff_report).read_text(encoding="utf-8"))
        for dossier, noms in rapport.get("by_dir_mod_v2", {}).items():
            for nom in noms:
                modifies_set.add(f"{dossier}/{nom}")
        source_diff = f"rapport de diff Nitro2D ({Path(args.diff_report).name})"
    else:
        raise ErreurImage("Indiquez --rom-fr ou --diff-report pour générer le manifeste.")

    ext_nitro2d = {".ncgr", ".ncer", ".nscr", ".nanr", ".nclr", ".nnstga"}
    total_nitro2d = sum(
        1 for p in fichiers_jp if os.path.splitext(p)[1].lower() in ext_nitro2d
    )

    translated_list = []
    candidates_list = []

    for chemin in sorted(fichiers_jp):
        ext = os.path.splitext(chemin)[1].lower()
        if ext not in (".ncgr", ".nnstga"):
            continue
        if chemin in modifies_set:
            translated_list.append(
                decrire_asset(chemin, rom_jp, fichiers_jp, lower_map, nclr_par_dossier, "translated")
            )
        elif est_candidat_ui(chemin):
            candidates_list.append(
                decrire_asset(chemin, rom_jp, fichiers_jp, lower_map, nclr_par_dossier, "candidate")
            )

    manifest = {
        "schema_version": 1,
        "game_code": CODE_JEU.decode("ascii"),
        "source": source_diff,
        "summary": {
            "total_nitro2d": total_nitro2d,
            "translated_count": len(translated_list),
            "candidates_count": len(candidates_list),
            "translated_by_format": dict(
                collections.Counter(item["format"] for item in translated_list)
            ),
            "candidates_by_format": dict(
                collections.Counter(item["format"] for item in candidates_list)
            ),
        },
        "translated": translated_list,
        "candidates": candidates_list,
    }

    sortie = Path(args.output)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Manifeste écrit dans {sortie} : "
        f"{len(translated_list)} traduits, {len(candidates_list)} candidats UI "
        f"(sur {total_nitro2d} ressources Nitro2D)"
    )


def construire_parseur() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Outil CLI Nitro2D (NCGR / NNSTGA) pour FabStyle (NDS)."
    )
    sub = parser.add_subparsers(dest="commande", required=True)

    p_ext = sub.add_parser(
        "extract", help="Extrait les .ncgr et .nnstga d'une ROM NDS vers PNG."
    )
    p_ext.add_argument("rom", help="Chemin vers la ROM .nds source.")
    p_ext.add_argument("sortie", help="Dossier de sortie pour les PNG.")
    p_ext.add_argument(
        "--manifest", help="Chemin vers images/manifest.json pour cibler une sélection."
    )
    grp = p_ext.add_mutually_exclusive_group()
    grp.add_argument(
        "--only-candidates",
        action="store_true",
        help="Avec --manifest : n'extraire que les 175 candidats UI.",
    )
    grp.add_argument(
        "--only-translated",
        action="store_true",
        help="Avec --manifest : n'extraire que les 161 fichiers déjà traduits.",
    )
    p_ext.add_argument(
        "--filter",
        nargs="+",
        help="Filtre(s) de sous-chaîne sur les chemins NitroFS (ex. Data/Title).",
    )
    p_ext.add_argument(
        "--palette-index",
        type=int,
        default=0,
        help="Indice de sous-palette 4bpp (0 par défaut).",
    )
    p_ext.add_argument(
        "--preview-nscr",
        action="store_true",
        help="Compose les NCGR ayant un NSCR en aperçu RGBA (inspection visuelle uniquement).",
    )
    p_ext.set_defaults(func=cmd_extract)

    p_rep = sub.add_parser(
        "repack",
        help="Réinjecte les PNG modifiés dans une ROM NDS en préservant palettes et LZ10.",
    )
    p_rep.add_argument("rom_base", help="ROM .nds de base (ex. ROM déjà patchée).")
    p_rep.add_argument("dossier_png", help="Dossier contenant les PNG (arborescence Data/...).")
    p_rep.add_argument("rom_sortie", help="Chemin de la ROM .nds de sortie.")
    p_rep.add_argument(
        "--palette-index",
        type=int,
        default=0,
        help="Indice de sous-palette 4bpp utilisée lors de l'extraction (0 par défaut).",
    )
    p_rep.set_defaults(func=cmd_repack)

    p_man = sub.add_parser(
        "manifest",
        help="Génère images/manifest.json (161 traduits + 175 candidats UI).",
    )
    p_man.add_argument("rom_jp", help="ROM japonaise originale (.nds).")
    src = p_man.add_mutually_exclusive_group(required=True)
    src.add_argument("--rom-fr", help="ROM française patchée (.nds) pour diff direct.")
    src.add_argument(
        "--diff-report",
        help="Rapport JSON de diff Nitro2D (ex. nitro2d_diff_report.json).",
    )
    p_man.add_argument(
        "-o",
        "--output",
        default="images/manifest.json",
        help="Chemin du manifeste JSON à écrire (défaut : images/manifest.json).",
    )
    p_man.set_defaults(func=cmd_manifest)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construire_parseur()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except ErreurImage as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
