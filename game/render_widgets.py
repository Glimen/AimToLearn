"""Dessin des elements d'interface imites par les niveaux : menu, chemin, lasso, curseur, fenetre.

Les fonctions prennent des valeurs simples (positions, tailles) plutot qu'un
deroulement de niveau : la demonstration du geste s'en sert aussi.
"""

import math

import pygame

from config.settings import COLORS
from game.render import draw_shape
from lib.geometry import Area
from lib.ui import draw_text, get_font

Point = tuple[float, float]

RING_GAP = 8  # ecart entre la cible et l'anneau de remplissage (px)
RING_WIDTH = 6
DASH = 10  # longueur d'un tiret du cadre en pointilles (px)
TITLE_BAR = 30  # hauteur de la barre de titre de la fausse fenetre (px)
KNOB_RING = 3


def draw_good(surface: pygame.Surface, x: float, y: float, size: float, selected: bool = False) -> None:
    """Rond vert a cliquer ou a entourer, cercle de jaune quand il est selectionne."""
    draw_shape(surface, "circle", x, y, size, COLORS["good"], COLORS["highlight"] if selected else COLORS["target_outline"])


def draw_forbidden(surface: pygame.Surface, x: float, y: float, size: float, selected: bool = False) -> None:
    """Rond rouge barre de blanc (sens interdit) : la barre le distingue aussi sans les couleurs."""
    r = size / 2
    pygame.draw.circle(surface, COLORS["shadow"], (x, y + max(2.0, size * 0.05)), r)
    pygame.draw.circle(surface, COLORS["forbidden"], (x, y), r)
    bar = pygame.Rect(0, 0, size * 0.62, max(4, size * 0.18))
    bar.center = (round(x), round(y))
    pygame.draw.rect(surface, COLORS["target_outline"], bar, border_radius=3)
    pygame.draw.circle(surface, COLORS["highlight"] if selected else COLORS["target_outline"], (x, y), r, 3)


def draw_label(surface: pygame.Surface, x: float, y: float, size: float, label: str) -> None:
    """Numero au centre d'une cible, sur une pastille sombre pour rester lisible."""
    pygame.draw.circle(surface, COLORS["shadow"], (x, y), size * 0.3)
    draw_text(surface, label, round(size * 0.55), COLORS["text"], center=(round(x), round(y)))


def draw_progress_ring(surface: pygame.Surface, x: float, y: float, size: float, ratio: float) -> None:
    """Anneau autour de la cible qui se remplit dans le sens horaire (appui maintenu, survol)."""
    radius = size / 2 + RING_GAP
    rect = pygame.Rect(0, 0, radius * 2, radius * 2)
    rect.center = (round(x), round(y))
    pygame.draw.circle(surface, COLORS["timer_track"], rect.center, radius, RING_WIDTH)
    if ratio > 0:
        top = math.pi / 2
        pygame.draw.arc(surface, COLORS["highlight"], rect, top - 2 * math.pi * ratio, top, RING_WIDTH)


def draw_tooltip(surface: pygame.Surface, pos: Point, text: str) -> None:
    """Info-bulle : petit cadre clair sous la pointe de la fleche, a la largeur du texte."""
    font_size = 24
    text_w, text_h = get_font(font_size).size(text)
    rect = pygame.Rect(round(pos[0]) + 14, round(pos[1]) + 24, text_w + 24, text_h + 12)
    pygame.draw.rect(surface, COLORS["shadow"], rect.move(3, 3), border_radius=6)
    pygame.draw.rect(surface, COLORS["window"], rect, border_radius=6)
    pygame.draw.rect(surface, COLORS["panel_border"], rect, 1, border_radius=6)
    draw_text(surface, text, font_size, COLORS["background"], center=rect.center)


def draw_file_icon(surface: pygame.Surface, x: float, y: float, size: float) -> None:
    """Icone de fichier : feuille au coin replie, cible du niveau menu."""
    w, h = size * 0.78, size
    left, top = x - w / 2, y - h / 2
    fold = w * 0.32
    sheet = [(left, top), (left + w - fold, top), (left + w, top + fold), (left + w, top + h), (left, top + h)]
    pygame.draw.polygon(surface, COLORS["shadow"], [(px + 3, py + 4) for px, py in sheet])
    pygame.draw.polygon(surface, COLORS["window"], sheet)
    pygame.draw.polygon(surface, COLORS["window_title"], [(left + w - fold, top), (left + w - fold, top + fold), (left + w, top + fold)])
    pygame.draw.polygon(surface, COLORS["panel_border"], sheet, 2)
    for i in range(3):  # lignes de texte de la feuille
        ly = top + h * (0.45 + i * 0.15)
        pygame.draw.line(surface, COLORS["text_dim"], (left + w * 0.18, ly), (left + w * 0.82, ly), 3)


def draw_context_menu(
    surface: pygame.Surface, menu: Area, items: tuple[str, ...], item_height: int, hovered: str | None
) -> None:
    """Menu contextuel : cadre clair, une ligne par choix, ligne survolee en surbrillance."""
    rect = pygame.Rect(round(menu.x), round(menu.y), round(menu.w), round(menu.h))
    pygame.draw.rect(surface, COLORS["shadow"], rect.move(4, 4), border_radius=6)
    pygame.draw.rect(surface, COLORS["window"], rect, border_radius=6)
    for i, item in enumerate(items):
        line = pygame.Rect(rect.x, rect.y + i * item_height, rect.w, item_height)
        if item == hovered:
            pygame.draw.rect(surface, COLORS["menu_hover"], line.inflate(-6, -4), border_radius=4)
        draw_text(surface, item, 28, COLORS["background"], midleft=(line.x + 18, line.centery))
    pygame.draw.rect(surface, COLORS["panel_border"], rect, 2, border_radius=6)


