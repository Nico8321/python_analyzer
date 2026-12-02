# Analyseur de projets Python

Outil en ligne de commande qui analyse automatiquement un projet Python existant :
il parcourt son arborescence, examine chaque fichier source avec le module `ast`,
identifie les dépendances, évalue l'organisation du projet et génère un rapport
au format **TXT**, **JSON** ou **HTML**.

L'analyse est en lecture seule : les fichiers du projet analysé ne sont jamais modifiés.

Projet réalisé dans le cadre du module _B3 – T1 Scripting en Python_ (ESGI).

## Prérequis

- Python **3.11 ou supérieur**
- Aucune dépendance externe : l'outil n'utilise que la bibliothèque standard.

## Utilisation

Les commandes se lancent depuis le dossier `src/` :

```bash
cd src
python3 main.py <chemin_du_projet> [options]
```

| Option           | Rôle                                                                 | Valeur par défaut          |
| ---------------- | -------------------------------------------------------------------- | -------------------------- |
| `chemin_dossier` | Dossier du projet à analyser (obligatoire)                           |                            |
| `--format`       | Format du rapport : `txt`, `json` ou `html`                          | `txt`                      |
| `--sortie`       | Fichier où écrire le rapport                                         | affichage dans le terminal |
| `--taille_seuil` | Taille (en octets) au-delà de laquelle un fichier est « volumineux » | `1024`                     |

### Exemples

```bash
# Rapport texte affiché dans le terminal
python3 main.py ../dossier_pour_test

# Rapport HTML écrit dans un fichier
python3 main.py ../dossier_pour_test --format html --sortie ../exemples/rapport.html

# Rapport JSON avec un seuil de fichiers volumineux à 2 Ko
python3 main.py ../dossier_pour_test --format json --sortie rapport.json --taille_seuil 2048
```

Le dossier de destination de `--sortie` doit déjà exister.

## Contenu du rapport

1. **Présentation** : nom et chemin du projet, date de l'analyse, fichiers principaux, arborescence.
2. **Statistiques globales** : nombre de fichiers et de dossiers, taille totale,
   lignes (code, commentaires, vides), nombre de fonctions, de classes et d'imports.
3. **Fichiers Python analysés** : détail par fichier.
4. **Principales fonctions et classes** : les 5 plus volumineuses du projet.
5. **Dépendances** : modules externes utilisés, dépendances déclarées dans
   `requirements.txt`, dépendances déclarées mais non utilisées.
6. **Anomalies et points d'attention** : fichiers vides, illisibles, potentiellement
   inutilisés, volumineux, avec beaucoup de code, dossiers peu utilisés, incohérences.
7. **Synthèse** : chiffres clés et nombre total de points d'attention.

Des exemples de rapports générés sur le projet `dossier_pour_test/` se trouvent dans
le dossier [`exemples/`](exemples/).

## Architecture

```
python_analyzer/
├── README.md
├── dossier_pour_test/      Projet d'exemple analysé (contient des cas particuliers)
├── exemples/               Rapports générés (TXT, JSON, HTML)
└── src/
    ├── main.py             Point d'entrée : lit les arguments et enchaîne les étapes
    ├── config.py           Réglages (dossiers exclus, seuils, fichiers principaux…)
    ├── scanner.py          Parcours de l'arborescence et tri des fichiers
    ├── parser.py           Analyse d'un fichier Python (ast + tokenize)
    ├── dependencies.py     Analyse des imports et de requirements.txt
    ├── structure.py        Analyse de l'organisation du projet
    ├── reporter.py         Construction du rapport et export TXT / JSON / HTML
    └── tests/              Tests automatisés (unittest)
```

### Déroulement d'une analyse

`main.py` joue le rôle de chef d'orchestre : les modules ne s'appellent pas entre eux,
chacun renvoie son résultat à `main.py`, qui le transmet à l'étape suivante.

```
scanner_dossier ──→ fichiers, dossiers, tailles
       │
       ▼
parseur (pour chaque .py) ──→ analyses + fichiers illisibles
       │
       ▼
analyser_dependances ──→ ResultatDependances
       │
       ▼
analyser_structure ──→ ResultatStructure
       │
       ▼
construire_rapport ──→ dictionnaire du rapport
       │
       ▼
exporter_txt / exporter_json / exporter_html ──→ terminal ou fichier
```

### Rôle de chaque module

- **scanner.py** : parcourt le projet récursivement en ignorant `.git`, `venv`, `.venv`
  et `__pycache__`, puis range chaque élément en fichiers Python, sous-dossiers,
  fichiers de configuration ou autres fichiers. Il calcule aussi les tailles et repère
  les fichiers volumineux.
