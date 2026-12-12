"""Gestes avec leur propre mise en scene : une sous-classe de LevelRound par fichier.

create_round choisit la classe qui convient au geste d'un niveau.
"""

import random

from config.levels import (
    GESTURE_HOLD,
    GESTURE_HOVER,
    GESTURE_LASSO,
    GESTURE_MENU,
    GESTURE_PATH,
    GESTURE_RESIZE,
    GESTURE_SLIDER,
    LevelConfig,
)
from game.round import LevelRound
from game.rounds.dwell import DwellRound
from game.rounds.lasso import LassoRound
from game.rounds.menu import MenuRound
from game.rounds.path import PathRound
from game.rounds.resize import ResizeRound
from game.rounds.slider import SliderRound
from lib.geometry import Area

_ROUND_CLASSES: dict[str, type[LevelRound]] = {
    GESTURE_HOLD: DwellRound,
    GESTURE_HOVER: DwellRound,
    GESTURE_PATH: PathRound,
    GESTURE_MENU: MenuRound,
    GESTURE_LASSO: LassoRound,
    GESTURE_SLIDER: SliderRound,
    GESTURE_RESIZE: ResizeRound,
}


def create_round(
    level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
) -> LevelRound:
    """Cree le deroulement adapte au geste du niveau (LevelRound pour les clics, glisser, molette).

    Args:
        level: Configuration du niveau.
        viewport: Zone de jeu visible a l'ecran.
        rng: Generateur aleatoire.
        total_targets: Nombre de cibles (None = celui du niveau).

    Returns:
        Le deroulement du niveau, pas encore demarre.
    """
    return _ROUND_CLASSES.get(level.gesture, LevelRound)(level, viewport, rng, total_targets)
