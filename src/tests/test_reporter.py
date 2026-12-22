import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from dependencies import ResultatDependances
from parser import Analyse, Bloc
from reporter import (
    EXPORTS,
    chemin_relatif,
    chemins_relatifs,
    construire_rapport,
    ecrire_rapport,
    exporter_html,
    exporter_json,
    exporter_txt,
    liste_html,
    liste_txt,
    plus_gros_blocs,
    section_anomalies,
    section_dependances,
    section_fichiers,
    section_statistiques,
    section_synthese,
    titre_txt,
)
from structure import ResultatStructure

RACINE = Path("projet")
DATE = datetime(2026, 1, 15, 10, 30)


def creer_analyse(
    nom: str,
    lignes_code: int = 0,
    fonctions: list[Bloc] | None = None,
    classes: list[Bloc] | None = None,
    imports: list[str] | None = None,
    est_vide: bool = False,
) -> Analyse:
    """Crée une Analyse factice pour un fichier du projet."""
    return Analyse(
        chemin=RACINE / nom,
        nb_lignes=lignes_code + 2,
        lignes_code=lignes_code,
        vides=1,
        commentaires=1,
        fonctions=fonctions or [],
        classes=classes or [],
        imports=imports or [],
        plus_grosse_fonction=None,
        plus_grosse_classe=None,
        est_vide=est_vide,
    )


def creer_scan(fichiers_volumineux: list[Path] | None = None) -> dict:
    """Crée un dictionnaire de scan factice."""
    return {
        "nombre_fichiers_total": 4,
        "nombre_fichiers_python": 3,
        "nombre_sous_dossiers": 1,
        "taille_totale": 500,
        "taille_totale_python": 300,
        "fichiers_volumineux": fichiers_volumineux or [],
    }


def creer_dependances(
    externes: set[str] | None = None,
    declarees: set[str] | None = None,
    non_utilisees: set[str] | None = None,
    chemin_requirements: Path | None = None,
    fichiers_inutilises: list[Path] | None = None,
) -> ResultatDependances:
    """Crée un ResultatDependances factice."""
    return ResultatDependances(
        fichiers_inutilises=fichiers_inutilises or [],
        dependances_externes=externes or set(),
        chemin_requirements=chemin_requirements,
        dependances_declarees=declarees or set(),
        declarees_non_utilisees=non_utilisees or set(),
    )


def creer_structure(incoherences: list[str] | None = None) -> ResultatStructure:
    """Crée un ResultatStructure factice."""
    return ResultatStructure(
        fichiers_principaux=[RACINE / "main.py"],
        fichiers_gros=[],
        dossiers_peu_utilises=[],
        incoherences=incoherences or [],
        arborescence="projet/\n└── main.py",
    )


def creer_rapport() -> dict:
    """Construit un rapport complet à partir de données factices."""
    analyses = [
        creer_analyse(
            "main.py", 10, fonctions=[Bloc(nom="main", lignes=8)], imports=["os"]
        ),
        creer_analyse("vide.py", est_vide=True),
    ]
    illisibles = [(RACINE / "casse.py", "invalid syntax")]
    dependances = creer_dependances(
        externes={"requests"},
        declarees={"requests", "flask"},
        non_utilisees={"flask"},
        chemin_requirements=RACINE / "requirements.txt",
    )
    return construire_rapport(
        RACINE,
        creer_scan(),
        analyses,
        illisibles,
        dependances,
        creer_structure(["Pas de README à la racine du projet"]),
        DATE,
    )


class TestCheminsRelatifs(unittest.TestCase):
    def test_chemin_relatif(self):
        self.assertEqual(
            chemin_relatif(Path("projet/src/main.py"), RACINE), "src/main.py"
        )

    def test_chemins_relatifs(self):
        chemins = [Path("projet/a.py"), Path("projet/src/b.py")]
        self.assertEqual(chemins_relatifs(chemins, RACINE), ["a.py", "src/b.py"])

    def test_chemins_relatifs_liste_vide(self):
        self.assertEqual(chemins_relatifs([], RACINE), [])


class TestSectionStatistiques(unittest.TestCase):
    def test_additionne_les_analyses(self):
        analyses = [
            creer_analyse(
                "a.py", 10, fonctions=[Bloc(nom="f", lignes=3)], imports=["os"]
            ),
            creer_analyse(
                "b.py",
                5,
                fonctions=[Bloc(nom="g", lignes=2)],
                classes=[Bloc(nom="C", lignes=4)],
            ),
        ]
        stats = section_statistiques(creer_scan(), analyses, [])
        self.assertEqual(stats["lignes_code"], 15)
        self.assertEqual(stats["fonctions"], 2)
        self.assertEqual(stats["classes"], 1)
        self.assertEqual(stats["imports"], 1)
        self.assertEqual(stats["fichiers_analyses"], 2)

    def test_reprend_les_chiffres_du_scan(self):
        stats = section_statistiques(creer_scan(), [], [])
        self.assertEqual(stats["fichiers_total"], 4)
        self.assertEqual(stats["taille_totale"], 500)

    def test_compte_les_illisibles(self):
        illisibles = [(RACINE / "casse.py", "erreur")]
        stats = section_statistiques(creer_scan(), [], illisibles)
        self.assertEqual(stats["fichiers_illisibles"], 1)


