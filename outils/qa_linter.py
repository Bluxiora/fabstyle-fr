#!/usr/bin/env python3
"""Linter QA deterministe pour la traduction francaise de FabStyle (NDS).

Verifie les fichiers JSON de traduction/ (dialogues.json et donnees.json)
sans aucune dependance externe (bibliotheque standard Python uniquement).

Exemples :
    python3 outils/qa_linter.py
    python3 outils/qa_linter.py --strict
    python3 outils/qa_linter.py --json
"""
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ENCODAGE = "cp932"
LIMITE_OFFSET_MSGSEC = 0xFFFF
SEUIL_LIGNE = 40
SEUIL_MONOLIGNE = 35

# Copie des contraintes binaires de outils/fabstyle_tool.py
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

# Plages Unicode japonaises (hiragana, katakana, kanji)
RE_JAPONAIS = re.compile(
    r"[\u3040-\u309F\u30A0-\u30FF\u3400-\u4DBF\u4E00-\u9FFF\uFF65-\uFF9F]"
)

# Codes de controle invisibles a retirer pour mesurer la largeur d'affichage
RE_INVISIBLE = re.compile(
    r"\x1bC[0-9]|\x1bh[0-9]{4}|\x1b[KH]|\x05|\x01S|\x02."
)


@dataclass
class Constat:
    severite: str  # "erreur" | "avertissement"
    categorie: str
    fichier: str
    emplacement: str
    message: str
    extrait: str = ""


def extrait_court(texte: str, limite: int = 80) -> str:
    apercu = repr(texte)
    if len(apercu) > limite:
        return apercu[: limite - 3] + "..."
    return apercu


def verifier_encodage_et_japonais(
    texte: str, fichier: str, emplacement: str, constats: list[Constat]
) -> bytes | None:
    match_jp = RE_JAPONAIS.search(texte)
    if match_jp:
        constats.append(
            Constat(
                severite="erreur",
                categorie="japonais_residuel",
                fichier=fichier,
                emplacement=emplacement,
                message=f"Caractere japonais residuel detecte : {match_jp.group(0)!r}",
                extrait=extrait_court(texte),
            )
        )
    try:
        return texte.encode(ENCODAGE)
    except UnicodeEncodeError as exc:
        constats.append(
            Constat(
                severite="erreur",
                categorie="encodage_cp932",
                fichier=fichier,
                emplacement=emplacement,
                message=f"Caractere non encodable en {ENCODAGE} : {texte[exc.start]!r}",
                extrait=extrait_court(texte),
            )
        )
        return None


