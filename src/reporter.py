"""Génération du rapport d'analyse et export aux formats TXT, JSON et HTML.

Le rapport contient :
• Une présentation générale du projet.
• Les statistiques globales.
• La liste des fichiers Python analysés.
• Les principales classes et fonctions identifiées.
• Les dépendances détectées.
• Les anomalies ou points d'attention relevés.
• Une synthèse des résultats.
"""

import html
import json
from datetime import datetime
from pathlib import Path

from dependencies import ResultatDependances
from parser import Analyse
from structure import ResultatStructure

# Titres affichés pour chaque type d'anomalie (TXT et HTML)
LIBELLES_ANOMALIES = {
    "fichiers_vides": "Fichiers vides",
    "fichiers_illisibles": "Fichiers illisibles",
    "fichiers_inutilises": "Fichiers potentiellement inutilisés",
    "fichiers_volumineux": "Fichiers volumineux (octets)",
    "fichiers_gros": "Fichiers avec beaucoup de code",
    "dossiers_peu_utilises": "Dossiers peu ou pas utilisés",
    "incoherences": "Incohérences d'organisation",
}


# --- Utilitaires -------------------------------------------------------------


def chemin_relatif(chemin: Path, racine: Path) -> str:
    """Renvoie le chemin relatif à la racine, sous forme de texte."""
    return str(chemin.relative_to(racine))


def chemins_relatifs(chemins: list[Path], racine: Path) -> list[str]:
    """Applique chemin_relatif à toute une liste."""
    resultat = []
    for chemin in chemins:
        resultat.append(chemin_relatif(chemin, racine))
    return resultat


def cle_chemin(fichier: dict) -> str:
    """Clé de tri : le chemin du fichier."""
    return fichier["chemin"]


def cle_lignes(bloc: dict) -> int:
    """Clé de tri : le nombre de lignes du bloc."""
    return bloc["lignes"]


# --- Sections du rapport -----------------------------------------------------


def section_presentation(
    racine: Path, structure: ResultatStructure, date: datetime
) -> dict:
    """Nom du projet, chemin, date, fichiers principaux et arborescence."""
    return {
        "nom": racine.name,
        "chemin": str(racine),
        "date": date.strftime("%d/%m/%Y %H:%M"),
        "fichiers_principaux": chemins_relatifs(
            structure["fichiers_principaux"], racine
        ),
        "arborescence": structure["arborescence"],
    }


def section_statistiques(
    scan: dict, analyses: list[Analyse], illisibles: list[tuple[Path, str]]
) -> dict:
    """Statistiques globales : chiffres du scan et totaux calculés sur les analyses."""
    stats = {
        "fichiers_total": scan["nombre_fichiers_total"],
        "fichiers_python": scan["nombre_fichiers_python"],
        "fichiers_analyses": len(analyses),
        "fichiers_illisibles": len(illisibles),
        "sous_dossiers": scan["nombre_sous_dossiers"],
        "taille_totale": scan["taille_totale"],
        "taille_python": scan["taille_totale_python"],
        "lignes_total": 0,
        "lignes_code": 0,
        "commentaires": 0,
        "lignes_vides": 0,
        "fonctions": 0,
        "classes": 0,
        "imports": 0,
    }
    for analyse in analyses:
        stats["lignes_total"] += analyse["nb_lignes"]
        stats["lignes_code"] += analyse["lignes_code"]
        stats["commentaires"] += analyse["commentaires"]
        stats["lignes_vides"] += analyse["vides"]
        stats["fonctions"] += len(analyse["fonctions"])
        stats["classes"] += len(analyse["classes"])
        stats["imports"] += len(analyse["imports"])
    return stats


def section_fichiers(analyses: list[Analyse], racine: Path) -> list[dict]:
    """Un dictionnaire par fichier analysé, trié par chemin."""
    fichiers = []
    for analyse in analyses:
        fichiers.append(
            {
                "chemin": chemin_relatif(analyse["chemin"], racine),
                "lignes_code": analyse["lignes_code"],
                "commentaires": analyse["commentaires"],
                "lignes_vides": analyse["vides"],
                "fonctions": len(analyse["fonctions"]),
                "classes": len(analyse["classes"]),
                "imports": len(analyse["imports"]),
            }
        )
    fichiers.sort(key=cle_chemin)
    return fichiers


def plus_gros_blocs(
    analyses: list[Analyse], racine: Path, type_bloc: str, nombre: int = 5
) -> list[dict]:
    """Top N des fonctions ou des classes de tout le projet.

    type_bloc vaut "fonctions" ou "classes".
    """
    blocs = []
    for analyse in analyses:
        for bloc in analyse[type_bloc]:
            blocs.append(
                {
                    "nom": bloc["nom"],
                    "fichier": chemin_relatif(analyse["chemin"], racine),
                    "lignes": bloc["lignes"],
                }
            )
    blocs.sort(key=cle_lignes, reverse=True)
    return blocs[:nombre]


