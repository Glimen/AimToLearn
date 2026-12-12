"""Clin d'oeil au studio Copper Tortoise (regle du studio : une tortue cachee dans chaque jeu).

Une petite tortue traverse tres lentement le bas du menu principal, de temps en temps.
Purement decorative : sa position ne depend que du temps ecoule, sans etat, comme la
demonstration des gestes (game/demo.py).

Dessin : chaque image de la marche est tracee SUPERSAMPLE fois plus grande puis reduite
avec lissage (smoothscale), ce qui donne des contours nets sans crenelage. Les images
sont calculees une seule fois, au premier passage, puis gardees en cache.
"""

import math
from functools import lru_cache

import pygame

from config.settings import SCREEN_HEIGHT, SCREEN_WIDTH

FIRST_DELAY: float = 12.0  # secondes avant le premier passage (le joueur clique vite)
CROSSING_TIME: float = 45.0  # duree d'une traversee de l'ecran, en secondes
CYCLE_TIME: float = 110.0  # temps entre deux departs : pause hors de l'ecran ensuite
MARGIN: float = 50.0  # depart et arrivee hors de l'ecran, en pixels
GROUND_Y: int = SCREEN_HEIGHT - 16  # niveau des pattes, sous les boutons du menu

STEP_TIME: float = 1.2  # duree d'un cycle de marche (les quatre pattes), en secondes
FRAME_COUNT: int = 16  # images precalculees par cycle de marche
SUPERSAMPLE: int = 4  # facteur de surechantillonnage du dessin
BODY_HEIGHT: float = 3.0  # hauteur du corps au-dessus de sa position la plus basse

# Cadre d'une image, en pixels ecran : l'origine (centre de la carapace, au sol) est en
# (ORIGIN_X, ORIGIN_Y) ; la tortue regarde vers la droite
FRAME_WIDTH: int = 80
FRAME_HEIGHT: int = 36
ORIGIN_X: float = 36.0
ORIGIN_Y: float = 32.0

Color = tuple[int, int, int]
SHELL_TOP: Color = (222, 170, 96)  # haut de la carapace, eclaire
SHELL_BOTTOM: Color = (146, 92, 44)  # bas de la carapace, dans l'ombre
SHELL_SCUTE: Color = (232, 186, 112)  # ecaille centrale, plus claire
SHELL_LINE: Color = (96, 58, 28)  # sillons entre les ecailles
SHELL_RIM: Color = (120, 76, 38)  # bordure de la carapace
SHELL_GLOSS: Color = (246, 216, 160)  # reflet
SKIN: Color = (148, 178, 98)  # peau vert tendre
SKIN_FAR: Color = (112, 138, 74)  # pattes du cote oppose, dans l'ombre
SKIN_LINE: Color = (78, 98, 52)
CHEEK: Color = (206, 170, 120)  # joue rosee, deja melangee a la peau
EYE: Color = (30, 26, 24)
SHADOW: tuple[int, int, int, int] = (0, 0, 0, 70)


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


def _lerp(a: Color, b: Color, k: float) -> Color:
    """Melange lineaire de deux couleurs (k = 0 donne a, k = 1 donne b)."""
    return (round(a[0] + (b[0] - a[0]) * k), round(a[1] + (b[1] - a[1]) * k), round(a[2] + (b[2] - a[2]) * k))


def _pt(x: float, y: float) -> tuple[int, int]:
    """Point du repere de la tortue (pixels ecran, origine au sol) vers la surface agrandie."""
    return round((ORIGIN_X + x) * SUPERSAMPLE), round((ORIGIN_Y + y) * SUPERSAMPLE)


def _rect(cx: float, cy: float, w: float, h: float) -> pygame.Rect:
    """Rectangle centre en (cx, cy) dans le repere de la tortue, sur la surface agrandie."""
    left, top = _pt(cx - w / 2, cy - h / 2)
    return pygame.Rect(left, top, round(w * SUPERSAMPLE), round(h * SUPERSAMPLE))


def _w(width: float) -> int:
    """Epaisseur de trait agrandie."""
    return max(1, round(width * SUPERSAMPLE))


def _draw_leg(surface: pygame.Surface, x: float, lift: float, color: Color) -> None:
    """Patte trapue posee au sol (levee de lift pixels), griffes claires a l'avant."""
    rect = _rect(x, -6 - lift / 2, 8, 12 - lift)
    pygame.draw.rect(surface, color, rect, border_radius=_w(3.5))
    pygame.draw.rect(surface, SKIN_LINE, rect, _w(0.8), border_radius=_w(3.5))
    for toe in (0.5, 2.3):
        pygame.draw.circle(surface, SHELL_SCUTE, _pt(x + toe, -1.2 - lift), _w(0.8))


