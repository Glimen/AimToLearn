# Changelog — AimToLearn

Une section par version publiée (tag `vX.Y.Z`, exe Windows joint à la release GitHub), la plus
récente en haut ; ce qui n'est pas encore tagué va dans `[Non publié]`. La version du jeu vit
dans `version.py` et prend +1 à chaque commit depuis la 0.0.6.

## [Non publié]

### Maintenance
- Intégration continue : la version web se compile et se publie à chaque push sans les
  tests, lancés en local ; la release les lance avant de construire l'exe (un échec
  bloque la release)

## [0.1.0] — 2026-12-12

### Jeu
- 11 nouveaux niveaux, rangés du plus simple au plus dur parmi les anciens (24 niveaux en
  tout) : les bords, dans l'ordre, feu rouge feu vert, l'info-bulle, le menu (clic droit puis
  choix d'une ligne), clic maintenu, petit glisser-déposer, suivre le chemin, le curseur,
  redimensionner une fenêtre, sélection au lasso. Chacun a sa démonstration animée
- Niveau des bords : la flèche ne peut plus sortir de la fenêtre pendant le niveau (version
  desktop)
- Choix du niveau : sur 3 colonnes. Une progression sauvegardée par une version précédente
  garde son numéro de niveau, qui ne désigne plus forcément le même niveau
- Consigne d'un niveau ouvert depuis le choix du niveau : un bouton « Changer de niveau »
  (ou Échap) ramène au choix, en cas d'erreur de niveau
- Tableau des scores : un bouton efface un score, un autre les efface tous ; il faut écrire
  « EFFACER » pour confirmer
- Bilan de niveau : le bouton « Terminer » devient « Abandonner »
- Menu principal : un bouton en haut à droite coupe ou remet le son (enceinte barrée quand il
  est coupé) ; le choix est gardé d'une partie à l'autre
- Menu principal : le numéro de version s'affiche en bas à droite
- Version navigateur : l'image n'est plus jamais étirée ; elle occupe la plus grande place
  possible dans la fenêtre en gardant ses proportions

### Maintenance
- `version.py` : seule source de la version ; le build de l'exe (`release.yml`, ex-`windows-exe.yml`)
  refuse un tag différent de la version
- Dépendances figées (`pygame-ce`, `pygbag`, `pyinstaller`) dans `requirements.txt`, le
  workflow de release et `build_windows.bat`
- `README.md`, `CLAUDE.md`, ce `CHANGELOG.md` et `.gitattributes` commun aux projets du studio

## [0.0.5] — 2026-12-12

- Tutoriels : la démonstration du geste joue la même gerbe de particules que le jeu quand la
  cible est touchée, à la place de l'anneau vert
- Page d'accueil web : le message d'invite s'affiche enfin avec ses accents

## [0.0.4] — 2026-12-12

- Nouveau look : police Nunito, fond en dégradé, titres avec ombre, cartes derrière les bilans
  et les scores, boutons en relief agrandis au survol
- Cibles en anneaux ou en coeur clair avec ombre portée, gerbe de particules quand une cible
  est touchée, barre de progression du niveau
- Splash Copper Tortoise en v1.2.0 (tortue redessinée, titre en dégradé)

## [0.0.3] — 2026-09-27

- Splash Copper Tortoise au lancement ; page d'accueil web aux couleurs du splash
- Seuil de réussite d'un niveau à 65 %
- Niveaux 12 et 13 : quadrillage dont une case s'allume (14 px puis 7 px)
- « Épreuve finale » renommée « Le grand défi » ; niveau 5 : cibles visibles 4 s au lieu de 6

## [0.0.2] — 2026-09-26

- Choix du niveau de départ parmi les niveaux atteints ; seule une partie commencée au
  niveau 1 entre au tableau des scores
- Niveau 8 : forme à chercher annoncée et unique pour tout le niveau, sans compte à rebours
  quand il y a des leurres

## [0.0.1] — 2026-09-26

- Premier jet : 11 niveaux progressifs pour apprendre la souris (taille, mouvement, durée de
  vie, formes, double-clic, clic droit, glisser-déposer, molette), démonstration du geste
  avant chaque niveau, scores de précision, de vitesse (loi de Fitts) et global, tableau des
  meilleurs scores
- Version navigateur (pygbag, GitHub Pages) et exe Windows (PyInstaller)