def section_classes_fonctions(analyses: list[Analyse], racine: Path) -> dict:
    """Principales fonctions et classes : {"fonctions": [...], "classes": [...]}."""
    return {
        "fonctions": plus_gros_blocs(analyses, racine, "fonctions"),
        "classes": plus_gros_blocs(analyses, racine, "classes"),
    }


def section_dependances(dependances: ResultatDependances, racine: Path) -> dict:
    """Dépendances externes, déclarées et déclarées mais non utilisées."""
    requirements = None
    if dependances["chemin_requirements"] is not None:
        requirements = chemin_relatif(dependances["chemin_requirements"], racine)
    return {
        "externes": sorted(dependances["dependances_externes"]),
        "requirements": requirements,
        "declarees": sorted(dependances["dependances_declarees"]),
        "declarees_non_utilisees": sorted(dependances["declarees_non_utilisees"]),
    }


def section_anomalies(
    scan: dict,
    analyses: list[Analyse],
    illisibles: list[tuple[Path, str]],
    dependances: ResultatDependances,
    structure: ResultatStructure,
    racine: Path,
) -> dict:
    """Une liste par type d'anomalie (vides, illisibles, inutilisés, etc.)."""
    vides = []
    for analyse in analyses:
        if analyse["est_vide"]:
            vides.append(chemin_relatif(analyse["chemin"], racine))

    textes_illisibles = []
    for chemin, erreur in illisibles:
        textes_illisibles.append(f"{chemin_relatif(chemin, racine)} ({erreur})")

    return {
        "fichiers_vides": vides,
        "fichiers_illisibles": textes_illisibles,
        "fichiers_inutilises": chemins_relatifs(
            dependances["fichiers_inutilises"], racine
        ),
        "fichiers_volumineux": chemins_relatifs(scan["fichiers_volumineux"], racine),
        "fichiers_gros": chemins_relatifs(structure["fichiers_gros"], racine),
        "dossiers_peu_utilises": chemins_relatifs(
            structure["dossiers_peu_utilises"], racine
        ),
        "incoherences": structure["incoherences"],
    }


def section_synthese(statistiques: dict, anomalies: dict, dependances: dict) -> dict:
    """Chiffres clés et phrases de résumé, à partir des sections déjà calculées."""
    nombre_anomalies = 0
    for liste in anomalies.values():
        nombre_anomalies += len(liste)

    resume = [
        f"{statistiques['fichiers_analyses']} fichiers Python analysés "
        f"sur {statistiques['fichiers_python']}.",
        f"{statistiques['lignes_code']} lignes de code, "
        f"{statistiques['fonctions']} fonctions et {statistiques['classes']} classes.",
        f"{len(dependances['externes'])} dépendance(s) externe(s) détectée(s).",
        f"{nombre_anomalies} point(s) d'attention relevé(s).",
    ]
    return {
        "nombre_anomalies": nombre_anomalies,
        "nombre_dependances_externes": len(dependances["externes"]),
        "resume": resume,
    }


# --- Fonction principale -----------------------------------------------------


def construire_rapport(
    racine: Path,
    scan: dict,
    analyses: list[Analyse],
    illisibles: list[tuple[Path, str]],
    dependances: ResultatDependances,
    structure: ResultatStructure,
    date: datetime | None = None,
) -> dict:
    """Assemble toutes les sections dans un dictionnaire prêt à être exporté."""
    if date is None:
        date = datetime.now()

    statistiques = section_statistiques(scan, analyses, illisibles)
    section_dep = section_dependances(dependances, racine)
    anomalies = section_anomalies(
        scan, analyses, illisibles, dependances, structure, racine
    )

    return {
        "presentation": section_presentation(racine, structure, date),
        "statistiques": statistiques,
        "fichiers": section_fichiers(analyses, racine),
        "classes_fonctions": section_classes_fonctions(analyses, racine),
        "dependances": section_dep,
        "anomalies": anomalies,
        "synthese": section_synthese(statistiques, anomalies, section_dep),
    }


# --- Export JSON -------------------------------------------------------------


def exporter_json(rapport: dict) -> str:
    """Renvoie le rapport au format JSON."""
    return json.dumps(rapport, indent=4, ensure_ascii=False)


# --- Export TXT --------------------------------------------------------------


def titre_txt(texte: str, caractere: str) -> list[str]:
    """Renvoie un titre et sa ligne de soulignement de la même longueur."""
    return [texte, caractere * len(texte)]


