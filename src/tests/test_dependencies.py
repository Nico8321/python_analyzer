import tempfile
import unittest
from pathlib import Path

from dependencies import (
    analyser_dependances,
    comparaison_dependances,
    dependances_externes,
    fichiers_inutilises,
    lire_requirements,
    modules_du_projet,
    modules_utilises,
    noms_importes,
    trouver_requirements,
)
from parser import Analyse


def creer_analyse(imports: list[str]) -> Analyse:
    """Crée une Analyse factice dont seuls les imports comptent."""
    return Analyse(
        chemin=Path("a.py"),
        nb_lignes=0,
        lignes_code=0,
        vides=0,
        commentaires=0,
        fonctions=[],
        classes=[],
        imports=imports,
        plus_grosse_fonction=None,
        plus_grosse_classe=None,
        est_vide=False,
    )


class TestLireRequirements(unittest.TestCase):
    def test_renvoie_les_packages(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".txt", encoding="utf-8", delete=False
        ) as f:
            f.write("requests==2.31\nFlask>=3.0\n")  # écrit le contenu du fichier
        chemin = Path(f.name)
        self.addCleanup(chemin.unlink)
        self.assertEqual(lire_requirements(chemin), {"requests", "flask"})

    def test_renvoie_un_set_vide(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".txt", encoding="utf-8", delete=False
        ) as f:
            f.write("#requests==2.31\n#Flask>=3.0\n")  # écrit le contenu du fichier
        chemin = Path(f.name)
        self.addCleanup(chemin.unlink)
        self.assertEqual(lire_requirements(chemin), set())

    def ecrire_requirements(self, contenu: str) -> Path:
        """Écrit un requirements.txt temporaire et renvoie son chemin."""
        with tempfile.NamedTemporaryFile(
            "w", suffix=".txt", encoding="utf-8", delete=False
        ) as f:
            f.write(contenu)
        chemin = Path(f.name)
        self.addCleanup(chemin.unlink)
        return chemin

    def test_chemin_none_renvoie_set_vide(self):
        self.assertEqual(lire_requirements(None), set())

    def test_fichier_inexistant_renvoie_set_vide(self):
        chemin = Path("fichier_qui_n_existe_pas.txt")
        self.assertEqual(lire_requirements(chemin), set())

    def test_remplace_les_tirets_par_underscore(self):
        chemin = self.ecrire_requirements("scikit-learn==1.3\n")
        self.assertEqual(lire_requirements(chemin), {"scikit_learn"})

    def test_retire_les_extras_et_marqueurs(self):
        chemin = self.ecrire_requirements(
            'requests[security]>=2.0\nfoo; python_version<"3.10"\n'
        )
        self.assertEqual(lire_requirements(chemin), {"requests", "foo"})

    def test_ignore_les_lignes_vides(self):
        chemin = self.ecrire_requirements("requests\n\n   \nflask\n")
        self.assertEqual(lire_requirements(chemin), {"requests", "flask"})


class TestNomsImportes(unittest.TestCase):
    def test_decoupe_mes_imports_avec_les_points(self):
        analyse = creer_analyse(["a.b.c", "sys"])
        resultat = noms_importes([analyse])
        self.assertEqual(resultat, {"a", "b", "c", "sys"})

    def test_ignore_les_parties_vides(self):
        analyse = creer_analyse([".utils"])
        resultat = noms_importes([analyse])
        self.assertEqual(resultat, {"utils"})

    def test_liste_vide_renvoie_set_vide(self):
        resultat = noms_importes([])
        self.assertEqual(resultat, set())


class TestFichiersInutilises(unittest.TestCase):
    def test_fichier_non_importe_est_inutilise(self):
        analyse = creer_analyse(["os"])
        fichiers = [Path("utils.py")]
        resultat = fichiers_inutilises(fichiers, [analyse])
        self.assertEqual(resultat, [Path("utils.py")])

    def test_fichier_importe_n_est_pas_inutilise(self):
        analyse = creer_analyse(["utils"])
        fichiers = [Path("utils.py")]
        resultat = fichiers_inutilises(fichiers, [analyse])
        self.assertEqual(resultat, [])

    def test_ignore_les_points_d_entree(self):
        analyse = creer_analyse(["os"])
        fichiers = [Path("main.py"), Path("utils.py")]
        resultat = fichiers_inutilises(fichiers, [analyse])
        self.assertEqual(resultat, [Path("utils.py")])

    def test_ignore_les_fichiers_de_test(self):
        analyse = creer_analyse(["os"])
        fichiers = [Path("test_dependencies.py"), Path("utils.py")]
        resultat = fichiers_inutilises(fichiers, [analyse])
        self.assertEqual(resultat, [Path("utils.py")])

    def test_fichier_dans_un_package_importe_n_est_pas_inutilise(self):
        analyse = creer_analyse(["outils"])
        fichiers = [Path("outils/dependencies.py"), Path("utils.py")]
        resultat = fichiers_inutilises(fichiers, [analyse])
        self.assertEqual(resultat, [Path("utils.py")])