class TestSectionFichiers(unittest.TestCase):
    def test_trie_par_chemin(self):
        analyses = [creer_analyse("b.py"), creer_analyse("a.py")]
        fichiers = section_fichiers(analyses, RACINE)
        self.assertEqual([f["chemin"] for f in fichiers], ["a.py", "b.py"])

    def test_compte_fonctions_et_classes(self):
        analyses = [
            creer_analyse(
                "a.py", fonctions=[Bloc(nom="f", lignes=1), Bloc(nom="g", lignes=1)]
            )
        ]
        fichier = section_fichiers(analyses, RACINE)[0]
        self.assertEqual(fichier["fonctions"], 2)
        self.assertEqual(fichier["classes"], 0)


class TestPlusGrosBlocs(unittest.TestCase):
    def test_trie_du_plus_gros_au_plus_petit(self):
        analyses = [
            creer_analyse(
                "a.py",
                fonctions=[Bloc(nom="petite", lignes=2), Bloc(nom="grosse", lignes=20)],
            ),
            creer_analyse("b.py", fonctions=[Bloc(nom="moyenne", lignes=10)]),
        ]
        blocs = plus_gros_blocs(analyses, RACINE, "fonctions")
        self.assertEqual([b["nom"] for b in blocs], ["grosse", "moyenne", "petite"])
        self.assertEqual(blocs[1]["fichier"], "b.py")

    def test_limite_au_nombre_demande(self):
        fonctions = [Bloc(nom=f"f{i}", lignes=i) for i in range(10)]
        analyses = [creer_analyse("a.py", fonctions=fonctions)]
        self.assertEqual(len(plus_gros_blocs(analyses, RACINE, "fonctions", 3)), 3)

    def test_classes(self):
        analyses = [creer_analyse("a.py", classes=[Bloc(nom="C", lignes=5)])]
        blocs = plus_gros_blocs(analyses, RACINE, "classes")
        self.assertEqual(blocs[0]["nom"], "C")

    def test_aucune_analyse(self):
        self.assertEqual(plus_gros_blocs([], RACINE, "fonctions"), [])


class TestSectionDependances(unittest.TestCase):
    def test_transforme_les_sets_en_listes_triees(self):
        deps = creer_dependances(externes={"requests", "flask"})
        section = section_dependances(deps, RACINE)
        self.assertEqual(section["externes"], ["flask", "requests"])

    def test_chemin_requirements_relatif(self):
        deps = creer_dependances(chemin_requirements=RACINE / "requirements.txt")
        self.assertEqual(
            section_dependances(deps, RACINE)["requirements"], "requirements.txt"
        )

    def test_sans_requirements(self):
        deps = creer_dependances()
        self.assertIsNone(section_dependances(deps, RACINE)["requirements"])


class TestSectionAnomalies(unittest.TestCase):
    def test_remplit_chaque_type_d_anomalie(self):
        analyses = [
            creer_analyse("vide.py", est_vide=True),
            creer_analyse("main.py", 5),
        ]
        illisibles = [(RACINE / "casse.py", "invalid syntax")]
        deps = creer_dependances(fichiers_inutilises=[RACINE / "vide.py"])
        scan = creer_scan(fichiers_volumineux=[RACINE / "gros.py"])
        structure = creer_structure(["Pas de README à la racine du projet"])

        anomalies = section_anomalies(
            scan, analyses, illisibles, deps, structure, RACINE
        )

        self.assertEqual(anomalies["fichiers_vides"], ["vide.py"])
        self.assertEqual(
            anomalies["fichiers_illisibles"], ["casse.py (invalid syntax)"]
        )
        self.assertEqual(anomalies["fichiers_inutilises"], ["vide.py"])
        self.assertEqual(anomalies["fichiers_volumineux"], ["gros.py"])
        self.assertEqual(
            anomalies["incoherences"], ["Pas de README à la racine du projet"]
        )

    def test_projet_sans_anomalie(self):
        anomalies = section_anomalies(
            creer_scan(), [], [], creer_dependances(), creer_structure(), RACINE
        )
        for liste in anomalies.values():
            self.assertEqual(liste, [])


class TestSectionSynthese(unittest.TestCase):
    def test_compte_toutes_les_anomalies(self):
        stats = section_statistiques(creer_scan(), [], [])
        anomalies = {"a": ["x", "y"], "b": [], "c": ["z"]}
        dependances = {"externes": ["requests"]}
        synthese = section_synthese(stats, anomalies, dependances)
        self.assertEqual(synthese["nombre_anomalies"], 3)
        self.assertEqual(synthese["nombre_dependances_externes"], 1)
        self.assertTrue(synthese["resume"])


