"""

 L'application devra identifier les dépendances utilisées par le projet :

• Extraction des instructions import et from ... import.
• Recensement des modules utilisés.
• Identification des dépendances externes.
• Comparaison avec les dépendances déclarées dans requirements.txt.
• Identification des dépendances déclarées mais apparemment non utilisées.

"""

import sys
from pathlib import Path
from typing import TypedDict

from config import FICHIERS_POINT_ENTREE, NOMS_IMPORT_PAQUETS, SEPARATEURS_VERSION
from parser import Analyse

# Résultat de l'analyse des dépendances d'un projet.
ResultatDependances = TypedDict(
    "ResultatDependances",
    {
        "fichiers_inutilises": list[Path],
        "dependances_externes": set[str],
        "chemin_requirements": Path | None,
        "dependances_declarees": set[str],
        "declarees_non_utilisees": set[str],
    },
)


def noms_importes(analyses: list[Analyse]) -> set[str]:
    """Renvoie toutes les parties des noms importés (ex. "a.b" donne "a" et "b")."""
    noms = set()
    for analyse in analyses:
        for importe in analyse["imports"]:
            for partie in importe.split("."):
                if partie != "":
                    noms.add(partie)
    return noms


def fichiers_inutilises(
    fichiers_python: list[Path], analyses: list[Analyse]
) -> list[Path]:
    """Renvoie les fichiers Python que le projet n'importe jamais.

    Ignore les points d'entrée et les fichiers de test (test_*).
    """

    importes = noms_importes(analyses)
    inutilises = []
    for fichier in fichiers_python:
        if fichier.name in FICHIERS_POINT_ENTREE:
            continue
        if fichier.name.startswith("test_"):
            continue
        if fichier.stem in importes:
            continue
        if fichier.parent.name in importes:
            continue
        inutilises.append(fichier)
    return inutilises


def modules_utilises(analyses: list[Analyse]) -> set[str]:
    """Renvoie le nom racine de chaque module importé (ex. "os.path" donne "os")."""
    resultat = set()
    for analyse in analyses:
        for importe in analyse["imports"]:
            if importe == ".":
                continue
            nom = importe.split(".")[0]
            resultat.add(nom)
    return resultat


def modules_du_projet(
    fichiers_python: list[Path], sous_dossiers: list[Path]
) -> set[str]:
    """Renvoie les noms des modules locaux : fichiers .py et sous-dossiers du projet."""

    noms = set()
    for fichier in fichiers_python:
        noms.add(fichier.stem)
    for dossier in sous_dossiers:
        noms.add(dossier.name)
    return noms


def dependances_externes(modules: set[str], locaux: set[str]) -> set[str]:
    """Renvoie les modules qui ne font ni partie de la bibliothèque standard ni du projet."""
    externes = set()
    for nom in modules:
        if nom in sys.stdlib_module_names:
            continue
        if nom in locaux:
            continue
        externes.add(nom)
    return externes


def lire_requirements(chemin: Path | None) -> set[str]:
    """Lit requirements.txt et renvoie les noms des paquets déclarés.

    Les noms sont mis en minuscules, les "-" sont remplacés par "_" et les
    versions sont retirées. Renvoie un ensemble vide si le fichier est absent.
    """
    result = set()
    if chemin is not None and chemin.exists():
        with open(chemin, encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if ligne == "" or ligne.startswith("#"):
                    continue
                for sep in SEPARATEURS_VERSION:
                    ligne = ligne.split(sep)[0]
                nom = ligne.strip().lower().replace("-", "_")
                result.add(nom)
    return result


def comparaison_dependances(requirements: set[str], dependances: set[str]) -> set[str]:
    """Renvoie les dépendances déclarées dans requirements.txt mais jamais importées."""

    importees = set()
    for nom in dependances:
        nom = nom.lower().replace("-", "_")
        importees.add(NOMS_IMPORT_PAQUETS.get(nom, nom))
    return requirements - importees


def trouver_requirements(fichiers_config: list[Path]) -> Path | None:
    """Renvoie le chemin de requirements.txt s'il existe, sinon None."""
    result = None
    for fichier in fichiers_config:
        if fichier.name == "requirements.txt":
            result = fichier
            break
    return result


def analyser_dependances(
    fichiers_python: list[Path],
    sous_dossiers: list[Path],
    fichiers_config: list[Path],
    analyses: list[Analyse],
) -> ResultatDependances:
    """Analyse les dépendances du projet et regroupe les résultats.

    Utilise les chemins trouvés par le scanner et les analyses du parser.
    Renvoie un ResultatDependances.
    """

    inutilises = fichiers_inutilises(fichiers_python, analyses)
    utilises = modules_utilises(analyses)
    modules_projet = modules_du_projet(fichiers_python, sous_dossiers)
    dependances_ext = dependances_externes(utilises, modules_projet)
    chemin_requirements = trouver_requirements(fichiers_config)
    dependances_declarees = lire_requirements(chemin_requirements)
    declarees_non_utilisees = comparaison_dependances(
        dependances_declarees, dependances_ext
    )
    return ResultatDependances(
        fichiers_inutilises=inutilises,
        dependances_externes=dependances_ext,
        chemin_requirements=chemin_requirements,
        dependances_declarees=dependances_declarees,
        declarees_non_utilisees=declarees_non_utilisees,
    )
