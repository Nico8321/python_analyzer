import tempfile
import unittest
from pathlib import Path

from dependencies import lire_requirements, comparaison_dependances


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

    def test_doit_renvoyer_les_dependances_non_utilise(self):
        requirements = {"a", "b", "c", "d"}
        dependances = {"a", "d"}
        self.assertEqual(comparaison_dependances(requirements, dependances), {"b", "c"})
