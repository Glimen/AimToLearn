# AimToLearn

Jeu éducatif du studio Copper Tortoise pour apprendre à utiliser la souris avec précision :
24 niveaux progressifs (taille, bords, ordre, cibles interdites, mouvement, durée de vie,
info-bulle, double-clic, clic droit, menu contextuel, formes, clic maintenu, glisser-déposer,
chemin à suivre, curseur, redimensionnement de fenêtre, sélection au lasso, molette, précision), une démonstration du geste avant chaque niveau, des
scores de précision, de vitesse (loi de Fitts) et global, et un tableau des meilleurs scores.

Jouer dans le navigateur : https://glimen.github.io/AimToLearn/ ; exe Windows dans les
releases GitHub.

## Prérequis

- Python 3.10 ou plus (3.12 en développement et en CI)
- Dépendances figées dans `requirements.txt` : `pygame-ce` pour jouer, `pygbag` et
  `pyinstaller` pour construire
- Le splash Copper Tortoise est un sous-module git privé :
  `git submodule update --init` (accès en lecture au dépôt du splash requis)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Lancer et vérifier

| Commande | Rôle |
|---|---|
| `.venv/bin/python main.py` | Lance le jeu (desktop) |
| `python3 -m unittest discover -s tests -t .` | Tests de la logique (bibliothèque standard seulement) |
| `.venv/bin/python -m pygbag --build --template web/index.tmpl .` | Version navigateur dans `build/web/` (sans `--build` : serveur local sur http://localhost:8000) |
| `build_windows.bat` (sous Windows, depuis un dossier `C:\...`) | Exe Windows autonome `dist\AimToLearn.exe` |

Scores, progression et réglages (son coupé) : `scores.json`, `progress.json` et
`settings.json` à la racine du projet en
développement (ignorés par git), `%APPDATA%\AimToLearn` pour l'exe, stockage du navigateur
(localStorage) pour la version web.

## Intégration continue (GitHub Actions)

Règle du studio : les tests se lancent en local avant de pousser
(`python -m unittest discover -s tests -t .`) ; la version web compile sans eux, la release
les lance avant de construire l'exe.

- **Version web** (`.github/workflows/web.yml`) : à chaque push sur `main`, build pygbag publié
  sur GitHub Pages, **sans les tests**.
- **Exe Windows** (`.github/workflows/release.yml`) : en poussant un tag `vX.Y.Z` égal à
  `__version__` de `version.py`, tests (un échec bloque la release), puis l'exe est construit
  et joint à une release GitHub ; lancé à la
  main, il reste en artefact du run. Secret requis : `SPLASH_REPO_TOKEN` (lecture seule sur le
  dépôt du splash, pour le sous-module).

## Version et publication

La version vit dans `version.py` et prend +1 sur le dernier numéro à chaque commit. Publier :
décrire les changements dans `CHANGELOG.md`, committer, puis
`git tag v0.0.6 && git push origin v0.0.6` (le tag doit égaler la version).

## Organisation

- `main.py` : point d'entrée (boucle asynchrone, exigée par pygbag) ; `version.py` : version
- `config/` : réglages (`settings.py`) et définition des niveaux (`levels.py`)
- `game/` : déroulement d'un niveau, cibles, scores, progression, démonstration, rendu ;
  `game/rounds/` : un fichier par geste à mise en scène propre (menu, chemin, lasso...) ;
  `game/scenes/` : un écran par fichier
- `lib/` : briques réutilisables (géométrie, interface, fenêtre de confirmation, son, stockage,
  journal)
- `web/index.tmpl` : page d'accueil de la version navigateur
- `vendor/copper_tortoise_identity/` : splash du studio (sous-module, tag figé)
- `tests/` : tests `unittest`

Conventions communes aux projets du studio : `CONVENTIONS.md` du dépôt du splash.

## Crédits

Police Nunito (SIL Open Font License, `assets/fonts/OFL.txt`) ; police du splash DejaVu Sans
(licence dans le sous-module).
