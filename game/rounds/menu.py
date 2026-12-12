"""Niveau "Le menu" : clic droit sur un fichier, puis choix d'une ligne du menu contextuel."""

import math
import random

from config.levels import LevelConfig
from game import round as rnd
from game.scoring import fitts_index
from lib.geometry import Area

Point = tuple[float, float]

MENU_ITEMS = ("Ouvrir", "Copier", "Coller", "Renommer", "Supprimer")
ITEM_HEIGHT = 40  # hauteur d'une ligne du menu (px)
MENU_WIDTH = 200


class MenuRound(rnd.LevelRound):
    """Une cible par fichier : clic droit dessus, puis clic gauche sur la ligne demandee.

    Precision : le clic droit sur le fichier et le clic sur la bonne ligne sont
    des actions reussies ; un clic a cote, du mauvais bouton ou sur une autre ligne
    est une erreur.

    Attributes:
        menu: Rectangle du menu ouvert (None si ferme).
        wanted: Ligne a choisir pour le fichier courant.
    """

    def __init__(
        self, level: LevelConfig, viewport: Area, rng: random.Random, total_targets: int | None = None
    ) -> None:
        super().__init__(level, viewport, rng, total_targets)
        self.menu: Area | None = None
        self.wanted = MENU_ITEMS[0]

    def item_at(self, pos: Point) -> str | None:
        """Ligne du menu sous le point pos (None si menu ferme ou point hors du menu)."""
        if self.menu is None or not self.menu.contains(*pos):
            return None
        return MENU_ITEMS[int((pos[1] - self.menu.y) // ITEM_HEIGHT)]

    def press(self, button: int, pos: Point) -> str:
        """Clic gauche sur une ligne du menu ouvert, sinon clic droit sur le fichier pour l'ouvrir."""
        if self.target is None:
            return rnd.NONE
        self.stats.clicks += 1
        item = self.item_at(pos)
        self.menu = None  # tout clic referme le menu, comme dans un vrai systeme
        if item is not None and button == rnd.BUTTON_LEFT:
            if item != self.wanted:
                return rnd.WRONG_ITEM
            self.stats.clicks_on_target += 1
            return self._hit(pos)
        if not self.viewport.contains(*pos) or not self.target.contains(*pos):
            return rnd.MISS
        if button != rnd.BUTTON_RIGHT:
            return rnd.WRONG_BUTTON
        self.stats.clicks_on_target += 1
        self.menu = self._menu_at(pos)
        return rnd.MENU_OPEN

    def _menu_at(self, pos: Point) -> Area:
        """Menu ouvert au point du clic, decale vers la gauche ou le haut s'il deborde."""
        vp = self.viewport
        w, h = MENU_WIDTH, ITEM_HEIGHT * len(MENU_ITEMS)
        x = pos[0] if pos[0] + w <= vp.x + vp.w else pos[0] - w
        y = pos[1] if pos[1] + h <= vp.y + vp.h else pos[1] - h
        return Area(x, y, w, h)

    def _spawn(self, cursor: Point) -> None:
        """Fichier suivant et ligne a choisir."""
        self.menu = None
        super()._spawn(cursor)
        if self.target is None:
            return
        self.wanted = self.rng.choice(MENU_ITEMS)
        # Deux pointages : le fichier, puis la ligne (a sa place dans le menu)
        line = (MENU_ITEMS.index(self.wanted) + 0.5) * ITEM_HEIGHT
        to_target = math.dist(cursor, (self.target.x, self.target.y))
        self._fitts_bits = fitts_index(to_target, self.level.size) + fitts_index(line, ITEM_HEIGHT)
