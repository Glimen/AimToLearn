# Projet : AimToLearn

Jeu éducatif du studio Copper Tortoise pour apprendre la souris (24 niveaux, scores de
précision, de vitesse et global). Desktop (pygame-ce), navigateur (pygbag, GitHub Pages) et
exe Windows (PyInstaller). Ce fichier est le contexte de référence du projet, versionné avec
le code ; commandes et CI dans `README.md`, idées en attente dans `TODO.md`. Règles communes
aux projets du studio : `CONVENTIONS.md` du dépôt du splash (copper_tortoise_identity).

**Dépôt public** : rien de secret ici ni ailleurs dans le dépôt (le splash, lui, est privé).

## Architecture

- `main.py` : point d'entrée seulement. Boucle **asynchrone** (`asyncio`) : obligatoire pour
  pygbag, qui doit rendre la main au navigateur à chaque image ; sans effet en desktop
- `config/settings.py` : constantes (affichage, règles, scores, couleurs `COLORS`) ;
  `config/levels.py` : les 24 niveaux (`LevelConfig`), du plus simple au plus dur
- `game/` : logique d'un niveau (`round.py` : clics, glisser, molette ; `rounds/` : une
  sous-classe par geste à mise en scène propre, menu, chemin, lasso..., créée par
  `create_round`), cibles, scores (loi de Fitts, loi de Steering pour le chemin), progression,
  tableau des scores, démonstration du geste (`demo.py` et `demo_widgets.py`, calculée à
  partir du temps écoulé, sans état), rendu (`render.py`, `render_widgets.py` pour les faux
  éléments d'interface) et effets ; `game/scenes/` : un écran par fichier
- Cibles interdites (rouges) toujours barrées de blanc : lisibles sans distinguer le rouge
  du vert
- `lib/` : géométrie, interface, fenêtre de confirmation à mot recopié (`dialog.py`), son,
  stockage (fichiers JSON en desktop, localStorage en web), journal (`logger.py`)
- Tests : logique pure, bibliothèque standard seulement (pas de pygame)

## Conventions de code

- PEP 8, typage explicite, docstrings, `logging` au lieu de `print()`, jamais d'`except:` nu
- Commentaires du code sans accents ; textes affichés au joueur avec leurs accents
- Textes du jeu en français seulement, écrits dans les scènes : pas encore de fichier de
  traduction (écart à la règle FR + EN du studio)

## Git / version

- L'utilisateur est l'auteur des commits ; message validé avant chaque commit ; jamais de
  `Co-Authored-By` ni de mention de Claude. Tout sur `main`
- **Version** : `__version__` dans `version.py`, seule source. +1 sur le dernier numéro à
  chaque commit (règle du studio du 2026-12-12, à partir de la 0.0.6)
- Changements notables dans `CHANGELOG.md`, section `[Non publié]` jusqu'au prochain tag
- Publier : tag `vX.Y.Z` égal à `__version__`, poussé ; `release.yml` lance les tests,
  construit l'exe et refuse un tag différent
- Tests **en local** avant de pousser : la version web (`web.yml`, à chaque push sur `main`)
  compile sans les tests, seule la release les lance (règle du studio du 2026-12-12, pour
  économiser les minutes GitHub)

## Version navigateur (pygbag)

- `pygbag.ini` exclut du paquet web les dossiers et fichiers inutiles (tests, venv, dossier
  `godot/` et tests du splash)
- Page d'accueil `web/index.tmpl` aux couleurs du splash. Piège connu (2026-12-12) : une
  chaîne passée de Python à JS par `platform.window` est relue en Latin-1 ; un texte accentué
  de la page est donc posé par une fonction JS de la page, appelée sans argument depuis Python

## Identité visuelle studio

- Splash Copper Tortoise en **sous-module git** `vendor/copper_tortoise_identity`, figé sur
  le tag v1.2.0 (pygbag n'installe pas de paquet depuis un dépôt git privé). Variante
  asynchrone `play_splash_async`. Mettre à jour : passer le sous-module sur un nouveau tag
- Tortue cachée (règle du studio) : `game/tortoise.py`, une petite tortue terrestre qui
  traverse le bas du menu principal en 45 s, 12 s après le lancement puis toutes les
  110 s. Purement décorative, position calculée à partir du temps écoulé ; appelée en une
  ligne par `MenuScene.draw`. Dessinée 4 fois plus grande puis réduite avec lissage (images
  de marche calculées une fois, en cache)

## Environnement local

- Développement sous WSL ; `.venv/` pour le desktop
- Exe Windows : `build_windows.bat`, à lancer sous Windows depuis un dossier `C:\...` (pas
  depuis `\\wsl$`), environnement de build `.venv-win`
