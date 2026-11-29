import tempfile
import unittest
from pathlib import Path

from scanner import (
    calculer_taille_fichiers,
    est_exclu,
    fichiers_volumineux,
    scanner_dossier,
    trier_chemins,
)


class TestEstExclu(unittest.TestCase):
    def test_renvoie_true_si_dans_un_dossier_exclu(self):
        racine = Path("/projet")
        chemin = Path("/projet/venv/lib/truc.py")
        self.assertTrue(est_exclu(chemin, racine))

    def test_renvoie_false_si_pas_exclu(self):
        racine = Path("/projet")
        chemin = Path("/projet/src/main.py")
        self.assertFalse(est_exclu(chemin, racine))

    def test_dossier_exclu_profond(self):
        # le dossier exclu n'est pas au premier niveau
        racine = Path("/projet")
        chemin = Path("/projet/src/__pycache__/main.cpython-312.pyc")
        self.assertTrue(est_exclu(chemin, racine))

    def test_seule_la_partie_sous_la_racine_compte(self):
        # la racine elle-même est dans un dossier "venv", mais ça ne doit pas compter
        racine = Path("/venv/projet")
        chemin = Path("/venv/projet/src/main.py")
        self.assertFalse(est_exclu(chemin, racine))

    def test_nom_qui_ressemble_mais_pas_exclu(self):
        # "venv2" n'est pas "venv"
        racine = Path("/projet")
        chemin = Path("/projet/venv2/main.py")
        self.assertFalse(est_exclu(chemin, racine))


