import tempfile
import unittest
from pathlib import Path

from parser import Bloc, analyser_code, compter_commentaires, parseur, taille


class TestTaille(unittest.TestCase):
    def test_renvoie_le_nombre_de_lignes(self):
        self.assertEqual(taille(Bloc(nom="f", lignes=5)), 5)


class TestCompterCommentaires(unittest.TestCase):
    def test_aucun_commentaire(self):
        self.assertEqual(compter_commentaires("x = 1\n"), 0)

    def test_commentaire_en_fin_de_ligne(self):
        # tokenize compte aussi les commentaires après du code
        self.assertEqual(compter_commentaires("x = 1  # hello\n# seul\n"), 2)

    def test_diese_dans_une_chaine_ne_compte_pas(self):
        self.assertEqual(compter_commentaires('s = "#pas un commentaire"\n'), 0)


class TestAnalyserCode(unittest.TestCase):
    def analyser(self, texte):
        return analyser_code(Path("faux.py"), texte)

    def test_fichier_vide(self):
        a = self.analyser("")
        self.assertTrue(a["est_vide"])
        self.assertEqual(a["fonctions"], [])
        self.assertIsNone(a["plus_grosse_fonction"])

    def test_compte_lignes_vides_et_code(self):
        a = self.analyser("x = 1\n\n# com\ny = 2\n")
        self.assertEqual(a["nb_lignes"], 4)
        self.assertEqual(a["vides"], 1)
        self.assertEqual(a["lignes_code"], 2)

    def test_detecte_fonctions_et_classes(self):
        code = "class A:\n    def m(self):\n        pass\n\ndef f():\n    pass\n"
        a = self.analyser(code)
        noms = [b["nom"] for b in a["fonctions"]]
        self.assertCountEqual(noms, ["m", "f"])
        self.assertEqual(a["classes"], [Bloc(nom="A", lignes=3)])

    def test_plus_grosse_fonction(self):
        code = "def petite():\n    pass\n\ndef grosse():\n    a = 1\n    b = 2\n    return a\n"
        a = self.analyser(code)
        self.assertEqual(a["plus_grosse_fonction"]["nom"], "grosse")

    def test_imports(self):
        a = self.analyser("import os, sys\nfrom pathlib import Path\nfrom . import x\n")
        self.assertEqual(a["imports"], ["os", "sys", "pathlib", "."])

    def test_syntaxe_invalide_leve_une_erreur(self):
        with self.assertRaises(SyntaxError):
            self.analyser("def f(:\n")


class TestParseur(unittest.TestCase):
    def test_lit_un_vrai_fichier(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "a.py"
            chemin.write_text("def f():\n    pass\n", encoding="utf-8")
            a = parseur(chemin)
            self.assertEqual(a["chemin"], chemin)
            self.assertEqual(len(a["fonctions"]), 1)

    def test_fichier_inexistant(self):
        with self.assertRaises(FileNotFoundError):
            parseur(Path("nexiste_pas.py"))

    def test_fichier_mal_encode_leve_une_erreur(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "latin1.py"
            # "é" en latin-1 = l'octet 0xE9, qui n'est pas de l'UTF-8 valide
            chemin.write_bytes("# café".encode("latin-1"))
            with self.assertRaises(UnicodeDecodeError):
                parseur(chemin)


if __name__ == "__main__":
    unittest.main()