def verifier_controles_dialogue(
    texte: str, fichier: str, emplacement: str, constats: list[Constat]
) -> None:
    i = 0
    n = len(texte)
    couleur_ouverte = False
    k_ouvert = 0

    while i < n:
        ch = texte[i]
        code = ord(ch)

        if ch == "\x00":
            constats.append(
                Constat(
                    severite="erreur",
                    categorie="caractere_interdit",
                    fichier=fichier,
                    emplacement=emplacement,
                    message="Octet nul (\\x00) interdit",
                    extrait=extrait_court(texte),
                )
            )
            i += 1
            continue

        if ch == "\t":
            constats.append(
                Constat(
                    severite="erreur",
                    categorie="caractere_interdit",
                    fichier=fichier,
                    emplacement=emplacement,
                    message="Tabulation (\\t) interdite",
                    extrait=extrait_court(texte),
                )
            )
            i += 1
            continue

        if ch == "\x1b":
            reste = texte[i:]
            if reste.startswith("\x1bK"):
                k_ouvert += 1
                constats.append(
                    Constat(
                        severite="erreur",
                        categorie="balise_kh_residuelle",
                        fichier=fichier,
                        emplacement=emplacement,
                        message="Balise \\x1bK residuelle (specifique aux kana japonais)",
                        extrait=extrait_court(texte),
                    )
                )
                i += 2
                continue
            if reste.startswith("\x1bH"):
                if k_ouvert > 0:
                    k_ouvert -= 1
                    msg = "Balise \\x1bH residuelle (specifique aux kana japonais)"
                else:
                    msg = "Balise \\x1bH orpheline (sans \\x1bK prealable)"
                constats.append(
                    Constat(
                        severite="erreur",
                        categorie="balise_kh_residuelle",
                        fichier=fichier,
                        emplacement=emplacement,
                        message=msg,
                        extrait=extrait_court(texte),
                    )
                )
                i += 2
                continue
            if re.match(r"^\x1bC[0-9]", reste):
                couleur = reste[2]
                if couleur in ("1", "6"):
                    if not couleur_ouverte:
                        constats.append(
                            Constat(
                                severite="erreur",
                                categorie="balise_esc_malformee",
                                fichier=fichier,
                                emplacement=emplacement,
                                message=f"Balise de fin de couleur \\x1bC{couleur} sans ouverture",
                                extrait=extrait_court(texte),
                            )
                        )
                    couleur_ouverte = False
                else:
                    couleur_ouverte = True
                i += 3
                continue
            if re.match(r"^\x1bh[0-9]{4}", reste):
                i += 6
                continue

            constats.append(
                Constat(
                    severite="erreur",
                    categorie="balise_esc_malformee",
                    fichier=fichier,
                    emplacement=emplacement,
                    message=f"Sequence ESC mal formee ou inconnue : {reste[:6]!r}",
                    extrait=extrait_court(texte),
                )
            )
            i += 1
            continue

        # Sequences de controle connues du moteur de dialogue
        if ch == "\x02":
            # \x02 est suivi d'un octet parametre (ex. \x02-, \x02(, \x02\x01d, \x02\x14d)
            i += 2 if i + 1 < n else 1
            continue
        if ch in ("\n", "\x05", "\x01"):
            i += 1
            continue

        if code < 0x20 or code == 0x7F:
            constats.append(
                Constat(
                    severite="erreur",
                    categorie="caractere_interdit",
                    fichier=fichier,
                    emplacement=emplacement,
                    message=f"Caractere de controle non autorise : {ch!r} (0x{code:02X})",
                    extrait=extrait_court(texte),
                )
            )
        i += 1

    if k_ouvert > 0:
        constats.append(
            Constat(
                severite="erreur",
                categorie="balise_kh_non_equilibree",
                fichier=fichier,
                emplacement=emplacement,
                message=f"Balise \\x1bK non fermee ({k_ouvert} ouverte(s))",
                extrait=extrait_court(texte),
            )
        )
    if couleur_ouverte:
        constats.append(
            Constat(
                severite="erreur",
                categorie="balise_esc_malformee",
                fichier=fichier,
                emplacement=emplacement,
                message="Balise couleur \\x1bC* non fermee par \\x1bC1 ou \\x1bC6",
                extrait=extrait_court(texte),
            )
        )


def verifier_controles_donnee(
    texte: str, fichier: str, emplacement: str, constats: list[Constat]
) -> None:
    for ch in texte:
        code = ord(ch)
        if ch == "\n":
            continue
        if code < 0x20 or code == 0x7F:
            constats.append(
                Constat(
                    severite="erreur",
                    categorie="caractere_interdit",
                    fichier=fichier,
                    emplacement=emplacement,
                    message=f"Caractere de controle interdit dans GameData : {ch!r} (0x{code:02X})",
                    extrait=extrait_court(texte),
                )
            )
            break


def verifier_longueurs_dialogue(
    texte: str, fichier: str, emplacement: str, constats: list[Constat]
) -> None:
    visible = RE_INVISIBLE.sub("", texte)
    lignes = visible.split("\n")
    if len(lignes) == 1:
        longueur = len(lignes[0])
        if longueur > SEUIL_MONOLIGNE:
            constats.append(
                Constat(
                    severite="avertissement",
                    categorie="longueur_monoligne",
                    fichier=fichier,
                    emplacement=emplacement,
                    message=f"Monoligne de {longueur} car. (> {SEUIL_MONOLIGNE}, voir Issue #2)",
                    extrait=extrait_court(lignes[0]),
                )
            )
    else:
        for idx, ligne in enumerate(lignes, start=1):
            if len(ligne) > SEUIL_LIGNE:
                constats.append(
                    Constat(
                        severite="avertissement",
                        categorie="longueur_ligne",
                        fichier=fichier,
                        emplacement=f"{emplacement} (ligne {idx})",
                        message=f"Ligne de {len(ligne)} car. (> {SEUIL_LIGNE}, voir Issue #2)",
                        extrait=extrait_court(ligne),
                    )
                )


def compiler_glossaire(
    chemin_glossaire: Path,
) -> list[tuple[str, re.Pattern[str], list[str], set[str]]]:
    if not chemin_glossaire.exists():
        return []
    brut = json.loads(chemin_glossaire.read_text(encoding="utf-8"))
    regles: list[tuple[str, re.Pattern[str], list[str], set[str]]] = []
    for entree in brut.get("termes", []):
        canonique = entree["canonique"]
        flags = re.IGNORECASE if entree.get("insensible_casse", False) else 0
        exceptions = entree.get("exceptions", [])
        emplacements_ignores = set(entree.get("emplacements_ignores", []))
        for variante in entree.get("variantes_interdites", []):
            motif = re.compile(rf"\b{re.escape(variante)}\b", flags)
            regles.append((canonique, motif, exceptions, emplacements_ignores))
        for motif_brut in entree.get("variantes_regex", []):
            motif = re.compile(motif_brut, flags)
            regles.append((canonique, motif, exceptions, emplacements_ignores))
    return regles


