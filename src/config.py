"""Réglages de l'analyseur."""

DOSSIERS_EXCLUS = {".git", "venv", ".venv", "__pycache__"}
FICHIERS_CONFIG = {"requirements.txt"}
TAILLE_SEUIL_DEFAUT = 1024  # octets
SEPARATEURS_VERSION = [
    "==",
    ">=",
    "<=",
    "~=",
    "!=",
    ">",
    "<",
    ";",
    "[",
    "@",
]
FICHIERS_POINT_ENTREE = {"main.py", "__init__.py", "__main__.py", "setup.py"}
