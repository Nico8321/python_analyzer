import tempfile
import unittest
from pathlib import Path

from dependencies import ResultatDependances
from parser import Analyse
from structure import (
    a_un_readme,
    analyser_structure,
    arborescence,
    dossiers_peu_utilises,
    dossiers_sans_init,
    fichiers_gros,
    fichiers_principaux,
    incoherences,
    noms_non_importables,
    tests_mal_ranges,
)


def creer_analyse(chemin: Path, ligne: int) -> Analyse:
    """Crée une Analyse factice dont seuls les noms et ligne de code comptent."""
    return Analyse(
        chemin=chemin,
        nb_lignes=0,
        lignes_code=ligne,
        vides=0,
        commentaires=0,
        fonctions=[],
        classes=[],
        imports=[],
        plus_grosse_fonction=None,
        plus_grosse_classe=None,
        est_vide=False,
    )


def creer_dependances(externes=None, chemin_requirements=None) -> ResultatDependances:
    """Crée un ResultatDependances factice : seuls les externes et requirements comptent."""
    return ResultatDependances(
        fichiers_inutilises=[],
        dependances_externes=externes or set(),
        chemin_requirements=chemin_requirements,
        dependances_declarees=set(),
        declarees_non_utilisees=set(),
    )


class TestFichiersPrincipaux(unittest.TestCase):
    def test_trouve_les_fichiers_principaux(self):
        fichiers = [Path("scanner.py"), Path("main.py"), Path("src/outils/__init__.py")]
        resultat = fichiers_principaux(fichiers)
        self.assertEqual(resultat, [Path("main.py"), Path("src/outils/__init__.py")])

    def test_aucun_fichier_principal(self):
        fichiers = [
            Path("reporter.py"),
            Path("maintenance.py"),
            Path("src/outils/scanner.py"),
        ]
        resultat = fichiers_principaux(fichiers)
        self.assertEqual(resultat, [])


class TestFichiersGros(unittest.TestCase):
    def test_garde_les_fichiers_au_dessus_du_seuil(self):
        analyses = [
            creer_analyse(Path("pas_gros.py"), 99),
            creer_analyse(Path("gros.py"), 101),
        ]
        resultat = fichiers_gros(analyses, 100)
        self.assertEqual(resultat, [Path("gros.py")])

    def test_fichier_egal_au_seuil_n_est_pas_gros(self):
        analyses = [
            creer_analyse(Path("limite.py"), 100),
            creer_analyse(Path("pas_gros.py"), 99),
        ]
        resultat = fichiers_gros(analyses, 100)
        self.assertEqual(resultat, [])

    def test_aucun_fichier_gros(self):
        analyses = [
            creer_analyse(Path("petit.py"), 10),
            creer_analyse(Path("pas_gros.py"), 99),
        ]
        resultat = fichiers_gros(analyses, 100)
        self.assertEqual(resultat, [])


class TestDossiersPeuUtilises(unittest.TestCase):
    def test_dossier_sans_fichier_python(self):
        sous_dossiers = [Path("src"), Path("docs")]
        fichiers_python = [
            Path("src/main.py"),
            Path("src/outils/scanner.py"),
        ]
        resultat = dossiers_peu_utilises(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [Path("docs")])

    def test_dossier_avec_un_seul_fichier_python(self):
        sous_dossiers = [Path("src"), Path("docs")]
        fichiers_python = [
            Path("src/main.py"),
            Path("src/outils/scanner.py"),
            Path("docs/guide.py"),
        ]
        resultat = dossiers_peu_utilises(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [Path("docs")])

    def test_dossier_avec_plusieurs_fichiers_python(self):
        sous_dossiers = [Path("src"), Path("docs")]
        fichiers_python = [
            Path("src/main.py"),
            Path("src/outils/scanner.py"),
            Path("docs/exemple.py"),
            Path("docs/guide.py"),
        ]
        resultat = dossiers_peu_utilises(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [])

    def test_compte_les_fichiers_des_sous_dossiers(self):
        sous_dossiers = [Path("docs"), Path("docs/sous_dossier")]
        fichiers_python = [
            Path("docs/sous_dossier/a.py"),
            Path("docs/sous_dossier/b.py"),
        ]
        resultat = dossiers_peu_utilises(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [])