def verifier_glossaire(
    texte: str,
    fichier: str,
    emplacement: str,
    regles: list[tuple[str, re.Pattern[str], list[str], set[str]]],
    severite_glossaire: str,
    constats: list[Constat],
) -> None:
    visible = RE_INVISIBLE.sub("", texte)
    visible_normalise = re.sub(r"\s+", " ", visible)
    for canonique, motif, exceptions, emplacements_ignores in regles:
        if emplacement in emplacements_ignores:
            continue
        texte_filtre = visible_normalise
        for exc in exceptions:
            texte_filtre = texte_filtre.replace(exc, "")
        match = motif.search(texte_filtre)
        if match:
            constats.append(
                Constat(
                    severite=severite_glossaire,
                    categorie="glossaire",
                    fichier=fichier,
                    emplacement=emplacement,
                    message=f"Ecart terminologique : {match.group(0)!r} -> privilegier {canonique!r}",
                    extrait=extrait_court(visible),
                )
            )


def analyser_dialogues(
    chemin: Path,
    regles_glossaire: list[tuple[str, re.Pattern[str], list[str], set[str]]],
    severite_glossaire: str,
    constats: list[Constat],
) -> dict[str, int]:
    nom_fichier = chemin.name
    dialogues = json.loads(chemin.read_text(encoding="utf-8"))
    nb_fichiers = len(dialogues)
    nb_messages = 0

    for nom_sec, messages in dialogues.items():
        position = 2 + 2 * len(messages)
        dernier_offset = 0
        for idx, msg in enumerate(messages):
            nb_messages += 1
            emplacement = f"{nom_sec}[{idx}]"
            verifier_controles_dialogue(msg, nom_fichier, emplacement, constats)
            brut = verifier_encodage_et_japonais(msg, nom_fichier, emplacement, constats)
            if brut is not None:
                dernier_offset = position
                position += len(brut)
            verifier_longueurs_dialogue(msg, nom_fichier, emplacement, constats)
            verifier_glossaire(
                msg, nom_fichier, emplacement, regles_glossaire, severite_glossaire, constats
            )

        if messages and dernier_offset > LIMITE_OFFSET_MSGSEC:
            constats.append(
                Constat(
                    severite="erreur",
                    categorie="taille_binaire",
                    fichier=nom_fichier,
                    emplacement=nom_sec,
                    message=(
                        f"Depassement d'offset binaire : {dernier_offset} > "
                        f"{LIMITE_OFFSET_MSGSEC} octets"
                    ),
                )
            )

    return {"fichiers_msgsec": nb_fichiers, "messages": nb_messages}


def analyser_donnees(
    chemin: Path,
    regles_glossaire: list[tuple[str, re.Pattern[str], list[str], set[str]]],
    severite_glossaire: str,
    constats: list[Constat],
) -> dict[str, int]:
    nom_fichier = chemin.name
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    nb_tables = len(donnees)
    nb_fiches = 0

    for nom_table, fiches in donnees.items():
        if nom_table not in TABLES:
            constats.append(
                Constat(
                    severite="erreur",
                    categorie="structure_json",
                    fichier=nom_fichier,
                    emplacement=nom_table,
                    message=f"Table inconnue dans fabstyle_tool.py : {nom_table}",
                )
            )
            continue
        _, champs = TABLES[nom_table]
        for idx, fiche in enumerate(fiches):
            nb_fiches += 1
            for champ, (_, place) in champs.items():
                emplacement = f"{nom_table}[{idx}].{champ}"
                if champ not in fiche:
                    constats.append(
                        Constat(
                            severite="erreur",
                            categorie="structure_json",
                            fichier=nom_fichier,
                            emplacement=emplacement,
                            message=f"Champ manquant : {champ}",
                        )
                    )
                    continue
                valeur = fiche[champ]
                verifier_controles_donnee(valeur, nom_fichier, emplacement, constats)
                brut = verifier_encodage_et_japonais(
                    valeur, nom_fichier, emplacement, constats
                )
                if brut is not None and len(brut) + 1 > place:
                    constats.append(
                        Constat(
                            severite="erreur",
                            categorie="taille_binaire",
                            fichier=nom_fichier,
                            emplacement=emplacement,
                            message=(
                                f"Depassement de champ fixe : {len(brut)} octets "
                                f"(maximum {place - 1})"
                            ),
                            extrait=extrait_court(valeur),
                        )
                    )
                verifier_glossaire(
                    valeur,
                    nom_fichier,
                    emplacement,
                    regles_glossaire,
                    severite_glossaire,
                    constats,
                )

    return {"tables": nb_tables, "fiches": nb_fiches}


