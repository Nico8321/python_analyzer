import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from main import analyser_fichiers, main


def creer_projet(dossier: str) -> Path:
    """Crée un petit projet de test : un fichier valide et un fichier cassé."""
    projet = Path(dossier) / "projet"
    projet.mkdir()
    (projet / "main.py").write_text(
        "import os\n\ndef f():\n    pass\n", encoding="utf-8"
    )
    (projet / "casse.py").write_text("def f(:\n", encoding="utf-8")
    (projet / "README.md").write_text("# Projet\n", encoding="utf-8")
    return projet


def lancer_main(arguments: list[str]) -> str:
    """Lance main() avec ces arguments et renvoie ce qui a été affiché."""
    sortie = io.StringIO()
    with patch("sys.argv", ["main.py"] + arguments), redirect_stdout(sortie):
        main()
    return sortie.getvalue()


class TestAnalyserFichiers(unittest.TestCase):
    def test_fichier_valide_va_dans_analyses(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "a.py"
            fichier.write_text("def f():\n    pass\n", encoding="utf-8")
            analyses, illisibles = analyser_fichiers([fichier])
            self.assertEqual(len(analyses), 1)
            self.assertEqual(analyses[0]["chemin"], fichier)
            self.assertEqual(analyses[0]["lignes_code"], 2)
            self.assertEqual(illisibles, [])

    def test_fichier_casse_va_dans_illisibles(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "casse.py"
            fichier.write_text("def f(:\n", encoding="utf-8")
            analyses, illisibles = analyser_fichiers([fichier])
            self.assertEqual(analyses, [])
            self.assertEqual(len(illisibles), 1)
            self.assertEqual(illisibles[0][0], fichier)
            self.assertTrue(illisibles[0][1])  # un message d'erreur est présent

    def test_fichier_mal_encode_va_dans_illisibles(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "latin1.py"
            fichier.write_bytes("# café".encode("latin-1"))
            analyses, illisibles = analyser_fichiers([fichier])
            self.assertEqual(analyses, [])
            self.assertEqual(illisibles[0][0], fichier)

    def test_continue_apres_un_fichier_casse(self):
        with tempfile.TemporaryDirectory() as dossier:
            casse = Path(dossier) / "casse.py"
            valide = Path(dossier) / "valide.py"
            casse.write_text("def f(:\n", encoding="utf-8")
            valide.write_text("x = 1\n", encoding="utf-8")
            analyses, illisibles = analyser_fichiers([casse, valide])
            self.assertEqual(len(analyses), 1)
            self.assertEqual(len(illisibles), 1)

    def test_liste_vide(self):
        self.assertEqual(analyser_fichiers([]), ([], []))


class TestMain(unittest.TestCase):
    def test_affiche_le_rapport_txt_par_defaut(self):
        with tempfile.TemporaryDirectory() as dossier:
            projet = creer_projet(dossier)
            texte = lancer_main([str(projet)])
            self.assertIn("Rapport d'analyse : projet", texte)
            self.assertIn("casse.py", texte)  # signalé comme illisible

    def test_ecrit_un_rapport_json(self):
        with tempfile.TemporaryDirectory() as dossier:
            projet = creer_projet(dossier)
            sortie = Path(dossier) / "rapport.json"
            message = lancer_main(
                [str(projet), "--format", "json", "--sortie", str(sortie)]
            )
            self.assertIn("Rapport écrit dans", message)
            rapport = json.loads(sortie.read_text(encoding="utf-8"))
            self.assertEqual(rapport["statistiques"]["fichiers_analyses"], 1)
            self.assertEqual(rapport["statistiques"]["fichiers_illisibles"], 1)

    def test_ecrit_un_rapport_html(self):
        with tempfile.TemporaryDirectory() as dossier:
            projet = creer_projet(dossier)
            sortie = Path(dossier) / "rapport.html"
            lancer_main([str(projet), "--format", "html", "--sortie", str(sortie)])
            self.assertTrue(
                sortie.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
            )

    def test_ne_modifie_pas_le_projet_analyse(self):
        with tempfile.TemporaryDirectory() as dossier:
            projet = creer_projet(dossier)
            avant = sorted(projet.rglob("*"))
            lancer_main([str(projet)])
            self.assertEqual(sorted(projet.rglob("*")), avant)

    def test_dossier_introuvable_affiche_un_message(self):
        texte = lancer_main(["nexiste_pas"])
        self.assertIn("Dossier introuvable", texte)

    def test_sortie_impossible_affiche_un_message(self):
        with tempfile.TemporaryDirectory() as dossier:
            projet = creer_projet(dossier)
            sortie = Path(dossier) / "nexiste_pas" / "rapport.txt"
            texte = lancer_main([str(projet), "--sortie", str(sortie)])
            self.assertIn("Impossible d'écrire le rapport", texte)

    def test_format_invalide_est_refuse(self):
        with tempfile.TemporaryDirectory() as dossier:
            projet = creer_projet(dossier)
            with patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
                lancer_main([str(projet), "--format", "pdf"])