class TestCalculerTailleFichiers(unittest.TestCase):
    def test_liste_vide_renvoie_zero(self):
        self.assertEqual(calculer_taille_fichiers([]), 0)

    def test_un_seul_fichier(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "a.py"
            fichier.write_text("abcde", encoding="utf-8")  # 5 caractères = 5 octets
            self.assertEqual(calculer_taille_fichiers([fichier]), 5)

    def test_additionne_plusieurs_fichiers(self):
        with tempfile.TemporaryDirectory() as dossier:
            a = Path(dossier) / "a.py"
            b = Path(dossier) / "b.txt"
            a.write_text("12345", encoding="utf-8")  # 5 octets
            b.write_text("1234567890", encoding="utf-8")  # 10 octets
            self.assertEqual(calculer_taille_fichiers([a, b]), 15)

    def test_fichier_vide(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "vide.py"
            fichier.write_text("", encoding="utf-8")
            self.assertEqual(calculer_taille_fichiers([fichier]), 0)

    def test_fichier_inexistant_leve_une_erreur(self):
        with self.assertRaises(FileNotFoundError):
            calculer_taille_fichiers([Path("nexiste_pas.py")])


class TestFichierVolumineux(unittest.TestCase):
    def test_liste_vide_renvoie_liste_vide(self):
        self.assertEqual(fichiers_volumineux([], 1), [])

    def test_fichier_au_dessus_du_seuil_est_renvoye(self):
        with tempfile.TemporaryDirectory() as dossier:
            a = Path(dossier) / "a.py"
            b = Path(dossier) / "b.txt"
            a.write_text("12345", encoding="utf-8")  # 5 octets
            b.write_text("1234567890", encoding="utf-8")  # 10 octets
            self.assertEqual(fichiers_volumineux([a, b], 7), [b])

    def test_fichier_en_dessous_du_seuil_n_est_pas_renvoye(self):
        with tempfile.TemporaryDirectory() as dossier:
            a = Path(dossier) / "a.py"
            b = Path(dossier) / "b.txt"
            a.write_text("12345", encoding="utf-8")  # 5 octets
            b.write_text("1234567890", encoding="utf-8")  # 10 octets
            self.assertEqual(fichiers_volumineux([a, b], 11), [])

    def test_fichier_exactement_au_seuil_n_est_pas_renvoye(self):
        with tempfile.TemporaryDirectory() as dossier:
            a = Path(dossier) / "a.py"
            a.write_text("12345", encoding="utf-8")  # 5 octets
            self.assertEqual(fichiers_volumineux([a], 5), [])

    def test_garde_seulement_les_gros_parmi_plusieurs(self):
        with tempfile.TemporaryDirectory() as dossier:
            a = Path(dossier) / "a.py"
            b = Path(dossier) / "b.txt"
            c = Path(dossier) / "c.txt"
            d = Path(dossier) / "d.txt"
            a.write_text("12345", encoding="utf-8")  # 5 octets
            b.write_text("1234567890", encoding="utf-8")  # 10 octets
            c.write_text("123456789012345", encoding="utf-8")  # 15 octets
            d.write_text("1234", encoding="utf-8")  # 4 octets
            self.assertEqual(fichiers_volumineux([a, b, c, d], 7), [b, c])

    def test_seuil_zero_renvoie_tous_les_fichiers_non_vides(self):
        with tempfile.TemporaryDirectory() as dossier:
            a = Path(dossier) / "a.py"
            b = Path(dossier) / "b.txt"
            c = Path(dossier) / "c.txt"
            d = Path(dossier) / "d.txt"
            a.write_text("", encoding="utf-8")  # 0 octets
            b.write_text("1234567890", encoding="utf-8")  # 10 octets
            c.write_text("123456789012345", encoding="utf-8")  # 15 octets
            d.write_text("1234", encoding="utf-8")  # 4 octets
            self.assertEqual(fichiers_volumineux([a, b, c, d], 0), [b, c, d])

    def test_fichier_inexistant_leve_une_erreur(self):
        with self.assertRaises(FileNotFoundError):
            fichiers_volumineux([Path() / "nexiste_pas.py"], 10)


class TestScannerDossier(unittest.TestCase):
    def setUp(self):
        # exécuté AVANT chaque test
        self.tmp = tempfile.TemporaryDirectory()
        self.racine = Path(self.tmp.name)

        (self.racine / "src").mkdir()
        (self.racine / "venv" / "lib").mkdir(parents=True)

        (self.racine / "main.py").write_text("12345", encoding="utf-8")
        (self.racine / "src" / "utils.py").write_text("1234567890", encoding="utf-8")
        (self.racine / "requirements.txt").write_text("abc", encoding="utf-8")
        (self.racine / "README.md").write_text("abcdefghijklmnopqrst", encoding="utf-8")
        (self.racine / "venv" / "lib" / "exclu.py").write_text(
            "x" * 100, encoding="utf-8"
        )

    def tearDown(self):
        # exécuté APRÈS chaque test :supprime le faux projet
        self.tmp.cleanup()

    def test_dossier_inexistant_leve_une_erreur(self):
        with self.assertRaises(NotADirectoryError):
            scanner_dossier("nexiste_pas", 10)

    def test_chemin_vers_un_fichier_leve_une_erreur(self):
        with self.assertRaises(NotADirectoryError):
            scanner_dossier(str(self.racine / "main.py"), 10)

    def test_dossier_vide(self):
        with tempfile.TemporaryDirectory() as vide:
            resultat = scanner_dossier(vide, 10)
            self.assertEqual(resultat["nombre_fichiers_total"], 0)
            self.assertEqual(resultat["nombre_sous_dossiers"], 0)
            self.assertEqual(resultat["taille_totale"], 0)

    def test_compteurs(self):
        resultat = scanner_dossier(str(self.racine), 10)
        self.assertEqual(resultat["nombre_fichiers_python"], 2)
        self.assertEqual(resultat["nombre_sous_dossiers"], 1)  # src, pas venv
        self.assertEqual(resultat["nombre_fichiers_config"], 1)
        self.assertEqual(resultat["nombre_autres_fichiers"], 1)
        self.assertEqual(resultat["nombre_fichiers_total"], 4)

    def test_tailles(self):
        resultat = scanner_dossier(str(self.racine), 10)
        self.assertEqual(resultat["taille_totale_python"], 15)  # 5 + 10
        self.assertEqual(resultat["taille_totale"], 38)  # 5 + 10 + 3 + 20

    def test_fichiers_volumineux(self):
        resultat = scanner_dossier(str(self.racine), 9)
        noms = [f.name for f in resultat["fichiers_volumineux"]]
        self.assertCountEqual(noms, ["utils.py", "README.md"])

    def test_ignore_les_dossiers_exclus(self):
        resultat = scanner_dossier(str(self.racine), 10)
        noms = [f.name for f in resultat["fichiers_python"]]
        self.assertNotIn("exclu.py", noms)
        self.assertNotIn(self.racine / "venv", resultat["sous_dossiers"])


class TestTrierChemins(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.racine = Path(self.tmp.name)

        (self.racine / "src" / "outils").mkdir(parents=True)
        (self.racine / "venv").mkdir()

        (self.racine / "main.py").write_text("", encoding="utf-8")
        (self.racine / "src" / "outils" / "calcul.py").write_text("", encoding="utf-8")
        (self.racine / "requirements.txt").write_text("", encoding="utf-8")
        (self.racine / "README.md").write_text("", encoding="utf-8")
        (self.racine / "venv" / "exclu.py").write_text("", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def noms(self, chemins):
        """Transforme une liste de Path en liste de noms, plus simple à comparer."""
        return [chemin.name for chemin in chemins]

    def test_trouve_les_fichiers_python(self):
        python, _, _, _ = trier_chemins(str(self.racine))
        self.assertCountEqual(self.noms(python), ["main.py", "calcul.py"])

    def test_trouve_les_sous_dossiers(self):
        _, dossiers, _, _ = trier_chemins(str(self.racine))
        self.assertCountEqual(self.noms(dossiers), ["src", "outils"])

    def test_trouve_les_fichiers_config(self):
        _, _, config, _ = trier_chemins(str(self.racine))
        self.assertEqual(self.noms(config), ["requirements.txt"])

    def test_range_le_reste_dans_autres_fichiers(self):
        _, _, _, autres = trier_chemins(str(self.racine))
        self.assertEqual(self.noms(autres), ["README.md"])

    def test_ignore_les_dossiers_exclus(self):
        python, dossiers, _, _ = trier_chemins(str(self.racine))
        self.assertNotIn("exclu.py", self.noms(python))
        self.assertNotIn("venv", self.noms(dossiers))

    def test_dossier_vide_renvoie_quatre_listes_vides(self):
        with tempfile.TemporaryDirectory() as vide:
            self.assertEqual(trier_chemins(vide), ([], [], [], []))
