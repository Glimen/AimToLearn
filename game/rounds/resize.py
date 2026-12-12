"""Niveau "Redimensionner" : agrandir ou reduire une fausse fenetre par son bord ou son coin."""

import math
import random

from config.levels import LevelConfig
from game import round as rnd
from game.scoring import fitts_index
from lib.geometry import Area

Point = tuple[float, float]

HANDLE_RIGHT = "right"
HANDLE_BOTTOM = "bottom"
HANDLE_CORNER = "corner"
GRIP = 10.0  # demi-epaisseur de la bande attrapable le long d'un bord (px)
CORNER_GRIP = 16.0  # demi-cote du carre attrapable au coin (px)
MIN_SIZE = (180.0, 120.0)  # plus petite fenetre (px)
_CHANGE = (90.0, 260.0)  # variation de taille demandee, min / max (px)


class ResizeRound(rnd.LevelRound):
    """Une cible par fenetre : tirer le bord droit, le bord du bas ou le coin jusqu'au cadre.

    Le coin haut-gauche de la fenetre ne bouge pas. On peut s'y reprendre a
    plusieurs fois (largeur puis hauteur par exemple) : un relachement trop tot
    n'est pas une erreur, seul un appui a cote de la poignee en est une.

    Attributes:
        window: Fenetre actuelle (None apres la fin).
        goal: Taille a atteindre (largeur, hauteur).
        handle: Poignee tenue (HANDLE_*), None sinon.
    """

    def __init__(
        self, level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
    ) -> None:
        super().__init__(level, viewport, rng, total_targets)
        self.window: Area | None = None
        self.goal = (0.0, 0.0)
        self.handle: str | None = None
        self._grab = (0.0, 0.0)  # ecart curseur -> coin bas-droit au moment de la saisie

    @property
    def fits(self) -> bool:
        """Vrai si la fenetre a la taille du cadre, a la tolerance pres."""
        if self.window is None:
            return False
        tol = self.level.tolerance
        return abs(self.window.w - self.goal[0]) <= tol and abs(self.window.h - self.goal[1]) <= tol

    def handle_at(self, pos: Point) -> str | None:
        """Poignee sous le point pos : coin bas-droit, bord droit, bord du bas, ou None."""
        if self.window is None:
            return None
        x, y = pos
        right, bottom = self.window.x + self.window.w, self.window.y + self.window.h
        if abs(x - right) <= CORNER_GRIP and abs(y - bottom) <= CORNER_GRIP:
            return HANDLE_CORNER
        if abs(x - right) <= GRIP and self.window.y <= y <= bottom:
            return HANDLE_RIGHT
        if abs(y - bottom) <= GRIP and self.window.x <= x <= right:
            return HANDLE_BOTTOM
        return None

    def press(self, button: int, pos: Point) -> str:
        """Appui sur une poignee : saisie. Ailleurs : erreur."""
        if self.window is None:
            return rnd.NONE
        self.stats.clicks += 1
        handle = self.handle_at(pos)
        if handle is None:
            return rnd.GRAB_MISS
        if button != rnd.BUTTON_LEFT:
            return rnd.WRONG_BUTTON
        self.stats.clicks_on_target += 1
        self.handle = handle
        self._grab = (self.window.x + self.window.w - pos[0], self.window.y + self.window.h - pos[1])
        return rnd.PROGRESS

    def motion(self, pos: Point) -> str:
        """Le bord tenu suit le curseur, entre la taille minimale et le bord de la zone de jeu."""
        if self.handle is None or self.window is None:
            return rnd.NONE
        w, h = self.window.w, self.window.h
        max_w, max_h = self._max_size()
        if self.handle in (HANDLE_RIGHT, HANDLE_CORNER):
            w = min(max(pos[0] + self._grab[0] - self.window.x, MIN_SIZE[0]), max_w)
        if self.handle in (HANDLE_BOTTOM, HANDLE_CORNER):
            h = min(max(pos[1] + self._grab[1] - self.window.y, MIN_SIZE[1]), max_h)
        self.window = Area(self.window.x, self.window.y, w, h)
        return rnd.NONE

    def release(self, button: int, pos: Point) -> str:
        """Relachement : reussi si la fenetre a la bonne taille, sinon on peut continuer."""
        if self.handle is None or button != rnd.BUTTON_LEFT:
            return rnd.NONE
        self.handle = None
        if self.fits:
            return self._hit(pos)
        return rnd.NOT_YET

    def _max_size(self) -> tuple[float, float]:
        """Plus grande taille possible sans sortir de la zone de jeu."""
        vp = self.viewport
        return vp.x + vp.w - 10 - self.window.x, vp.y + vp.h - 10 - self.window.y

    def _spawn(self, cursor: Point) -> None:
        """Nouvelle fenetre et nouveau cadre : plus large, plus haut, ou les deux ; ou fin du niveau."""
        self.handle = None
        if self.stats.resolved >= self.stats.total_targets:
            self.window = None
            self.finished = True
            return
        vp = self.viewport
        x = self.rng.uniform(vp.x + 40, vp.x + vp.w * 0.35)
        y = self.rng.uniform(vp.y + 30, vp.y + vp.h * 0.3)
        self.window = Area(x, y, 0, 0)
        max_w, max_h = self._max_size()
        mode = self.rng.choice((HANDLE_RIGHT, HANDLE_BOTTOM, HANDLE_CORNER))

        def sizes(low: float, high: float, change: bool) -> tuple[float, float]:
            """Taille de depart et taille a atteindre sur un axe (egales si l'axe ne change pas)."""
            start = self.rng.uniform(low, high)
            if not change:
                return start, start
            for _ in range(50):
                goal = start + self.rng.choice((-1, 1)) * self.rng.uniform(*_CHANGE)
                if low <= goal <= high:
                    return start, goal
            return start, low if start - low > high - start else high

        w0, gw = sizes(MIN_SIZE[0], max_w, mode != HANDLE_BOTTOM)
        h0, gh = sizes(MIN_SIZE[1], max_h, mode != HANDLE_RIGHT)
        self.window = Area(x, y, w0, h0)
        self.goal = (gw, gh)
        self._spawn_time = self.now
        # Pointage de la poignee, puis deplacement du bord jusqu'au cadre, a la tolerance pres
        handle = (x + w0, y + h0)
        tol = max(1, self.level.tolerance)
        self._fitts_bits = fitts_index(math.dist(cursor, handle), 2 * GRIP) + fitts_index(
            abs(gw - w0) + abs(gh - h0), 2 * tol
        )
