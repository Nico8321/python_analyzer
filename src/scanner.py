"""
Exploration d'un projet Python.
• Identifier les fichiers Python (.py). [X]
• Recenser les répertoires et sous-répertoires. [X]
• Identifier les fichiers de configuration (requirements.txt, …). [X]
• Calculer le nombre de fichiers et leur taille. [X]
• Identifier les fichiers volumineux. [X]
• Exclure certains répertoires (par exemple .git, venv, __pycache__). [X]
"""

from pathlib import Path

from config import DOSSIERS_EXCLUS, FICHIERS_CONFIG


def est_exclu(chemin: Path, racine: Path) -> bool:
    """Renvoie True si le chemin est dans un dossier exclu."""
    result = False
    for partie in chemin.relative_to(racine).parts:
        if partie in DOSSIERS_EXCLUS:
            result = True
            break
    return result


def trier_chemins(
    chemin_dossier: str,
) -> tuple[list[Path], list[Path], list[Path], list[Path]]:
    """Parcourt le dossier et range chaque chemin dans une seule catégorie.

    Renvoie : (fichiers_python, sous_dossiers, fichiers_config, autres_fichiers).
    """
    racine = Path(chemin_dossier)
    fichiers_python = []
    sous_dossiers = []
    fichiers_config = []
    autres_fichiers = []

    for chemin in racine.rglob("*"):
        if est_exclu(chemin, racine):
            continue
        if chemin.is_dir():
            sous_dossiers.append(chemin)
        elif chemin.suffix == ".py":
            fichiers_python.append(chemin)
        elif chemin.name in FICHIERS_CONFIG:
            fichiers_config.append(chemin)
        else:
            autres_fichiers.append(chemin)

    return fichiers_python, sous_dossiers, fichiers_config, autres_fichiers


def calculer_taille_fichiers(fichiers: list[Path]) -> int:
    """Calcule la taille totale des fichiers, en octets."""
    taille_totale = 0
    for fichier in fichiers:
        taille_totale += fichier.stat().st_size
    return taille_totale


def fichiers_volumineux(fichiers: list[Path], taille_seuil: int) -> list[Path]:
    """Renvoie les fichiers dont la taille dépasse le seuil, en octets."""
    volumineux = []
    for fichier in fichiers:
        if fichier.stat().st_size > taille_seuil:
            volumineux.append(fichier)
    return volumineux


def scanner_dossier(chemin_dossier: str, taille_seuil: int) -> dict:
    """Scanne le dossier et renvoie un résumé de son contenu.

    Lève NotADirectoryError si le chemin n'est pas un dossier existant.
    """
    if not Path(chemin_dossier).is_dir():
        raise NotADirectoryError(f"Dossier introuvable : {chemin_dossier}")

    fichiers_python, sous_dossiers, fichiers_config, autres_fichiers = trier_chemins(
        chemin_dossier
    )
    tous_les_fichiers = fichiers_python + fichiers_config + autres_fichiers

    return {
        # Sous-dossiers
        "sous_dossiers": sous_dossiers,
        "nombre_sous_dossiers": len(sous_dossiers),
        # Fichiers Python
        "fichiers_python": fichiers_python,
        "nombre_fichiers_python": len(fichiers_python),
        "taille_totale_python": calculer_taille_fichiers(fichiers_python),
        # Fichiers de configuration
        "fichiers_config": fichiers_config,
        "nombre_fichiers_config": len(fichiers_config),
        # Autres fichiers
        "autres_fichiers": autres_fichiers,
        "nombre_autres_fichiers": len(autres_fichiers),
        # Tout le projet
        "nombre_fichiers_total": len(tous_les_fichiers),
        "taille_totale": calculer_taille_fichiers(tous_les_fichiers),
        "fichiers_volumineux": fichiers_volumineux(tous_les_fichiers, taille_seuil),
    }
