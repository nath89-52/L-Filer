# L-Filer

**Un environnement de gestion de fichiers modulaire, personnalisable et open source.**

L-Filer est une application de bureau conçue pour réunir des outils de gestion de fichiers dans une interface unique. Son architecture repose sur des modules indépendants : chacun peut être activé, désactivé et développé séparément.

Le projet vise Windows et Linux et privilégie une expérience locale, native et personnalisable.

## Fonctionnalités

- **Architecture modulaire** — les fonctionnalités sont organisées en modules indépendants.
- **Interface personnalisable** — choisissez et organisez vos modules, réordonnez la barre latérale et épinglez vos favoris.
- **Thèmes** — thèmes intégrés et personnalisations de couleurs, de typographie, de densité et de zoom.
- **Personnalisation par module** — les modules peuvent adapter leur apparence au thème global ou définir leurs propres réglages visuels.
- **Gestion des thèmes** — enregistrez, importez et exportez vos thèmes, et suivez éventuellement le mode clair/sombre du système.
- **Raccourcis configurables** — personnalisez les raccourcis clavier disponibles.
- **Préférences persistantes** — vos choix d'interface et de configuration sont sauvegardés.
- **Animations optionnelles** — désactivez-les si vous préférez une interface plus sobre.

## Modules

L-Filer est pensé pour accueillir différents outils autour des fichiers, par exemple :

- analyse et recherche de fichiers en double ;
- organisation automatique de fichiers ;
- sauvegarde et gestion de backups.

L'application fournit une architecture permettant de développer des modules séparément. Les idées ci-dessus décrivent des usages possibles et ne signifient pas que chaque module est déjà inclus.

## Technologies

- Python 3.10+
- PySide6 / Qt
- [pytest](https://pytest.org/) pour les tests

## Installation pour le développemen
<details>
  <summary><h1>Windows:</h1></summary>
  Prérequis : Python 3.10 ou plus récent et Git.
  ```bash
  winget install Python.Python.3.12
  winget install Git.Git
  ```
  ```bash
  cd $HOME\Documents
  git clone https://github.com/nath89-52/L-Filer.git L-Filer-phase-test
  cd L-Filer-phase-test
  py -m venv .venv
  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
  .venv\Scripts\activate
  pip install -e ".[dev]"
  pytest
  python -m l_filer
  ```



Clonez le dépôt puis installez le projet dans un environnement virtuel :

```bash
git clone https://github.com/nath89-52/L-Filer.git
cd L-Filer

python -m venv .venv
```

Activez l'environnement virtuel :

**Linux**
```bash
source .venv/bin/activate
```

**Windows (PowerShell)**
```powershell
.venv\Scripts\Activate.ps1
```

Installez L-Filer en mode développement et lancez-le :

```bash
python -m pip install -e .
python -m l_filer
```

Pour installer les outils de développement et lancer les tests :

```bash
python -m pip install -e ".[dev]"
pytest
```

## Contribuer

L-Filer est un projet open source en développement. Les contributions, idées de modules, retours de bugs et améliorations sont les bienvenus.

Avant de proposer une modification importante, ouvrez une issue afin de discuter de l'idée.

## Licence

La licence du projet sera précisée ici lorsque le choix de licence sera finalisé.




# test tkt