def liste_txt(elements: list[str]) -> list[str]:
    """Transforme une liste en lignes à puces ("Aucun" si vide)."""
    result = []
    if not elements:
        result = ["  Aucun"]
    for element in elements:
        result.append(f"  - {element}")

    return result


def exporter_txt(rapport: dict) -> str:
    """Renvoie le rapport au format texte."""
    presentation = rapport["presentation"]
    stats = rapport["statistiques"]
    dep = rapport["dependances"]
    lignes = []

    lignes += titre_txt(f"Rapport d'analyse : {presentation['nom']}", "=")
    lignes.append("")

    lignes += titre_txt("Présentation", "-")
    lignes.append(f"Chemin : {presentation['chemin']}")
    lignes.append(f"Date : {presentation['date']}")
    lignes.append("Fichiers principaux :")
    lignes += liste_txt(presentation["fichiers_principaux"])
    lignes.append("Arborescence :")
    lignes.append(presentation["arborescence"])
    lignes.append("")

    lignes += titre_txt("Statistiques globales", "-")
    lignes.append(
        f"Fichiers : {stats['fichiers_total']} (dont {stats['fichiers_python']} Python)"
    )
    lignes.append(f"Fichiers analysés : {stats['fichiers_analyses']}")
    lignes.append(f"Fichiers illisibles : {stats['fichiers_illisibles']}")
    lignes.append(f"Sous-dossiers : {stats['sous_dossiers']}")
    lignes.append(f"Taille totale : {stats['taille_totale']} octets")
    lignes.append(
        f"Lignes : {stats['lignes_total']} (code {stats['lignes_code']}, "
        f"commentaires {stats['commentaires']}, vides {stats['lignes_vides']})"
    )
    lignes.append(f"Fonctions : {stats['fonctions']}")
    lignes.append(f"Classes : {stats['classes']}")
    lignes.append(f"Imports : {stats['imports']}")
    lignes.append("")

    lignes += titre_txt("Fichiers Python analysés", "-")
    if not rapport["fichiers"]:
        lignes.append("  Aucun")
    for fichier in rapport["fichiers"]:
        lignes.append(
            f"  - {fichier['chemin']} : {fichier['lignes_code']} lignes de code, "
            f"{fichier['fonctions']} fonctions, {fichier['classes']} classes"
        )
    lignes.append("")

    lignes += titre_txt("Principales fonctions et classes", "-")
    for type_bloc in ("fonctions", "classes"):
        lignes.append(f"{type_bloc.capitalize()} :")
        blocs = rapport["classes_fonctions"][type_bloc]
        if not blocs:
            lignes.append("  Aucune")
        for bloc in blocs:
            lignes.append(
                f"  - {bloc['nom']} ({bloc['fichier']}) : {bloc['lignes']} lignes"
            )
    lignes.append("")

    lignes += titre_txt("Dépendances", "-")
    lignes.append("Externes :")
    lignes += liste_txt(dep["externes"])
    lignes.append(f"Fichier requirements : {dep['requirements'] or 'aucun'}")
    lignes.append("Déclarées :")
    lignes += liste_txt(dep["declarees"])
    lignes.append("Déclarées mais non utilisées :")
    lignes += liste_txt(dep["declarees_non_utilisees"])
    lignes.append("")

    lignes += titre_txt("Anomalies et points d'attention", "-")
    for cle, libelle in LIBELLES_ANOMALIES.items():
        lignes.append(f"{libelle} :")
        lignes += liste_txt(rapport["anomalies"][cle])
    lignes.append("")

    lignes += titre_txt("Synthèse", "-")
    for phrase in rapport["synthese"]["resume"]:
        lignes.append(phrase)

    return "\n".join(lignes)


# --- Export HTML -------------------------------------------------------------


def liste_html(elements: list[str]) -> str:
    """Transforme une liste en <ul><li>…</li></ul> échappé ("Aucun" si vide)."""
    result = ""
    if not elements:
        result = "<p>Aucun</p>"
    else:
        items = ""
        for element in elements:
            items += f"<li>{html.escape(element)}</li>"
        result = f"<ul>{items}</ul>"
    return result


def ligne_tableau_html(cellules: list) -> str:
    """Renvoie une ligne <tr> dont chaque cellule est échappée."""
    contenu = ""
    for cellule in cellules:
        contenu += f"<td>{html.escape(str(cellule))}</td>"
    return f"<tr>{contenu}</tr>"


STYLE_HTML = """
body { font-family: Arial, sans-serif; margin: 20px; color: #222; }
h1 { color: #333; }
h2 { color: #555; border-bottom: 1px solid #ddd; padding-bottom: 4px; }
table { border-collapse: collapse; margin-bottom: 16px; }
th, td { border: 1px solid #ddd; padding: 6px 10px; text-align: left; }
th { background-color: #f2f2f2; }
pre { background: #f7f7f7; padding: 10px; }
.anomalie { color: #b00020; }
"""


