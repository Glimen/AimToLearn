"""Clin d'oeil au studio Copper Tortoise (regle du studio : une tortue cachee dans chaque jeu).

Une petite tortue traverse tres lentement le bas du menu principal, de temps en temps.
Purement decorative : sa position ne depend que du temps ecoule, sans etat, comme la
demonstration des gestes (game/demo.py).
"""

import math

import pygame

from config.settings import SCREEN_HEIGHT, SCREEN_WIDTH

FIRST_DELAY: float = 12.0  # secondes avant le premier passage (le joueur clique vite)
CROSSING_TIME: float = 45.0  # duree d'une traversee de l'ecran, en secondes
CYCLE_TIME: float = 110.0  # temps entre deux departs : pause hors de l'ecran ensuite
MARGIN: float = 40.0  # depart et arrivee hors de l'ecran, en pixels
GROUND_Y: int = SCREEN_HEIGHT - 18  # niveau des pattes, sous les boutons du menu

SHELL_WIDTH: float = 30.0
SHELL_HEIGHT: float = 13.0
SHELL_COLOR: tuple[int, int, int] = (110, 84, 54)  # carapace brune de tortue terrestre
SHELL_LIGHT: tuple[int, int, int] = (152, 118, 72)  # ecailles plus claires
SHELL_EDGE: tuple[int, int, int] = (62, 46, 30)
SKIN_COLOR: tuple[int, int, int] = (104, 112, 82)  # peau gris olive


def tortoise_x(t: float) -> float | None:
    """Abscisse du centre de la tortue a l'instant t (secondes), None hors de l'ecran.

    Args:
        t: Temps ecoule depuis le lancement du jeu, en secondes.

    Returns:
        Abscisse en pixels, de -MARGIN a SCREEN_WIDTH + MARGIN pendant une traversee.
    """
    if t < FIRST_DELAY:
        return None
    phase = (t - FIRST_DELAY) % CYCLE_TIME
    if phase > CROSSING_TIME:
        return None
    return -MARGIN + (SCREEN_WIDTH + 2 * MARGIN) * phase / CROSSING_TIME


def _shell_points(cx: float, base_y: float, scale: float) -> list[tuple[float, float]]:
    """Contour de la carapace : demi-ellipse posee sur base_y, centree en cx."""
    steps = 16
    return [
        (cx + scale * SHELL_WIDTH / 2 * math.cos(math.pi * i / steps),
         base_y - scale * SHELL_HEIGHT * math.sin(math.pi * i / steps))
        for i in range(steps + 1)
    ]


def draw_tortoise(surface: pygame.Surface, t: float) -> None:
    """Dessine la tortue si elle est en cours de traversee a l'instant t (secondes)."""
    x = tortoise_x(t)
    if x is None:
        return
    base_y = GROUND_Y - 5  # bas de la carapace, au-dessus des pattes
    # Pattes avant et arriere qui se levent a tour de role
    swing = math.sin(t * 3.0)
    for dx, sign in ((-8.0, 1.0), (8.0, -1.0)):
        lift = max(0.0, swing * sign) * 2.0
        pygame.draw.rect(surface, SKIN_COLOR, pygame.Rect(round(x + dx - 2), round(base_y - lift), 4, 5))
    # Queue et tete (elle avance vers la droite, la tete hochant un peu)
    pygame.draw.polygon(surface, SKIN_COLOR, [(x - 15, base_y - 3), (x - 20, base_y), (x - 14, base_y)])
    head_y = base_y - 6 + math.sin(t * 1.5)
    pygame.draw.line(surface, SKIN_COLOR, (x + 12, base_y - 3), (x + 17, head_y), 5)
    pygame.draw.circle(surface, SKIN_COLOR, (round(x + 19), round(head_y)), 4)
    pygame.draw.circle(surface, SHELL_EDGE, (round(x + 20), round(head_y - 1)), 1)  # oeil
    # Carapace, ecailles plus claires au centre, bord sombre
    pygame.draw.polygon(surface, SHELL_COLOR, _shell_points(x, base_y, 1.0))
    pygame.draw.polygon(surface, SHELL_LIGHT, _shell_points(x, base_y - 2, 0.55))
    pygame.draw.lines(surface, SHELL_EDGE, False, _shell_points(x, base_y, 1.0), 2)
    pygame.draw.line(surface, SHELL_EDGE, (x - SHELL_WIDTH / 2, base_y), (x + SHELL_WIDTH / 2, base_y), 2)
