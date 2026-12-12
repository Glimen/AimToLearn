"""Niveau "Suivre le chemin" : aller d'un rond a l'autre sans sortir d'un couloir.

C'est le geste des sous-menus, qui se ferment des qu'on sort de leur bande.
Le chemin est un escalier de paliers horizontaux relies par des marches verticales.
"""

import math
import random

from config.levels import LevelConfig
from game import round as rnd
from game.scoring import steering_index
from lib.geometry import Area, distance_to_polyline

Point = tuple[float, float]

_PATH_STEPS = 3  # nombre de paliers horizontaux
_MIN_STEP_GAP = 110.0  # ecart vertical minimal entre deux paliers (px)
_SAMPLE_STEP = 4.0  # pas de verification entre deux positions du curseur (px)
_END_RATIO = 0.5  # le rond d'arrivee est atteint a moins de _END_RATIO rayon de son centre
_MAX_TRIES = 50  # essais pour ecarter deux paliers


class PathRound(rnd.LevelRound):
    """Un chemin par cible : poser la fleche sur le depart, puis suivre le couloir jusqu'a l'arrivee.

    Precision : chaque trajet tente (reussi ou sorti du chemin) compte comme une action.

    Attributes:
        path: Sommets du chemin, du depart a l'arrivee (vide apres la fin).
        tracking: Vrai pendant un trajet (fleche partie du rond de depart).
    """

    def __init__(
        self, level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
    ) -> None:
        super().__init__(level, viewport, rng, total_targets)
        self.path: list[Point] = []
        self.tracking = False
        self._last: Point = (0.0, 0.0)  # derniere position verifiee du curseur

    @property
    def half_width(self) -> float:
        """Demi-largeur du couloir, aussi rayon des ronds de depart et d'arrivee."""
        return self.level.size / 2

    def press(self, button: int, pos: Point) -> str:
        """Les clics ne servent a rien ici : ils ne sont pas comptes."""
        return rnd.NONE

    def motion(self, pos: Point) -> str:
        """Demarre le trajet sur le rond de depart, puis verifie que la fleche reste dans le couloir.

        Le trajet entre deux positions est verifie par petits pas : un geste rapide
        ne doit pas pouvoir couper un virage.
        """
        if not self.path:
            return rnd.NONE
        if not self.tracking:
            if math.dist(pos, self.path[0]) <= self.half_width:
                self.tracking = True
                self._last = pos
                self._spawn_time = self.now  # la vitesse se mesure sur le trajet seul
                return rnd.PROGRESS
            return rnd.NONE
        steps = max(1, int(math.dist(self._last, pos) / _SAMPLE_STEP))
        for i in range(1, steps + 1):
            p = _lerp(self._last, pos, i / steps)
            if distance_to_polyline(p[0], p[1], self.path) > self.half_width:
                self.tracking = False
                self.stats.clicks += 1  # trajet rate
                return rnd.OFF_PATH
            if math.dist(p, self.path[-1]) <= self.half_width * _END_RATIO:
                self.stats.clicks += 1
                self.stats.clicks_on_target += 1
                return self._hit(pos)
        self._last = pos
        return rnd.NONE

    def _spawn(self, cursor: Point) -> None:
        """Trace le chemin suivant, ou termine le niveau."""
        self.tracking = False
        if self.stats.resolved >= self.stats.total_targets:
            self.path = []
            self.finished = True
            return
        self.path = self._make_path(cursor)
        length = sum(math.dist(a, b) for a, b in zip(self.path, self.path[1:]))
        self._spawn_time = self.now
        self._fitts_bits = steering_index(length, self.level.size)

    def _make_path(self, cursor: Point) -> list[Point]:
        """Escalier de _PATH_STEPS paliers d'un bord a l'autre de la zone de jeu.

        Le depart est pris du cote oppose au curseur : il faut d'abord aller le chercher.
        """
        vp = self.viewport
        margin = self.half_width + 20
        left, right = vp.x + margin, vp.x + vp.w - margin
        top, bottom = vp.y + margin, vp.y + vp.h - margin
        # Abscisses des marches : regulierement espacees, avec un peu de hasard
        span = (right - left) / _PATH_STEPS
        xs = [left] + [left + i * span + self.rng.uniform(-span / 4, span / 4) for i in range(1, _PATH_STEPS)] + [right]
        ys: list[float] = []
        for _ in range(_PATH_STEPS):
            y = self.rng.uniform(top, bottom)
            for _ in range(_MAX_TRIES):
                if not ys or abs(y - ys[-1]) >= _MIN_STEP_GAP:
                    break
                y = self.rng.uniform(top, bottom)
            ys.append(y)
        points: list[Point] = []
        for i, y in enumerate(ys):
            points += [(xs[i], y), (xs[i + 1], y)]
        # Depart du cote oppose au curseur
        if math.dist(cursor, points[0]) < math.dist(cursor, points[-1]):
            points.reverse()
        return points


def _lerp(a: Point, b: Point, ratio: float) -> Point:
    """Interpolation lineaire entre deux points."""
    return a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio
