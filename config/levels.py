"""Definition des niveaux du mode debutant (donnees pures, sans logique).

Les niveaux sont ranges du plus simple au plus dur ; la progression sauvegardee
est l'index du niveau le plus avance debloque.
"""

from dataclasses import dataclass

from config.settings import IS_WEB, TARGETS_PER_LEVEL

# Gestes attendus du joueur
GESTURE_CLICK = "click"
GESTURE_DOUBLE_CLICK = "double_click"
GESTURE_RIGHT_CLICK = "right_click"
GESTURE_DRAG = "drag"
GESTURE_SCROLL = "scroll"
GESTURE_HOLD = "hold"  # appui maintenu sur la cible
GESTURE_HOVER = "hover"  # survol sans clic (info-bulle)
GESTURE_PATH = "path"  # suivre un chemin sans en sortir
GESTURE_MENU = "menu"  # clic droit puis choix dans un menu contextuel
GESTURE_LASSO = "lasso"  # selection rectangulaire
GESTURE_SLIDER = "slider"  # curseur a regler
GESTURE_RESIZE = "resize"  # redimensionnement d'une fenetre

ALL_SHAPES = ("circle", "square", "triangle", "star")


@dataclass(frozen=True)
class LevelConfig:
    """Parametres d'un niveau.

    Attributes:
        name: Nom affiche.
        instruction: Consigne affichee avant le debut du niveau.
        gesture: Geste attendu (constantes GESTURE_*).
        size: Taille de la cible en pixels (diametre / cote).
        speed: Vitesse de deplacement en px/s (0 = cible fixe).
        lifetime: Duree de vie d'une cible en secondes (None = illimitee).
        shapes: Formes possibles pour la cible.
        decoys: Nombre de leurres affiches en meme temps que la cible.
        morph_interval: Intervalle de changement de forme en secondes (None = jamais).
        zone_size: Taille de la zone de depot (glisser-deposer), largeur de la marque
            a atteindre (curseur).
        grid: Vrai pour afficher un quadrillage dont la cible est une case.
        target_count: Nombre de cibles du niveau.
        sequence: Taille d'une serie de cibles numerotees a cliquer dans l'ordre (0 = non).
        forbidden_ratio: Part des cibles interdites (rouges, a ne pas cliquer).
        edges: Vrai pour placer les cibles contre les bords de la zone de jeu.
        dwell_time: Duree a tenir sur la cible (appui maintenu, survol), en secondes.
        tolerance: Ecart accepte sur chaque cote (redimensionnement), en pixels.
    """

    name: str
    instruction: str
    gesture: str = GESTURE_CLICK
    size: int = 100
    speed: float = 0.0
    lifetime: float | None = None
    shapes: tuple[str, ...] = ("circle",)
    decoys: int = 0
    morph_interval: float | None = None
    zone_size: int = 0
    grid: bool = False
    target_count: int = TARGETS_PER_LEVEL
    sequence: int = 0
    forbidden_ratio: float = 0.0
    edges: bool = False
    dwell_time: float = 0.0
    tolerance: int = 0


