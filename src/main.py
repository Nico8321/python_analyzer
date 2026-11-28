"""Lancement de l'analyse depuis le terminal."""

import argparse

from config import TAILLE_SEUIL_DEFAUT
from parser import parseur
from scanner import scanner_dossier


def main() -> None:
    """Lit les arguments, lance le scan et affiche le résultat."""
    parser = argparse.ArgumentParser(
        description="Analyse le contenu d'un dossier Python."
    )
    parser.add_argument("chemin_dossier", help="Chemin du dossier à analyser")
    parser.add_argument(
        "--taille_seuil",
        type=int,
        default=TAILLE_SEUIL_DEFAUT,
        help="Seuil des fichiers volumineux, en octets",
    )
    args = parser.parse_args()

    try:
        resultat = scanner_dossier(args.chemin_dossier, args.taille_seuil)
    except NotADirectoryError as e:
        print(e)
        return

    # Affichage provisoire, en attendant reporter.py
    for cle, valeur in resultat.items():
        if isinstance(valeur, list):
            print(f"{cle} :")
            for chemin in valeur:
                print(f"        - {chemin}")
        else:
            print(f"{cle} : {valeur}")
    for fichier in resultat["fichiers_python"]:
        try:
            print(parseur(fichier))
        except (FileNotFoundError, UnicodeDecodeError, SyntaxError) as e:
            print(f"Fichier illisible : {fichier} ({e})")


if __name__ == "__main__":
    main()
