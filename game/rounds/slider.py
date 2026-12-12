"""Niveau "Le curseur" : faire glisser le bouton d'un curseur (comme le volume) jusqu'a une marque."""

import math
import random

from config.levels import LevelConfig
from game import round as rnd
from game.scoring import fitts_index
from lib.geometry import Area

Point = tuple[float, float]

TRACK_LENGTH = 600.0  # longueur de la glissiere (px)
VALUE_MAX = 100  # valeur affichee au bout de la glissiere
_MIN_TRAVEL = 0.3  # ecart minimal bouton -> marque, en part de la glissiere


class SliderRound(rnd.LevelRound):
    """Une cible par reglage : attraper le bouton, le faire glisser jusqu'a la marque, relacher.

    Rate, le bouton reste ou il a ete lache, comme un vrai curseur : on corrige
    d'un nouveau geste. Precision : part des appuis qui finissent sur la marque.

    Attributes:
        track_x: Abscisse du debut de la glissiere.
        track_y: Ordonnee de la glissiere.
        knob_x: Abscisse du bouton.
        goal_x: Abscisse du centre de la marque a atteindre.
    """

    def __init__(
        self, level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
    ) -> None:
        super().__init__(level, viewport, rng, total_targets)
        self.track_x = self.track_y = self.knob_x = self.goal_x = 0.0
        self.active = False  # vrai tant que le niveau a un reglage en cours
        self._grab_dx = 0.0  # ecart curseur -> centre du bouton au moment de la saisie

    def value_at(self, x: float) -> int:
        """Valeur affichee pour une abscisse de la glissiere (0 a VALUE_MAX)."""
        return round((x - self.track_x) / TRACK_LENGTH * VALUE_MAX)

    @property
    def on_goal(self) -> bool:
        """Vrai si le bouton est sur la marque (relacher maintenant reussirait)."""
        return abs(self.knob_x - self.goal_x) <= self.level.zone_size / 2

    def press(self, button: int, pos: Point) -> str:
        """Appui sur le bouton du curseur : saisie. Ailleurs : erreur."""
        if not self.active:
            return rnd.NONE
        self.stats.clicks += 1
        if math.dist(pos, (self.knob_x, self.track_y)) > self.level.size / 2:
            return rnd.GRAB_MISS
        if button != rnd.BUTTON_LEFT:
            return rnd.WRONG_BUTTON
        self.grabbing = True
        self._grab_dx = self.knob_x - pos[0]
        return rnd.PROGRESS

    def motion(self, pos: Point) -> str:
        """Le bouton suit le curseur, a l'horizontale seulement, sans quitter la glissiere."""
        if self.grabbing:
            self.knob_x = min(max(pos[0] + self._grab_dx, self.track_x), self.track_x + TRACK_LENGTH)
        return rnd.NONE

    def release(self, button: int, pos: Point) -> str:
        """Relachement : reussi si le bouton est sur la marque."""
        if not self.grabbing or button != rnd.BUTTON_LEFT:
            return rnd.NONE
        self.grabbing = False
        if not self.on_goal:
            return rnd.SLIDER_MISS
        self.stats.clicks_on_target += 1
        return self._hit(pos)

    def _spawn(self, cursor: Point) -> None:
        """Nouvelle glissiere, avec un bouton et une marque eloignes, ou fin du niveau."""
        self.grabbing = False
        if self.stats.resolved >= self.stats.total_targets:
            self.active = False
            self.finished = True
            return
        self.active = True
        vp = self.viewport
        margin = 60.0
        self.track_x = self.rng.uniform(vp.x + margin, vp.x + vp.w - margin - TRACK_LENGTH)
        self.track_y = self.rng.uniform(vp.y + 120, vp.y + vp.h - 80)  # place pour la valeur au-dessus
        half_zone = self.level.zone_size / 2
        self.knob_x = self.rng.uniform(self.track_x, self.track_x + TRACK_LENGTH)
        for _ in range(50):
            self.goal_x = self.rng.uniform(self.track_x + half_zone, self.track_x + TRACK_LENGTH - half_zone)
            if abs(self.goal_x - self.knob_x) >= _MIN_TRAVEL * TRACK_LENGTH:
                break
        self._spawn_time = self.now
        # Deux pointages : le bouton, puis la marque
        knob = (self.knob_x, self.track_y)
        self._fitts_bits = fitts_index(math.dist(cursor, knob), self.level.size) + fitts_index(
            abs(self.goal_x - self.knob_x), self.level.zone_size
        )