def draw_path(surface: pygame.Surface, points: list[Point], half_width: float, tracking: bool) -> None:
    """Couloir a suivre, rond vert de depart et rond jaune d'arrivee.

    Le couloir s'eclaircit pendant le trajet : on voit qu'il est en cours.
    """
    color = COLORS["scrollbar"] if tracking else COLORS["hud"]
    width = round(half_width * 2)
    for a, b in zip(points, points[1:]):
        pygame.draw.line(surface, color, a, b, width)
    for p in points:  # articulations arrondies, sinon les virages ont des encoches
        pygame.draw.circle(surface, color, p, half_width)
    pygame.draw.lines(surface, COLORS["timer_track"], False, points, 2)  # fil du milieu
    draw_good(surface, points[0][0], points[0][1], half_width * 2)
    end = points[-1]
    pygame.draw.circle(surface, COLORS["highlight"], end, half_width)
    pygame.draw.circle(surface, COLORS["target_outline"], end, half_width, 3)


def draw_selection(surface: pygame.Surface, area: Area) -> None:
    """Rectangle de selection au lasso : fond bleute transparent, bord bleu."""
    rect = pygame.Rect(round(area.x), round(area.y), max(1, round(area.w)), max(1, round(area.h)))
    veil = pygame.Surface(rect.size, pygame.SRCALPHA)
    veil.fill((*COLORS["button_hover"], 60))
    surface.blit(veil, rect.topleft)
    pygame.draw.rect(surface, COLORS["button_border"], rect, 2)


def draw_slider(
    surface: pygame.Surface, track: Point, length: float, knob_x: float, goal_x: float,
    knob_size: float, zone: float, value: int, goal_value: int, on_goal: bool,
) -> None:
    """Curseur : glissiere, marque jaune a atteindre, bouton rond et valeurs.

    Args:
        surface: Surface cible.
        track: Debut de la glissiere (x, y).
        length: Longueur de la glissiere.
        knob_x: Abscisse du bouton.
        goal_x: Abscisse du centre de la marque.
        knob_size: Diametre du bouton.
        zone: Largeur de la marque.
        value: Valeur affichee par le bouton.
        goal_value: Valeur de la marque.
        on_goal: Vrai si le bouton est sur la marque (bouton en vert).
    """
    x0, y = track
    pygame.draw.line(surface, COLORS["timer_track"], (x0, y), (x0 + length, y), 8)
    pygame.draw.line(surface, COLORS["button"], (x0, y), (knob_x, y), 8)  # partie remplie
    mark = pygame.Rect(0, 0, zone, 34)
    mark.center = (round(goal_x), round(y))
    pygame.draw.rect(surface, COLORS["highlight"], mark, border_radius=4)
    draw_text(surface, str(goal_value), 26, COLORS["highlight"], center=(round(goal_x), round(y + 36)))
    r = knob_size / 2
    pygame.draw.circle(surface, COLORS["shadow"], (knob_x, y + 3), r)
    pygame.draw.circle(surface, COLORS["good"] if on_goal else COLORS["window"], (knob_x, y), r)
    pygame.draw.circle(surface, COLORS["button"], (knob_x, y), r, KNOB_RING)
    draw_text(surface, str(value), 28, COLORS["text"], center=(round(knob_x), round(y - 40)))


def draw_dashed_rect(surface: pygame.Surface, color: tuple[int, ...], rect: pygame.Rect, width: int = 2) -> None:
    """Rectangle en pointilles (pygame n'en dessine pas)."""
    corners = (rect.topleft, rect.topright, rect.bottomright, rect.bottomleft)
    for a, b in zip(corners, corners[1:] + corners[:1]):
        length = math.dist(a, b)
        for start in range(0, round(length), DASH * 2):
            t0, t1 = start / length, min(start + DASH, length) / length
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            pygame.draw.line(surface, color, p0, p1, width)


def draw_window(surface: pygame.Surface, window: Area, goal: Point, fits: bool, title: str = "Fenêtre") -> None:
    """Fausse fenetre a redimensionner, avec le cadre a atteindre en pointilles.

    Le cadre passe au vert quand la taille est bonne ; une poignee striee marque le coin.
    """
    rect = pygame.Rect(round(window.x), round(window.y), round(window.w), round(window.h))
    pygame.draw.rect(surface, COLORS["shadow"], rect.move(5, 6), border_radius=6)
    pygame.draw.rect(surface, COLORS["window"], rect, border_radius=6)
    bar = pygame.Rect(rect.x, rect.y, rect.w, TITLE_BAR)
    pygame.draw.rect(surface, COLORS["window_title"], bar, border_top_left_radius=6, border_top_right_radius=6)
    draw_text(surface, title, 24, COLORS["text"], midleft=(bar.x + 12, bar.centery))
    for i, color in enumerate(((230, 80, 70), (240, 190, 60), (90, 190, 100))):  # boutons de fenetre
        pygame.draw.circle(surface, color, (bar.right - 18 - i * 22, bar.centery), 7)
    # Poignee du coin : trois traits en diagonale
    for i in range(3):
        d = 6 + i * 6
        pygame.draw.line(surface, COLORS["text_dim"], (rect.right - 4, rect.bottom - d), (rect.right - d, rect.bottom - 4), 2)
    pygame.draw.rect(surface, COLORS["panel_border"], rect, 2, border_radius=6)
    frame = pygame.Rect(rect.x, rect.y, round(goal[0]), round(goal[1]))
    draw_dashed_rect(surface, COLORS["good"] if fits else COLORS["highlight"], frame, 3)
