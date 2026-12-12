"""Niveau "Selection au lasso" : entourer les ronds verts d'un rectangle, sans toucher les rouges."""

import math
import random
from collections.abc import Callable

from config.levels import LevelConfig
from game import round as rnd
from game.scoring import fitts_index
from game.targets import Target
from lib.geometry import Area, circle_touches_area

Point = tuple[float, float]

GOOD_COUNT = 3  # ronds verts a entourer
_GROUP_SIZE = ((200.0, 340.0), (150.0, 240.0))  # largeur, hauteur min/max du groupe vert (px)
_SLACK = 30.0  # marge libre de rouges autour des ronds verts (px)
_SPACING = 1.6  # ecart min entre ronds, en multiple de leur taille
_MAX_TRIES = 50


class LassoRound(rnd.LevelRound):
    """Une cible par groupe : appuyer dans le vide, tracer un rectangle, relacher.

    Comme dans un explorateur de fichiers, un rond est selectionne des que le
    rectangle le touche. Precision : part des rectangles traces qui reussissent.

    Attributes:
        goods: Ronds verts a selectionner.
        bads: Ronds rouges a laisser hors du rectangle.
        anchor: Point de depart du rectangle en cours (None si aucun).
        corner: Coin oppose du rectangle en cours (suit le curseur).
    """

    def __init__(
        self, level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
    ) -> None:
        super().__init__(level, viewport, rng, total_targets)
        self.goods: list[Target] = []
        self.bads: list[Target] = []
        self.anchor: Point | None = None
        self.corner: Point = (0.0, 0.0)

    @property
    def selection(self) -> Area | None:
        """Rectangle en cours de trace, coins remis dans l'ordre (None si aucun)."""
        if self.anchor is None:
            return None
        (x1, y1), (x2, y2) = self.anchor, self.corner
        return Area(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))

    def is_selected(self, circle: Target) -> bool:
        """Vrai si le rectangle en cours touche ce rond."""
        area = self.selection
        return area is not None and circle_touches_area(circle.x, circle.y, circle.size / 2, area)

    def press(self, button: int, pos: Point) -> str:
        """Appui dans le vide : debut du rectangle. Sur un rond, ce serait le deplacer : erreur."""
        if not self.goods:
            return rnd.NONE
        self.stats.clicks += 1
        if button != rnd.BUTTON_LEFT:
            return rnd.WRONG_BUTTON
        if not self.viewport.contains(*pos):
            return rnd.MISS
        if any(c.contains(*pos) for c in self.goods + self.bads):
            return rnd.LASSO_EMPTY
        self.anchor = self.corner = pos
        return rnd.NONE

    def motion(self, pos: Point) -> str:
        """Le coin oppose du rectangle suit le curseur, borne a la zone de jeu."""
        if self.anchor is not None:
            vp = self.viewport
            self.corner = (min(max(pos[0], vp.x), vp.x + vp.w), min(max(pos[1], vp.y), vp.y + vp.h))
        return rnd.NONE

    def release(self, button: int, pos: Point) -> str:
        """Relachement : reussi si tous les verts et aucun rouge sont dans le rectangle."""
        if self.anchor is None or button != rnd.BUTTON_LEFT:
            return rnd.NONE
        self.motion(pos)
        bad_touched = any(self.is_selected(c) for c in self.bads)
        all_goods = all(self.is_selected(c) for c in self.goods)
        self.anchor = None
        if bad_touched:
            return rnd.LASSO_FORBIDDEN
        if not all_goods:
            return rnd.LASSO_MISSING
        self.stats.clicks_on_target += 1
        return self._hit(pos)

    def _spawn(self, cursor: Point) -> None:
        """Nouveau groupe de ronds verts, entoure de rouges, ou fin du niveau."""
        self.anchor = None
        self.goods, self.bads = [], []
        if self.stats.resolved >= self.stats.total_targets:
            self.finished = True
            return
        size = self.level.size
        r = size / 2
        vp = self.viewport
        # Groupe vert : rectangle tire au hasard dans la zone de jeu, avec de la place autour
        (wmin, wmax), (hmin, hmax) = _GROUP_SIZE
        gw, gh = self.rng.uniform(wmin, wmax), self.rng.uniform(hmin, hmax)
        margin = _SLACK + size
        gx = self.rng.uniform(vp.x + margin, vp.x + vp.w - margin - gw)
        gy = self.rng.uniform(vp.y + margin, vp.y + vp.h - margin - gh)
        occupied: list[Point] = []
        for _ in range(GOOD_COUNT):
            pos = self._free_spot(occupied, lambda: (self.rng.uniform(gx + r, gx + gw - r), self.rng.uniform(gy + r, gy + gh - r)))
            if pos is None:  # groupe trop serre : on garde le dernier tirage, qui reste entourable
                pos = (gx + gw / 2, gy + gh / 2) if not occupied else occupied[-1]
            occupied.append(pos)
            self.goods.append(Target(x=pos[0], y=pos[1], size=size, shape="circle"))
        # Zone reservee : le plus petit rectangle autour des verts, plus la marge
        left = min(c.x for c in self.goods) - r - _SLACK
        top = min(c.y for c in self.goods) - r - _SLACK
        reserved = Area(left, top, max(c.x for c in self.goods) + r + _SLACK - left,
                        max(c.y for c in self.goods) + r + _SLACK - top)
        # Rouges autour : hors de la zone reservee, plutot pres du groupe pour obliger a viser
        near = Area(reserved.x - 3 * size, reserved.y - 3 * size, reserved.w + 6 * size, reserved.h + 6 * size)
        def pick_near() -> Point:
            return (
                self.rng.uniform(max(vp.x + r, near.x), min(vp.x + vp.w - r, near.x + near.w)),
                self.rng.uniform(max(vp.y + r, near.y), min(vp.y + vp.h - r, near.y + near.h)),
            )

        def pick_anywhere() -> Point:
            return self.rng.uniform(vp.x + r, vp.x + vp.w - r), self.rng.uniform(vp.y + r, vp.y + vp.h - r)

        for _ in range(self.level.decoys):
            # Un rouge dans la zone reservee rendrait le groupe impossible a entourer :
            # faute de place, il est pose plus loin, ou pas du tout
            pos = self._free_spot(occupied, pick_near, reserved) or self._free_spot(occupied, pick_anywhere, reserved)
            if pos is None:
                continue
            occupied.append(pos)
            self.bads.append(Target(x=pos[0], y=pos[1], size=size, shape="circle", forbidden=True))

        self._spawn_time = self.now
        # Approximation : aller au coin du groupe, puis tracer sa diagonale a _SLACK pres
        distance = math.dist(cursor, (reserved.x, reserved.y)) + math.hypot(reserved.w, reserved.h)
        self._fitts_bits = fitts_index(distance, 2 * _SLACK)

    def _free_spot(
        self, occupied: list[Point], pick: Callable[[], Point], avoid: Area | None = None
    ) -> Point | None:
        """Tire une position loin des ronds deja places et, avec son rayon, hors de avoid.

        Returns:
            La position, ou None si aucun tirage ne convient.
        """
        r = self.level.size / 2
        for _ in range(_MAX_TRIES):
            pos = pick()
            far = all(math.dist(pos, o) >= self.level.size * _SPACING for o in occupied)
            if far and (avoid is None or not circle_touches_area(pos[0], pos[1], r, avoid)):
                return pos
        return None
