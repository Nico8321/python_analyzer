"""Point d'entrée du projet de test."""

import os
import sys
from pathlib import Path

import requests

from outils.calcul import addition
import utils


# Constante du programme
URL = "https://example.com"


class Application:
    """Une petite application."""

    def __init__(self, nom):
        self.nom = nom

    def lancer(self):
        # Affiche le nom
        print(self.nom)
        return addition(1, 2)


def main():
    app = Application("test")  # création de l'application
    app.lancer()
    print(os.getcwd(), sys.argv, Path("."), utils.saluer())
    requests.get(URL)


if __name__ == "__main__":
    main()
