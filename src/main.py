"""Lancement de l'analyse depuis le terminal."""

import argparse
from pathlib import Path

from config import TAILLE_SEUIL_DEFAUT
from dependencies import analyser_dependances
from parser import Analyse, parseur
from reporter import EXPORTS, construire_rapport, ecrire_rapport
from scanner import scanner_dossier
from structure import analyser_structure


def lire_arguments() -> argparse.Namespace:
    """Déclare et lit les arguments de la ligne de commande."""
    parser = argparse.ArgumentParser(
        description="Analyse un projet Python et génère un rapport."
    )
    parser.add_argument("chemin_dossier", help="Chemin du dossier à analyser")
    parser.add_argument(
        "--taille_seuil",
        type=int,
        default=TAILLE_SEUIL_DEFAUT,
        help="Seuil des fichiers volumineux, en octets",
    )
    parser.add_argument(
        "--format",
        choices=EXPORTS.keys(),
        default="txt",
        help="Format du rapport (txt, json ou html)",
    )
    parser.add_argument(
        "--sortie",
        help="Fichier où écrire le rapport (sinon, affichage dans le terminal)",
    )
    return parser.parse_args()


def analyser_fichiers(
    fichiers_python: list[Path],
) -> tuple[list[Analyse], list[tuple[Path, str]]]:
    """Analyse chaque fichier Python.

    Renvoie (analyses, illisibles) : un fichier qui ne peut pas être lu
    ou parsé est noté dans illisibles, et l'analyse continue.
    """
    analyses = []
    illisibles = []
    for fichier in fichiers_python:
        try:
            analyses.append(parseur(fichier))
        except (FileNotFoundError, UnicodeDecodeError, SyntaxError) as e:
            illisibles.append((fichier, str(e)))
    return analyses, illisibles


def main() -> None:
    """Enchaîne scan, analyse, dépendances, structure, rapport et export."""
    args = lire_arguments()
    racine = Path(args.chemin_dossier)

    try:
        scan = scanner_dossier(args.chemin_dossier, args.taille_seuil)
    except NotADirectoryError as e:
        print(e)
        return

    analyses, illisibles = analyser_fichiers(scan["fichiers_python"])

    dependances = analyser_dependances(
        scan["fichiers_python"],
        scan["sous_dossiers"],
        scan["fichiers_config"],
        analyses,
    )
    structure = analyser_structure(
        racine,
        scan["fichiers_python"],
        scan["sous_dossiers"],
        scan["autres_fichiers"],
        analyses,
        dependances,
    )

    rapport = construire_rapport(
        racine, scan, analyses, illisibles, dependances, structure
    )
    texte = EXPORTS[args.format](rapport)

    if args.sortie is None:
        print(texte)
    else:
        try:
            ecrire_rapport(texte, Path(args.sortie))
            print(f"Rapport écrit dans {args.sortie}")
        except OSError as e:
            print(f"Impossible d'écrire le rapport : {e}")


if __name__ == "__main__":
    main()