def _draw_shell(frame: pygame.Surface, bob: float) -> None:
    """Carapace bombee : degrade, ecailles, reflet, decoupee en demi-ellipse, puis bordure."""
    base_y = -6 - bob  # bas du dome, juste au-dessus de la bordure
    shell = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
    # Degrade vertical, du haut eclaire vers le bas dans l'ombre
    top = _pt(0, base_y - 20)[1]
    bottom = _pt(0, base_y)[1]
    for row in range(top, bottom + 1):
        k = (row - top) / max(1, bottom - top)
        pygame.draw.line(shell, _lerp(SHELL_TOP, SHELL_BOTTOM, k ** 1.3), (0, row), (shell.get_width(), row))
    # Ecaille centrale hexagonale et sillons qui rayonnent vers les bords
    cy, r, h = base_y - 9.5, 6.5, 5.6
    hexagon = [(r, 0), (r / 2, -h), (-r / 2, -h), (-r, 0), (-r / 2, h), (r / 2, h)]
    pygame.draw.polygon(shell, SHELL_SCUTE, [_pt(x, cy + y) for x, y in hexagon])
    pygame.draw.polygon(shell, SHELL_LINE, [_pt(x, cy + y) for x, y in hexagon], _w(1.3))
    for side in (1, -1):
        for (x0, y0), (x1, y1) in (((r / 2, -h), (5, -14)), ((r, 0), (30, -2)), ((r / 2, h), (8, 10))):
            pygame.draw.line(shell, SHELL_LINE, _pt(side * x0, cy + y0), _pt(side * x1, cy + y1), _w(1.3))
    # Reflet en haut a gauche
    pygame.draw.ellipse(shell, SHELL_GLOSS, _rect(-9, base_y - 15.5, 9, 3.5))
    # Contour du dome (sa moitie basse sera retiree avec le masque)
    dome = _rect(0, base_y, 52, 40)
    pygame.draw.ellipse(shell, SHELL_LINE, dome, _w(1.4))
    # Masque : on ne garde que le demi-ellipse superieur
    mask = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
    pygame.draw.ellipse(mask, (255, 255, 255, 255), dome)
    mask.fill((0, 0, 0, 0), pygame.Rect(0, bottom, mask.get_width(), mask.get_height()))
    shell.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    frame.blit(shell, (0, 0))
    # Bordure de la carapace, decoupee en petites ecailles marginales
    rim = _rect(0, base_y + 1.5, 56, 6)
    pygame.draw.rect(frame, SHELL_RIM, rim, border_radius=_w(3))
    for i in range(-3, 4):
        x = i * 7.0
        pygame.draw.line(frame, SHELL_LINE, _pt(x, base_y - 1), _pt(x, base_y + 4), _w(1.0))
    pygame.draw.rect(frame, SHELL_LINE, rim, _w(1.2), border_radius=_w(3))


def _draw_head(frame: pygame.Surface, bob: float, nod: float) -> None:
    """Cou, tete ronde, oeil brillant, joue et sourire."""
    hy = -15 - bob + nod  # centre de la tete
    pygame.draw.polygon(frame, SKIN, [_pt(20, -12 - bob), _pt(31, hy - 3), _pt(32, hy + 4), _pt(21, -6 - bob)])
    head = _rect(33, hy, 14, 11.5)
    pygame.draw.ellipse(frame, SKIN, head)
    pygame.draw.ellipse(frame, SKIN_LINE, head, _w(0.9))
    pygame.draw.circle(frame, CHEEK, _pt(34, hy + 2.2), _w(1.6))
    pygame.draw.circle(frame, EYE, _pt(35.2, hy - 1.6), _w(1.9))
    pygame.draw.circle(frame, (255, 255, 255), _pt(35.8, hy - 2.3), _w(0.7))
    pygame.draw.arc(frame, SKIN_LINE, _rect(36.5, hy + 1.2, 6, 4), math.pi * 1.15, math.pi * 1.85, _w(0.8))
    pygame.draw.circle(frame, SKIN_LINE, _pt(39.4, hy - 1.0), _w(0.45))  # narine


@lru_cache(maxsize=FRAME_COUNT)
def _frame(index: int) -> pygame.Surface:
    """Image numero index du cycle de marche, a la taille de l'ecran (mise en cache).

    Marche en diagonale : patte avant proche et patte arriere opposee bougent ensemble.
    """
    angle = 2 * math.pi * index / FRAME_COUNT
    big = pygame.Surface((FRAME_WIDTH * SUPERSAMPLE, FRAME_HEIGHT * SUPERSAMPLE), pygame.SRCALPHA)
    # Fond transparent de la couleur des contours : pas de lisere noir apres le lissage
    big.fill((*SHELL_LINE, 0))
    pygame.draw.ellipse(big, SHADOW, _rect(1, 0, 62, 5))
    # Corps porte au-dessus des pattes, qui se souleve un peu a chaque pas
    bob = BODY_HEIGHT + 0.6 * abs(math.sin(angle))

    def leg(x: float, offset: float, color: Color) -> None:
        swing = math.sin(angle + offset)
        _draw_leg(big, x + 2.5 * swing, max(0.0, math.cos(angle + offset)) * 2.2, color)

    # Pattes : celles du cote oppose dans l'ombre, toutes sortent de sous la carapace
    leg(13, math.pi, SKIN_FAR)
    leg(-17, 0.0, SKIN_FAR)
    leg(17, 0.0, SKIN)
    leg(-13, math.pi, SKIN)
    pygame.draw.polygon(big, SKIN, [_pt(-24, -9 - bob), _pt(-32, -5), _pt(-23, -4)])
    _draw_head(big, bob, 0.8 * math.sin(2 * angle))
    _draw_shell(big, bob)
    return pygame.transform.smoothscale(big, (FRAME_WIDTH, FRAME_HEIGHT))


def draw_tortoise(surface: pygame.Surface, t: float) -> None:
    """Dessine la tortue si elle est en cours de traversee a l'instant t (secondes)."""
    x = tortoise_x(t)
    if x is None:
        return
    index = int(t / STEP_TIME * FRAME_COUNT) % FRAME_COUNT
    surface.blit(_frame(index), (round(x - ORIGIN_X), round(GROUND_Y - ORIGIN_Y)))
