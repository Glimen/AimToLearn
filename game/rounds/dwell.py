"""Niveaux ou il faut rester sur la cible : clic maintenu et survol (info-bulle)."""

import random

from config.levels import GESTURE_HOVER, LevelConfig
from game import round as rnd
from lib.geometry import Area

Point = tuple[float, float]


class DwellRound(rnd.LevelRound):
    """Rester dwell_time secondes sur la cible, bouton enfonce (clic maintenu) ou sans clic (survol).

    Precision : au clic maintenu, part des appuis menes jusqu'au bout ; au survol,
    chaque survol reussi compte comme une action reussie et chaque clic comme une erreur.
    """

    def __init__(
        self, level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
    ) -> None:
        super().__init__(level, viewport, rng, total_targets)
        self.hover = self.level.gesture == GESTURE_HOVER
        self._dwell_start: float | None = None  # debut de l'appui ou du survol en cours

    @property
    def dwell_ratio(self) -> float:
        """Avancement de l'appui ou du survol en cours, entre 0 et 1 (anneau qui se remplit)."""
        if self._dwell_start is None:
            return 0.0
        return min(1.0, (self.now - self._dwell_start) / self.level.dwell_time)

    def press(self, button: int, pos: Point) -> str:
        """Survol : tout clic est une erreur. Clic maintenu : un appui sur la cible commence le decompte."""
        if self.target is None:
            return rnd.NONE
        self.stats.clicks += 1
        if self.hover:
            self._dwell_start = None  # le survol repart de zero
            return rnd.HOVER_CLICK
        wx, wy = self._to_world(pos)
        if not self.viewport.contains(*pos) or not self.target.contains(wx, wy):
            return rnd.MISS
        if button != rnd.BUTTON_LEFT:
            return rnd.WRONG_BUTTON
        self._dwell_start = self.now
        return rnd.PROGRESS

    def release(self, button: int, pos: Point) -> str:
        """Clic maintenu : relacher avant la fin annule l'appui."""
        if self.hover or self._dwell_start is None or button != rnd.BUTTON_LEFT:
            return rnd.NONE
        self._dwell_start = None
        return rnd.HOLD_SHORT

    def update(self, dt: float, cursor: Point) -> str:
        """Avance le decompte tant que le curseur reste sur la cible ; valide une fois plein."""
        outcome = super().update(dt, cursor)
        if self.target is None or outcome != rnd.NONE:
            return outcome
        on_target = self.viewport.contains(*cursor) and self.target.contains(*self._to_world(cursor))
        if self.hover:
            if not on_target:
                self._dwell_start = None
            elif self._dwell_start is None:
                self._dwell_start = self.now
        elif self._dwell_start is not None and not on_target:
            self._dwell_start = None
            return rnd.SLIPPED
        if self._dwell_start is not None and self.now - self._dwell_start >= self.level.dwell_time:
            self._dwell_start = None
            if self.hover:
                self.stats.clicks += 1  # un survol reussi compte comme une action
            self.stats.clicks_on_target += 1
            return self._hit(cursor, wait_time=self.level.dwell_time)
        return rnd.NONE