class TestDossiersSansInit(unittest.TestCase):
    def test_dossier_avec_py_sans_init_est_signale(self):
        sous_dossiers = [Path("src"), Path("docs")]
        fichiers_python = [
            Path("src/__init__.py"),
            Path("src/main.py"),
            Path("src/outils/scanner.py"),
            Path("docs/guide.py"),
        ]
        resultat = dossiers_sans_init(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [Path("docs")])

    def test_dossier_avec_init_n_est_pas_signale(self):
        sous_dossiers = [Path("src"), Path("docs")]
        fichiers_python = [
            Path("src/__init__.py"),
            Path("src/main.py"),
            Path("src/outils/scanner.py"),
            Path("docs/__init__.py"),
            Path("docs/guide.py"),
        ]
        resultat = dossiers_sans_init(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [])

    def test_dossier_sans_py_n_est_pas_signale(self):
        sous_dossiers = [Path("src"), Path("docs")]
        fichiers_python = [
            Path("src/__init__.py"),
            Path("src/main.py"),
            Path("src/outils/scanner.py"),
        ]
        resultat = dossiers_sans_init(sous_dossiers, fichiers_python)
        self.assertEqual(resultat, [])


class TestTestsMalRanges(unittest.TestCase):
    def test_test_a_la_racine_est_signale(self):
        fichiers_python = [Path("test_a.py"), Path("src/main.py")]
        resultat = tests_mal_ranges(fichiers_python)
        self.assertEqual(resultat, [Path("test_a.py")])

    def test_test_dans_dossier_tests_n_est_pas_signale(self):
        fichiers_python = [Path("tests/test_b.py"), Path("src/main.py")]
        resultat = tests_mal_ranges(fichiers_python)
        self.assertEqual(resultat, [])

    def test_fichier_normal_n_est_pas_signale(self):
        fichiers_python = [Path("src/main.py"), Path("src/outils/scanner.py")]
        resultat = tests_mal_ranges(fichiers_python)
        self.assertEqual(resultat, [])


class TestNomsNonImportables(unittest.TestCase):
    def test_nom_avec_tiret_est_signale(self):
        fichiers_python = [Path("src/mon-module.py"), Path("src/main.py")]
        resultat = noms_non_importables(fichiers_python)
        self.assertEqual(resultat, [Path("src/mon-module.py")])

    def test_nom_commencant_par_chiffre_est_signale(self):
        fichiers_python = [Path("src/1module.py"), Path("src/main.py")]
        resultat = noms_non_importables(fichiers_python)
        self.assertEqual(resultat, [Path("src/1module.py")])

    def test_nom_valide_n_est_pas_signale(self):
        fichiers_python = [Path("src/module.py"), Path("src/main.py")]
        resultat = noms_non_importables(fichiers_python)
        self.assertEqual(resultat, [])


class TestAUnReadme(unittest.TestCase):
    def test_readme_a_la_racine_renvoie_true(self):
        racine = Path(".")
        autres_fichiers = [Path("README.md"), Path("src/main.py")]
        resultat = a_un_readme(racine, autres_fichiers)
        self.assertTrue(resultat)

    def test_readme_dans_un_sous_dossier_renvoie_false(self):
        racine = Path(".")
        autres_fichiers = [Path("docs/README.md"), Path("src/main.py")]
        resultat = a_un_readme(racine, autres_fichiers)
        self.assertFalse(resultat)

    def test_sans_readme_renvoie_false(self):
        racine = Path(".")
        autres_fichiers = [Path("src/main.py"), Path("src/outils/scanner.py")]
        resultat = a_un_readme(racine, autres_fichiers)
        self.assertFalse(resultat)


class TestIncoherences(unittest.TestCase):
    def setUp(self):
        # un projet "propre" : chaque dossier a son __init__.py, et il y a un README
        self.racine = Path(".")
        self.fichiers_python = [
            Path("src/__init__.py"),
            Path("src/main.py"),
            Path("src/outils/__init__.py"),
            Path("src/outils/scanner.py"),
        ]
        self.sous_dossiers = [Path("src"), Path("src/outils")]
        self.autres_fichiers = [Path("README.md")]

    def test_projet_propre_renvoie_liste_vide(self):
        resultat = incoherences(
            self.racine,
            self.fichiers_python,
            self.sous_dossiers,
            self.autres_fichiers,
            creer_dependances(),
        )
        self.assertEqual(resultat, [])

    def test_signale_dependances_externes_sans_requirements(self):
        deps = creer_dependances(externes={"requests"}, chemin_requirements=None)
        resultat = incoherences(
            self.racine,
            self.fichiers_python,
            self.sous_dossiers,
            self.autres_fichiers,
            deps,
        )
        self.assertEqual(
            resultat, ["Dépendances externes utilisées mais pas de requirements.txt"]
        )

    def test_pas_de_signalement_si_requirements_present(self):
        deps = creer_dependances(
            externes={"requests"}, chemin_requirements=Path("requirements.txt")
        )
        resultat = incoherences(
            self.racine,
            self.fichiers_python,
            self.sous_dossiers,
            self.autres_fichiers,
            deps,
        )
        self.assertEqual(resultat, [])

    def test_signale_absence_de_readme(self):
        resultat = incoherences(
            self.racine,
            self.fichiers_python,
            self.sous_dossiers,
            [],
            creer_dependances(),
        )
        self.assertEqual(resultat, ["Pas de README à la racine du projet"])

    def test_regroupe_plusieurs_incoherences(self):
        # src et docs sans __init__, test_a.py mal rangé,
        # 1module et mon-module non importables, pas de README = 6
        fichiers_python = [
            Path("src/main.py"),
            Path("src/1module.py"),
            Path("src/mon-module.py"),
            Path("docs/guide.py"),
            Path("test_a.py"),
        ]
        sous_dossiers = [Path("src"), Path("docs")]
        resultat = incoherences(
            self.racine, fichiers_python, sous_dossiers, [], creer_dependances()
        )
        self.assertEqual(len(resultat), 6)


