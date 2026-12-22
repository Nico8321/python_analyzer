"""
• Nombre de lignes de code.
• Nombre de commentaires.
• Nombre de lignes vides.
• Nombre de fonctions.
• Nombre de classes.
• Nombre d'importations.
• Identification des fonctions et classes les plus volumineuses.
• Détection des fichiers vides ou potentiellement inutilisés.
L'analyse du code devra s'appuyer notamment sur le module ast de Python.
"""

"""Analyse d'un fichier Python avec ast (structure) et tokenize (commentaires)."""

import ast
import io
import tokenize
from pathlib import Path
from typing import TypedDict

# Une fonction ou une classe, avec sa taille en lignes.
Bloc = TypedDict(
    "Bloc",
    {
        "nom": str,
        "lignes": int,
    },
)


Analyse = TypedDict(
    "Analyse",
    {
        "chemin": Path,
        "nb_lignes": int,
        "lignes_code": int,
        "vides": int,
        "commentaires": int,
        "fonctions": list[Bloc],
        "classes": list[Bloc],
        "imports": list[str],
        "plus_grosse_fonction": Bloc | None,
        "plus_grosse_classe": Bloc | None,
        "est_vide": bool,
    },
)


def taille(bloc: Bloc) -> int:
    """Sert de clé à max() : compare les blocs selon leur nombre de lignes."""
    return bloc["lignes"]


def compter_commentaires(texte: str) -> int:
    """Compte les commentaires # avec tokenize (ast ne les voit pas)."""
    nombre = 0
    jetons = tokenize.generate_tokens(io.StringIO(texte).readline)
    for jeton in jetons:
        if jeton.type == tokenize.COMMENT:
            nombre += 1
    return nombre


def parseur(chemin: Path) -> Analyse:
    """Lit un fichier Python et renvoie son analyse.

    Lève FileNotFoundError, UnicodeDecodeError ou SyntaxError si le fichier
    ne peut pas être lu ou n'est pas du Python valide.
    """
    with open(chemin, encoding="utf-8") as f:
        texte = f.read()
    return analyser_code(chemin, texte)


def analyser_code(chemin: Path, texte: str) -> Analyse:
    """Analyse le texte d'un fichier Python."""
    arbre = ast.parse(texte)  # lève SyntaxError si le code est mal formé

    fonctions = []
    classes = []
    imports = []

    for noeud in ast.walk(arbre):
        if isinstance(noeud, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fonctions.append(
                Bloc(nom=noeud.name, lignes=noeud.end_lineno - noeud.lineno + 1)
            )
        elif isinstance(noeud, ast.ClassDef):
            classes.append(
                Bloc(nom=noeud.name, lignes=noeud.end_lineno - noeud.lineno + 1)
            )
        elif isinstance(noeud, ast.Import):
            for alias in noeud.names:
                imports.append(alias.name)
        elif isinstance(noeud, ast.ImportFrom):
            imports.append(noeud.module or ".")

    lignes = texte.splitlines()
    vides = 0
    lignes_commentaire = 0
    for ligne in lignes:
        propre = ligne.strip()
        if propre == "":
            vides += 1
        elif propre.startswith("#"):
            lignes_commentaire += 1

    return Analyse(
        chemin=chemin,
        nb_lignes=len(lignes),
        lignes_code=len(lignes) - vides - lignes_commentaire,
        vides=vides,
        commentaires=compter_commentaires(texte),
        fonctions=fonctions,
        classes=classes,
        imports=imports,
        plus_grosse_fonction=max(fonctions, key=taille, default=None),
        plus_grosse_classe=max(classes, key=taille, default=None),
        est_vide=texte.strip() == "",
    )
