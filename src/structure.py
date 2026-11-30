"""

 L'application devra examiner l'organisation générale du projet :
• Identifier les fichiers principaux (main.py, __init__.py, etc.).
• Repérer les fichiers contenant beaucoup de code.
• Identifier les répertoires peu ou pas utilisés.
• Identifier les éventuelles incohérences dans l'organisation des fichiers.
• Produire une représentation synthétique de l'arborescence.

"""

from pathlib import Path

from config import FICHIERS_POINT_ENTREE
from parser import Analyse


def fichiers_principaux(fichiers_python: list[Path]) -> list[Path]:
    """Renvoie les fichiers principaux du projet (main.py, __init__.py…)"""
    result = []
    for fichier in fichiers_python:
        if fichier.name in FICHIERS_POINT_ENTREE:
            result.append(fichier)
    return result


def fichiers_gros(analyses: list[Analyse], seuil_lignes: int) -> list[Path]:
    """Renvoie les fichiers dont le nombre de lignes de code dépasse le seuil."""
    chemins = []
    for analyse in analyses:
        if analyse.lignes_code > seuil_lignes:
            chemins.append(analyse.chemin)
    return chemins


def dossiers_peu_utilises(
    sous_dossiers: list[Path], fichiers_python: list[Path]
) -> list[Path]:
    """Renvoie les dossiers qui contiennent 0 ou 1 fichier Python.

    Les fichiers des sous-dossiers sont comptés aussi.
    """

    peu_utilises = []
    for dossier in sous_dossiers:
        fichiers_dans_dossier = [
            fichier for fichier in fichiers_python if dossier in fichier.parents
        ]
        if len(fichiers_dans_dossier) <= 1:
            peu_utilises.append(dossier)
    return peu_utilises