LEVELS: tuple[LevelConfig, ...] = (
    LevelConfig(
        name="Grosse cible",
        instruction="Place la flèche sur le rond et fais un clic gauche.",
        size=160,
    ),
    LevelConfig(
        name="Cible moyenne",
        instruction="Même exercice, mais la cible est plus petite.",
        size=100,
    ),
    LevelConfig(
        name="Petite cible",
        instruction="Vise bien : la cible est petite.",
        size=60,
    ),
    LevelConfig(
        name="Les bords",
        # En desktop la fleche est retenue dans la fenetre pendant ce niveau ; dans le
        # navigateur elle peut en sortir, l'astuce du bord qui arrete la fleche est fausse
        instruction=(
            "Les cibles sont collées au bord de la fenêtre. Vise bien sans dépasser."
            if IS_WEB
            else "Les cibles sont collées au bord. Astuce : la flèche ne peut pas sortir "
            "de la fenêtre, tu peux foncer vers le bord."
        ),
        size=70,
        shapes=("square",),
        edges=True,
    ),
    LevelConfig(
        name="Dans l'ordre",
        instruction="Des ronds numérotés apparaissent. Clique dessus dans l'ordre : 1, 2, 3...",
        size=70,
        sequence=5,
    ),
    LevelConfig(
        name="Feu rouge, feu vert",
        instruction="Clique sur les ronds verts. Les ronds rouges barrés sont interdits : "
        "laisse-les disparaître sans cliquer.",
        size=90,
        lifetime=2.5,
        forbidden_ratio=0.35,
    ),
    LevelConfig(
        name="Contre la montre",
        instruction="Clique sur la cible avant qu'elle disparaisse. "
        "Le cercle jaune montre le temps restant.",
        size=90,
        lifetime=3.0,
    ),
    LevelConfig(
        name="Cible mobile",
        instruction="La cible se déplace lentement. Suis-la et clique dessus.",
        size=90,
        speed=80.0,
        lifetime=4.0,
    ),
    LevelConfig(
        name="L'info-bulle",
        instruction="Pose la flèche sur la cible et attends, SANS cliquer, que l'anneau "
        "se remplisse et que l'info-bulle s'affiche.",
        gesture=GESTURE_HOVER,
        size=70,
        target_count=10,
        dwell_time=1.0,
    ),
    LevelConfig(
        name="Double-clic",
        instruction="Fais deux clics gauches rapides sur la cible.",
        gesture=GESTURE_DOUBLE_CLICK,
        size=100,
    ),
    LevelConfig(
        name="Clic droit",
        instruction="Clique sur la cible avec le bouton DROIT de la souris.",
        gesture=GESTURE_RIGHT_CLICK,
        size=100,
    ),
    LevelConfig(
        name="Le menu",
        instruction="Fais un clic droit sur le fichier : un menu s'ouvre. Choisis ensuite "
        "le mot demandé avec un clic gauche.",
        gesture=GESTURE_MENU,
        size=80,
        shapes=("square",),
        target_count=10,
    ),
    LevelConfig(
        name="La bonne forme",
        instruction="Plusieurs formes apparaissent. Clique seulement sur ta forme.",
        size=90,
        lifetime=5.0,
        shapes=ALL_SHAPES,
        decoys=3,
    ),
    LevelConfig(
        name="Clic maintenu",
        instruction="Appuie sur la cible avec le clic gauche et garde le bouton enfoncé, "
        "sans bouger, jusqu'à ce que l'anneau soit plein.",
        gesture=GESTURE_HOLD,
        size=90,
        target_count=10,
        dwell_time=1.0,
    ),
    LevelConfig(
        name="Glisser-déposer",
        instruction="Garde le clic gauche enfoncé sur le rond, amène-le dans le "
        "carré vert, puis relâche.",
        gesture=GESTURE_DRAG,
        size=70,
        zone_size=140,
    ),
    LevelConfig(
        name="Petit glisser-déposer",
        instruction="Même geste, avec un rond et un carré plus petits : dépose bien au centre.",
        gesture=GESTURE_DRAG,
        size=45,
        zone_size=80,
    ),
    LevelConfig(
        name="Suivre le chemin",
        instruction="Pose la flèche sur le rond vert, puis suis le chemin jusqu'au rond "
        "jaune sans toucher les bords. Pas besoin de cliquer.",
        gesture=GESTURE_PATH,
        size=70,
        target_count=8,
    ),
    LevelConfig(
        name="Le curseur",
        instruction="Attrape le bouton rond du curseur avec le clic gauche, fais-le glisser "
        "jusqu'à la marque jaune, puis relâche.",
        gesture=GESTURE_SLIDER,
        size=34,
        zone_size=24,
        target_count=10,
    ),
    LevelConfig(
        name="Redimensionner",
        instruction="Attrape le bord ou le coin de la fenêtre et tire-le pour qu'elle "
        "prenne la taille du cadre en pointillés.",
        gesture=GESTURE_RESIZE,
        target_count=8,
        tolerance=12,
    ),
    LevelConfig(
        name="Sélection au lasso",
        instruction="Appuie dans le vide, garde le bouton enfoncé et trace un rectangle "
        "autour de tous les ronds verts, sans toucher les rouges.",
        gesture=GESTURE_LASSO,
        size=44,
        decoys=4,
        target_count=8,
    ),
    LevelConfig(
        name="Molette",
        instruction="La cible est cachée plus haut ou plus bas. Fais tourner la "
        "molette pour la trouver, puis clique dessus.",
        gesture=GESTURE_SCROLL,
        size=80,
    ),
    LevelConfig(
        name="Le grand défi",
        instruction="Petite, rapide, et elle change de forme. Bonne chance !",
        size=55,
        speed=220.0,
        lifetime=4.0,
        shapes=ALL_SHAPES,
        morph_interval=1.0,
    ),
    # Niveaux de precision : la case fait 1/4 du plus petit rond des niveaux
    # precedents (55 px, grand defi), puis encore moitie moins
    LevelConfig(
        name="Précision",
        instruction="Une case du quadrillage s'allume : clique dessus. "
        "Elle est toute petite : vise bien.",
        size=14,
        shapes=("square",),
        grid=True,
    ),
    LevelConfig(
        name="Précision extrême",
        instruction="Même exercice, avec des cases deux fois plus petites. "
        "Prends ton temps pour bien viser.",
        size=7,
        shapes=("square",),
        grid=True,
    ),
)