def formater_rapport_texte(
    constats: list[Constat], stats: dict[str, int], strict: bool
) -> str:
    erreurs = [c for c in constats if c.severite == "erreur"]
    avertissements = [c for c in constats if c.severite == "avertissement"]

    lignes = [
        "=== Rapport QA FabStyle-fr ===",
        (
            f"Analyse : {stats['fichiers_msgsec']} msgsec ({stats['messages']} messages), "
            f"{stats['tables']} tables ({stats['fiches']} fiches)"
        ),
        f"Mode : {'strict (glossaire bloquant)' if strict else 'standard'}",
        f"Erreurs bloquantes : {len(erreurs)} | Avertissements : {len(avertissements)}",
    ]

    if erreurs:
        lignes.append("\n--- ERREURS BLOQUANTES ---")
        for c in erreurs:
            lignes.append(
                f"[ERREUR][{c.categorie}] {c.fichier} :: {c.emplacement} -> {c.message}"
            )
            if c.extrait:
                lignes.append(f"    Extrait : {c.extrait}")

    if avertissements:
        par_cat: dict[str, list[Constat]] = {}
        for c in avertissements:
            par_cat.setdefault(c.categorie, []).append(c)

        lignes.append("\n--- AVERTISSEMENTS (NON BLOQUANTS) ---")
        for cat, items in sorted(par_cat.items()):
            lignes.append(f"  * {cat} : {len(items)}")

        glossaire_items = par_cat.get("glossaire", [])
        if glossaire_items:
            lignes.append("\nDetail des ecarts terminologiques (glossaire) :")
            for c in glossaire_items:
                lignes.append(
                    f"  [WARN][glossaire] {c.fichier} :: {c.emplacement} -> {c.message}"
                )
                if c.extrait:
                    lignes.append(f"      Extrait : {c.extrait}")

    return "\n".join(lignes)


def main() -> int:
    racine_outils = Path(__file__).resolve().parent
    racine_depot = racine_outils.parent

    parser = argparse.ArgumentParser(
        description="Linter QA deterministe pour la traduction FabStyle-fr"
    )
    parser.add_argument(
        "--traduction",
        type=Path,
        default=racine_depot / "traduction",
        help="Dossier contenant dialogues.json et donnees.json (defaut : traduction/)",
    )
    parser.add_argument(
        "--glossaire",
        type=Path,
        default=racine_outils / "glossaire.json",
        help="Chemin du glossaire canonique (defaut : outils/glossaire.json)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Transforme les avertissements du glossaire en erreurs bloquantes",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="sortie_json",
        help="Affiche le rapport au format JSON structure",
    )
    args = parser.parse_args()

    chemin_dialogues = args.traduction / "dialogues.json"
    chemin_donnees = args.traduction / "donnees.json"
    if not chemin_dialogues.exists() or not chemin_donnees.exists():
        sys.stderr.write(
            f"Erreur : dialogues.json ou donnees.json introuvable dans {args.traduction}\n"
        )
        return 1

    regles_glossaire = compiler_glossaire(args.glossaire)
    severite_glossaire = "erreur" if args.strict else "avertissement"

    constats: list[Constat] = []
    stats: dict[str, int] = {}
    stats.update(
        analyser_dialogues(chemin_dialogues, regles_glossaire, severite_glossaire, constats)
    )
    stats.update(
        analyser_donnees(chemin_donnees, regles_glossaire, severite_glossaire, constats)
    )

    erreurs = [c for c in constats if c.severite == "erreur"]
    avertissements = [c for c in constats if c.severite == "avertissement"]

    if args.sortie_json:
        resume_avertissements: dict[str, int] = {}
        for c in avertissements:
            resume_avertissements[c.categorie] = (
                resume_avertissements.get(c.categorie, 0) + 1
            )
        payload = {
            "statut": "echec" if erreurs else "ok",
            "mode_strict": args.strict,
            "statistiques": stats,
            "compteurs": {
                "erreurs": len(erreurs),
                "avertissements": len(avertissements),
                "avertissements_par_categorie": resume_avertissements,
            },
            "erreurs": [asdict(c) for c in erreurs],
            "avertissements": [asdict(c) for c in avertissements],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(formater_rapport_texte(constats, stats, args.strict))

    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