def exporter_html(rapport: dict) -> str:
    """Renvoie le rapport sous forme de page HTML."""
    presentation = rapport["presentation"]
    stats = rapport["statistiques"]
    dep = rapport["dependances"]
    nom = html.escape(presentation["nom"])
    morceaux = []

    morceaux.append("<h2>Présentation</h2>")
    morceaux.append(f"<p>Chemin : {html.escape(presentation['chemin'])}</p>")
    morceaux.append(f"<p>Date : {html.escape(presentation['date'])}</p>")
    morceaux.append("<h3>Fichiers principaux</h3>")
    morceaux.append(liste_html(presentation["fichiers_principaux"]))
    morceaux.append("<h3>Arborescence</h3>")
    morceaux.append(f"<pre>{html.escape(presentation['arborescence'])}</pre>")

    morceaux.append("<h2>Statistiques globales</h2><table>")
    for libelle, cle in [
        ("Fichiers", "fichiers_total"),
        ("Fichiers Python", "fichiers_python"),
        ("Fichiers analysés", "fichiers_analyses"),
        ("Fichiers illisibles", "fichiers_illisibles"),
        ("Sous-dossiers", "sous_dossiers"),
        ("Taille totale (octets)", "taille_totale"),
        ("Lignes", "lignes_total"),
        ("Lignes de code", "lignes_code"),
        ("Commentaires", "commentaires"),
        ("Lignes vides", "lignes_vides"),
        ("Fonctions", "fonctions"),
        ("Classes", "classes"),
        ("Imports", "imports"),
    ]:
        morceaux.append(ligne_tableau_html([libelle, stats[cle]]))
    morceaux.append("</table>")

    morceaux.append("<h2>Fichiers Python analysés</h2><table>")
    morceaux.append(
        "<tr><th>Fichier</th><th>Lignes de code</th><th>Commentaires</th>"
        "<th>Lignes vides</th><th>Fonctions</th><th>Classes</th><th>Imports</th></tr>"
    )
    for f in rapport["fichiers"]:
        morceaux.append(
            ligne_tableau_html(
                [
                    f["chemin"],
                    f["lignes_code"],
                    f["commentaires"],
                    f["lignes_vides"],
                    f["fonctions"],
                    f["classes"],
                    f["imports"],
                ]
            )
        )
    morceaux.append("</table>")

    morceaux.append("<h2>Principales fonctions et classes</h2>")
    for type_bloc in ("fonctions", "classes"):
        morceaux.append(f"<h3>{type_bloc.capitalize()}</h3><table>")
        morceaux.append("<tr><th>Nom</th><th>Fichier</th><th>Lignes</th></tr>")
        for bloc in rapport["classes_fonctions"][type_bloc]:
            morceaux.append(
                ligne_tableau_html([bloc["nom"], bloc["fichier"], bloc["lignes"]])
            )
        morceaux.append("</table>")

    morceaux.append("<h2>Dépendances</h2>")
    morceaux.append("<h3>Externes</h3>" + liste_html(dep["externes"]))
    morceaux.append(
        f"<p>Fichier requirements : {html.escape(dep['requirements'] or 'aucun')}</p>"
    )
    morceaux.append("<h3>Déclarées</h3>" + liste_html(dep["declarees"]))
    morceaux.append(
        "<h3>Déclarées mais non utilisées</h3>"
        + liste_html(dep["declarees_non_utilisees"])
    )

    morceaux.append("<h2>Anomalies et points d'attention</h2>")
    for cle, libelle in LIBELLES_ANOMALIES.items():
        morceaux.append(f'<h3 class="anomalie">{libelle}</h3>')
        morceaux.append(liste_html(rapport["anomalies"][cle]))

    morceaux.append("<h2>Synthèse</h2>")
    morceaux.append(liste_html(rapport["synthese"]["resume"]))

    corps = "\n".join(morceaux)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Rapport d'analyse : {nom}</title>
<style>{STYLE_HTML}</style>
</head>
<body>
<h1>Rapport d'analyse : {nom}</h1>
{corps}
</body>
</html>"""


EXPORTS = {
    "txt": exporter_txt,
    "json": exporter_json,
    "html": exporter_html,
}


# --- Écriture ----------------------------------------------------------------


def ecrire_rapport(texte: str, chemin_sortie: Path) -> None:
    """Écrit le rapport dans un fichier en UTF-8 (lève OSError en cas d'échec)."""
    with open(chemin_sortie, "w", encoding="utf-8") as fichier:
        fichier.write(texte)