class TestModulesUtilises(unittest.TestCase):
    def test_garde_seulement_le_nom_racine(self):
        analyse = creer_analyse(["os.path", "sys"])
        resultat = modules_utilises([analyse])
        self.assertEqual(resultat, {"os", "sys"})

    def test_ignore_l_import_point(self):
        analyse = creer_analyse([".", "os"])
        resultat = modules_utilises([analyse])
        self.assertEqual(resultat, {"os"})

    def test_regroupe_les_imports_de_plusieurs_analyses(self):
        analyse1 = creer_analyse(["os", "requests"])
        analyse2 = creer_analyse(["os", "flask"])
        resultat = modules_utilises([analyse1, analyse2])
        self.assertEqual(resultat, {"os", "requests", "flask"})


class TestModulesDuProjet(unittest.TestCase):
    def test_contient_les_noms_des_fichiers_sans_extension(self):
        fichiers = [Path("main.py"), Path("outils/calcul.py")]
        resultat = modules_du_projet(fichiers, [])
        self.assertEqual(resultat, {"main", "calcul"})

    def test_contient_les_noms_des_sous_dossiers(self):
        sous_dossiers = [Path("outils"), Path("outils/modeles")]
        resultat = modules_du_projet([], sous_dossiers)
        self.assertEqual(resultat, {"outils", "modeles"})


class TestDependancesExternes(unittest.TestCase):
    def test_exclut_la_bibliotheque_standard(self):
        resultat = dependances_externes({"os", "sys", "json"}, set())
        self.assertEqual(resultat, set())

    def test_exclut_les_modules_locaux(self):
        resultat = dependances_externes({"utils", "outils"}, {"utils", "outils"})
        self.assertEqual(resultat, set())

    def test_garde_les_modules_externes(self):
        modules = {"os", "utils", "requests", "flask"}
        resultat = dependances_externes(modules, {"utils"})
        self.assertEqual(resultat, {"requests", "flask"})


class TestComparaisonDependances(unittest.TestCase):
    def test_doit_renvoyer_les_dependances_non_utilise(self):
        requirements = {"a", "b", "c", "d"}
        dependances = {"a", "d"}
        self.assertEqual(comparaison_dependances(requirements, dependances), {"b", "c"})

    def test_ignore_la_casse_des_imports(self):
        resultat = comparaison_dependances({"flask", "requests"}, {"Flask"})
        self.assertEqual(resultat, {"requests"})

    def test_traduit_les_noms_d_import_en_noms_de_paquet(self):
        requirements = {"pillow", "pyyaml", "requests"}
        resultat = comparaison_dependances(requirements, {"PIL", "yaml"})
        self.assertEqual(resultat, {"requests"})

    def test_tout_est_utilise_renvoie_set_vide(self):
        resultat = comparaison_dependances({"requests", "flask"}, {"requests", "flask"})
        self.assertEqual(resultat, set())


class TestTrouverRequirements(unittest.TestCase):
    def test_trouve_le_requirements(self):
        fichiers = [Path("main.py"), Path("outils/requirements.txt")]
        resultat = trouver_requirements(fichiers)
        self.assertEqual(resultat, Path("outils/requirements.txt"))

    def test_renvoie_none_sans_requirements(self):
        fichiers = [Path("main.py"), Path("outils/calcul.py")]
        resultat = trouver_requirements(fichiers)
        self.assertIsNone(resultat)


class TestAnalyserDependances(unittest.TestCase):
    def test_analyse_complete(self):
        with tempfile.TemporaryDirectory() as dossier:
            racine = Path(dossier)
            chemin_requirements = racine / "requirements.txt"
            chemin_requirements.write_text(
                "requests==2.31\nFlask>=3.0\n", encoding="utf-8"
            )

            fichiers_python = [
                racine / "main.py",
                racine / "utils.py",
                racine / "vieux.py",
            ]
            analyses = [
                creer_analyse(["os", "requests", "utils"]),  # main.py
                creer_analyse(["sys"]),  # utils.py
            ]

            resultat = analyser_dependances(
                fichiers_python, [], [chemin_requirements], analyses
            )

            self.assertEqual(resultat["fichiers_inutilises"], [racine / "vieux.py"])
            self.assertEqual(resultat["dependances_externes"], {"requests"})
            self.assertEqual(resultat["chemin_requirements"], chemin_requirements)
            self.assertEqual(resultat["dependances_declarees"], {"requests", "flask"})
            self.assertEqual(resultat["declarees_non_utilisees"], {"flask"})

    def test_sans_requirements(self):
        analyses = [creer_analyse(["requests"])]
        resultat = analyser_dependances([Path("main.py")], [], [], analyses)
        self.assertIsNone(resultat["chemin_requirements"])
        self.assertEqual(resultat["dependances_declarees"], set())
        self.assertEqual(resultat["declarees_non_utilisees"], set())
        self.assertEqual(resultat["dependances_externes"], {"requests"})