class TestArborescence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        # sous-dossier "projet" pour connaître le nom de la 1re ligne
        self.projet = Path(self.tmp.name) / "projet"
        self.projet.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def creer_fichier(self, chemin_relatif):
        """Crée un fichier vide dans le projet, avec ses dossiers parents."""
        chemin = self.projet / chemin_relatif
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text("", encoding="utf-8")

    def test_dossier_vide(self):
        self.assertEqual(arborescence(self.projet), "projet/")

    def test_fichiers_tries_et_derniere_branche(self):
        self.creer_fichier("b.py")
        self.creer_fichier("a.py")
        attendu = "projet/\n├── a.py\n└── b.py"
        self.assertEqual(arborescence(self.projet), attendu)

    def test_dossiers_avant_fichiers(self):
        self.creer_fichier("a.py")
        (self.projet / "z_dossier").mkdir()
        attendu = "projet/\n├── z_dossier/\n└── a.py"
        self.assertEqual(arborescence(self.projet), attendu)

    def test_sous_dossier_indente(self):
        self.creer_fichier("src/main.py")
        self.creer_fichier("src/outils/calcul.py")
        self.creer_fichier("README.md")
        attendu = "projet/\n├── src/\n│   ├── outils/\n│   │   └── calcul.py\n│   └── main.py\n└── README.md"
        self.assertEqual(arborescence(self.projet), attendu)

    def test_ignore_les_dossiers_exclus(self):
        self.creer_fichier("main.py")
        self.creer_fichier("venv/lib/truc.py")
        self.creer_fichier("__pycache__/main.cpython-312.pyc")
        resultat = arborescence(self.projet)
        self.assertIn("main.py", resultat)
        self.assertNotIn("venv", resultat)
        self.assertNotIn("__pycache__", resultat)
        self.assertNotIn("truc.py", resultat)


class TestAnalyserStructure(unittest.TestCase):
    def test_regroupe_tous_les_resultats(self):
        with tempfile.TemporaryDirectory() as dossier:
            racine = Path(dossier) / "projet"
            (racine / "outils").mkdir(parents=True)
            (racine / "docs").mkdir()
            for nom in [
                "main.py",
                "outils/__init__.py",
                "outils/calcul.py",
                "README.md",
            ]:
                (racine / nom).write_text("", encoding="utf-8")

            fichiers_python = [
                racine / "main.py",
                racine / "outils" / "__init__.py",
                racine / "outils" / "calcul.py",
            ]
            sous_dossiers = [racine / "outils", racine / "docs"]
            autres_fichiers = [racine / "README.md"]
            analyses = [
                creer_analyse(racine / "main.py", 50),
                creer_analyse(racine / "outils" / "calcul.py", 5),
            ]

            resultat = analyser_structure(
                racine,
                fichiers_python,
                sous_dossiers,
                autres_fichiers,
                analyses,
                creer_dependances(),
                seuil_lignes=10,
            )

            self.assertEqual(
                resultat["fichiers_principaux"],
                [racine / "main.py", racine / "outils" / "__init__.py"],
            )
            self.assertEqual(resultat["fichiers_gros"], [racine / "main.py"])
            self.assertEqual(resultat["dossiers_peu_utilises"], [racine / "docs"])
            self.assertEqual(resultat["incoherences"], [])
            self.assertTrue(resultat["arborescence"].startswith("projet/"))