- **parser.py** : pour chaque fichier, compte les lignes de code, les commentaires
  (avec `tokenize`, car `ast` ne les voit pas) et les lignes vides, puis extrait avec `ast`
  les fonctions, les classes et les imports, ainsi que la taille de chaque bloc.
- **dependencies.py** : recense les modules importés, écarte ceux de la bibliothèque
  standard (`sys.stdlib_module_names`) et ceux du projet lui-même, puis compare
  le résultat avec `requirements.txt`. Il détecte aussi les fichiers que le projet
  n'importe jamais.
- **structure.py** : identifie les fichiers principaux (`main.py`, `__init__.py`…),
  les fichiers avec beaucoup de code, les dossiers peu ou pas utilisés et les
  incohérences d'organisation, puis dessine l'arborescence.
- **reporter.py** : rassemble tous les résultats dans un dictionnaire, puis l'exporte
  dans le format demandé.

### Gestion des erreurs

- **Dossier introuvable** : un message clair s'affiche et l'analyse s'arrête.
- **Fichier Python illisible** (syntaxe invalide, encodage non UTF-8, fichier disparu) :
  le fichier est noté comme illisible dans le rapport, et l'analyse **continue**.
- **Écriture du rapport impossible** : un message clair s'affiche.
- **Noms de fichiers** : ils sont échappés dans le rapport HTML.

## Règles d'analyse

| Point analysé                     | Règle appliquée                                                                     |
| --------------------------------- | ----------------------------------------------------------------------------------- |
| Fichier volumineux                | taille supérieure à `--taille_seuil` (1024 octets par défaut)                       |
| Fichier avec beaucoup de code     | plus de 100 lignes de code (`SEUIL_LIGNES_CODE`)                                    |
| Fichier principal                 | `main.py`, `__init__.py`, `__main__.py`, `setup.py`                                 |
| Dossier peu utilisé               | contient 0 ou 1 fichier Python (sous-dossiers compris)                              |
| Fichier potentiellement inutilisé | aucun fichier du projet ne l'importe (hors fichiers principaux et fichiers de test) |

### Incohérences détectées

- un dossier qui contient des fichiers `.py` mais pas de `__init__.py` ;
- un fichier `test_*.py` rangé hors d'un dossier `tests/` ;
- un nom de fichier qui ne peut pas être importé (tiret, chiffre au début…) ;
- des dépendances externes utilisées sans fichier `requirements.txt` ;
- l'absence de README à la racine du projet.

Ces seuils et listes sont réglables dans `src/config.py`.

## Tests

Les tests utilisent `unittest` (bibliothèque standard). Depuis la racine du projet :

```bash
python3 -m unittest discover -s src/tests -t src -v
```

Ils couvrent le parcours récursif, la détection des fichiers Python, l'extraction
des classes et fonctions, le comptage des lignes, l'identification des imports,
la détection des dépendances, l'analyse de la structure, la génération des
rapports dans les trois formats et le comportement face aux fichiers illisibles
ou mal formés.

### Couverture de code (facultatif)

Avec l'outil [coverage](https://coverage.readthedocs.io/), qui n'est utile qu'au
développement :

```bash
python3 -m pip install coverage
python3 -m coverage run -m unittest discover -s src/tests -t src
python3 -m coverage html
open htmlcov/index.html
```

Le fichier `.coveragerc` exclut les tests eux-mêmes de la mesure.

**Résultat actuel : 156 tests, couverture globale de 99 %.** Tous les modules sont
couverts à 100 %, sauf `main.py` (98 %) : la seule ligne non couverte est l'appel
`main()` sous `if __name__ == "__main__":`, qui ne s'exécute qu'au lancement du script
depuis le terminal.

![Rapport de couverture des tests](docs/couverture_tests.png)

## Limites connues

- **Nom de paquet différent du nom importé** : un paquet peut porter dans
  `requirements.txt` un nom différent de celui utilisé dans `import`
  (`beautifulsoup4` / `bs4`, `Pillow` / `PIL`…). Les cas les plus courants sont gérés
  par `NOMS_IMPORT_PAQUETS` dans `config.py`. Les autres peuvent apparaître à tort
  comme « déclarés mais non utilisés ».
- **Fichiers inutilisés** : la détection est approximative. Un fichier chargé
  dynamiquement (`importlib`, `__import__`) ou lancé directement comme script sera signalé.
- **Dossiers sans `__init__.py`** : depuis Python 3.3, ils restent importables
  (_namespace packages_). Ce point est signalé comme une incohérence de convention,
  pas comme une erreur.
- **Encodage** : seuls les fichiers en UTF-8 sont analysés. Les autres sont signalés
  comme illisibles.
- **Fichiers de configuration** : seul `requirements.txt` est reconnu pour l'instant.
  D'autres fichiers (`pyproject.toml`, `setup.cfg`…) peuvent être ajoutés dans `config.py`.
