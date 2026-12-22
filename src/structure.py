"""

 L'application devra examiner l'organisation générale du projet :
• Identifier les fichiers principaux (main.py, __init__.py, etc.).
• Repérer les fichiers contenant beaucoup de code.
• Identifier les répertoires peu ou pas utilisés.
• Identifier les éventuelles incohérences dans l'organisation des fichiers.
• Produire une représentation synthétique de l'arborescence.

"""

from pathlib import Path
from typing import TypedDict

from config import DOSSIERS_EXCLUS, FICHIERS_POINT_ENTREE, SEUIL_LIGNES_CODE
from dependencies import ResultatDependances
from parser import Analyse

# Résultat de l'analyse de la structure d'un projet.
ResultatStructure = TypedDict(
    "ResultatStructure",
    {
        "fichiers_principaux": list[Path],
        "fichiers_gros": list[Path],
        "dossiers_peu_utilises": list[Path],
        "incoherences": list[str],
        "arborescence": str,
    },
)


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
        if analyse["lignes_code"] > seuil_lignes:
            chemins.append(analyse["chemin"])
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


def dossiers_sans_init(
    sous_dossiers: list[Path], fichiers_python: list[Path]
) -> list[Path]:
    """Renvoie les dossiers qui contiennent des .py mais pas de __init__.py."""
    resultat = []
    for dossier in sous_dossiers:
        noms = [f.name for f in fichiers_python if f.parent == dossier]
        if noms and "__init__.py" not in noms:
            resultat.append(dossier)
    return resultat


def tests_mal_ranges(fichiers_python: list[Path]) -> list[Path]:
    """Renvoie les fichiers test_*.py qui ne sont pas dans un dossier tests/."""
    resultat = []
    for fichier in fichiers_python:
        if fichier.name.startswith("test_") and fichier.parent.name not in {
            "tests",
            "test",
        }:
            resultat.append(fichier)
    return resultat


def noms_non_importables(fichiers_python: list[Path]) -> list[Path]:
    """Renvoie les fichiers dont le nom ne peut pas être importé (tiret, chiffre au début…)."""
    resultat = []
    for fichier in fichiers_python:
        if not fichier.stem.isidentifier():
            resultat.append(fichier)
    return resultat


def a_un_readme(racine: Path, autres_fichiers: list[Path]) -> bool:
    """Renvoie True s'il y a un README à la racine du projet."""
    result = False
    for fichier in autres_fichiers:
        if fichier.parent == racine and fichier.name.lower().startswith("readme"):
            result = True
            break
    return result


def incoherences(
    racine: Path,
    fichiers_python: list[Path],
    sous_dossiers: list[Path],
    autres_fichiers: list[Path],
    dependances: ResultatDependances,
) -> list[str]:
    """Renvoie la liste des incohérences d'organisation, sous forme de messages."""
    messages = []
    for dossier in dossiers_sans_init(sous_dossiers, fichiers_python):
        messages.append(f"Dossier sans __init__.py : {dossier}")
    for fichier in tests_mal_ranges(fichiers_python):
        messages.append(f"Test hors d'un dossier tests/ : {fichier}")
    for fichier in noms_non_importables(fichiers_python):
        messages.append(f"Nom de fichier non importable : {fichier}")
    if (
        dependances["dependances_externes"]
        and dependances["chemin_requirements"] is None
    ):
        messages.append("Dépendances externes utilisées mais pas de requirements.txt")
    if not a_un_readme(racine, autres_fichiers):
        messages.append("Pas de README à la racine du projet")
    return messages


def cle_tri(chemin: Path) -> tuple[bool, str]:
    """Clé de tri : les dossiers d'abord, puis l'ordre alphabétique."""
    return (chemin.is_file(), chemin.name.lower())


def lignes_arborescence(dossier: Path, prefixe: str = "") -> list[str]:
    """Renvoie les lignes de l'arbre sous un dossier (fonction récursive)."""
    enfants = []
    for enfant in dossier.iterdir():
        if enfant.name not in DOSSIERS_EXCLUS:
            enfants.append(enfant)
    enfants.sort(key=cle_tri)

    lignes = []
    for i, enfant in enumerate(enfants):
        dernier = i == len(enfants) - 1
        branche = "└── " if dernier else "├── "
        nom = enfant.name + "/" if enfant.is_dir() else enfant.name
        lignes.append(prefixe + branche + nom)
        if enfant.is_dir():
            suite = "    " if dernier else "│   "
            lignes.extend(lignes_arborescence(enfant, prefixe + suite))
    return lignes


def arborescence(racine: Path) -> str:
    """Renvoie une représentation de l'arborescence du projet, sous forme de texte."""
    lignes = [racine.name + "/"] + lignes_arborescence(racine)
    return "\n".join(lignes)


def analyser_structure(
    racine: Path,
    fichiers_python: list[Path],
    sous_dossiers: list[Path],
    autres_fichiers: list[Path],
    analyses: list[Analyse],
    dependances: ResultatDependances,
    seuil_lignes: int = SEUIL_LIGNES_CODE,
) -> ResultatStructure:
    """Analyse l'organisation du projet et regroupe les résultats.

    Utilise les chemins trouvés par le scanner, les analyses du parser
    et le résultat des dépendances. Renvoie un ResultatStructure.
    """
    return ResultatStructure(
        fichiers_principaux=fichiers_principaux(fichiers_python),
        fichiers_gros=fichiers_gros(analyses, seuil_lignes),
        dossiers_peu_utilises=dossiers_peu_utilises(sous_dossiers, fichiers_python),
        incoherences=incoherences(
            racine, fichiers_python, sous_dossiers, autres_fichiers, dependances
        ),
        arborescence=arborescence(racine),
    )
