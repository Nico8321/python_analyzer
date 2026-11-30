import unittest
from pathlib import Path

from parser import Analyse
from structure import dossiers_peu_utilises, fichiers_gros, fichiers_principaux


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