class TestConstruireRapport(unittest.TestCase):
    def test_contient_les_sept_sections(self):
        rapport = creer_rapport()
        self.assertEqual(
            list(rapport),
            [
                "presentation",
                "statistiques",
                "fichiers",
                "classes_fonctions",
                "dependances",
                "anomalies",
                "synthese",
            ],
        )

    def test_utilise_la_date_donnee(self):
        self.assertEqual(creer_rapport()["presentation"]["date"], "15/01/2026 10:30")

    def test_date_du_jour_par_defaut(self):
        rapport = construire_rapport(
            RACINE, creer_scan(), [], [], creer_dependances(), creer_structure()
        )
        self.assertIn(str(datetime.now().year), rapport["presentation"]["date"])

    def test_projet_vide_ne_plante_pas(self):
        rapport = construire_rapport(
            RACINE, creer_scan(), [], [], creer_dependances(), creer_structure(), DATE
        )
        self.assertEqual(rapport["fichiers"], [])
        self.assertEqual(rapport["synthese"]["nombre_anomalies"], 0)


class TestExporterJson(unittest.TestCase):
    def test_se_relit_avec_json_loads(self):
        rapport = creer_rapport()
        self.assertEqual(json.loads(exporter_json(rapport)), rapport)

    def test_garde_les_accents_lisibles(self):
        texte = exporter_json(creer_rapport())
        self.assertIn("Pas de README à la racine", texte)
        self.assertNotIn("\\u00e0", texte)


class TestExporterTxt(unittest.TestCase):
    def test_titre_souligne(self):
        self.assertEqual(titre_txt("Titre", "="), ["Titre", "====="])

    def test_liste_vide_affiche_aucun(self):
        self.assertEqual(liste_txt([]), ["  Aucun"])

    def test_liste_avec_puces(self):
        self.assertEqual(liste_txt(["a", "b"]), ["  - a", "  - b"])

    def test_contient_toutes_les_sections(self):
        texte = exporter_txt(creer_rapport())
        for titre in [
            "Présentation",
            "Statistiques globales",
            "Fichiers Python analysés",
            "Principales fonctions et classes",
            "Dépendances",
            "Anomalies et points d'attention",
            "Synthèse",
        ]:
            self.assertIn(titre, texte)

    def test_affiche_les_donnees(self):
        texte = exporter_txt(creer_rapport())
        self.assertIn("requests", texte)
        self.assertIn("casse.py (invalid syntax)", texte)

    def test_projet_vide_affiche_aucun(self):
        rapport = construire_rapport(
            RACINE, creer_scan(), [], [], creer_dependances(), creer_structure(), DATE
        )
        texte = exporter_txt(rapport)
        self.assertIn("Fichiers Python analysés", texte)
        self.assertIn("Aucun", texte)


class TestExporterHtml(unittest.TestCase):
    def test_liste_vide_affiche_aucun(self):
        self.assertEqual(liste_html([]), "<p>Aucun</p>")

    def test_liste_echappe_les_caracteres_speciaux(self):
        resultat = liste_html(["<script>.py"])
        self.assertIn("&lt;script&gt;.py", resultat)
        self.assertNotIn("<script>", resultat)

    def test_page_html_complete(self):
        texte = exporter_html(creer_rapport())
        self.assertTrue(texte.startswith("<!DOCTYPE html>"))
        self.assertIn("</html>", texte)
        self.assertIn("<h2>Synthèse</h2>", texte)

    def test_echappe_les_noms_de_fichiers(self):
        analyses = [creer_analyse("<b>.py")]
        rapport = construire_rapport(
            RACINE,
            creer_scan(),
            analyses,
            [],
            creer_dependances(),
            creer_structure(),
            DATE,
        )
        texte = exporter_html(rapport)
        self.assertIn("&lt;b&gt;.py", texte)
        self.assertNotIn("<b>.py", texte)


class TestExports(unittest.TestCase):
    def test_un_export_par_format(self):
        self.assertEqual(set(EXPORTS), {"txt", "json", "html"})

    def test_chaque_export_renvoie_du_texte(self):
        rapport = creer_rapport()
        for exporter in EXPORTS.values():
            self.assertIsInstance(exporter(rapport), str)


class TestEcrireRapport(unittest.TestCase):
    def test_ecrit_le_fichier_en_utf8(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "rapport.txt"
            ecrire_rapport("Synthèse é", chemin)
            self.assertEqual(chemin.read_text(encoding="utf-8"), "Synthèse é")

    def test_dossier_inexistant_leve_oserror(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "nexiste_pas" / "rapport.txt"
            with self.assertRaises(OSError):
                ecrire_rapport("texte", chemin)


if __name__ == "__main__":
    unittest.main()
