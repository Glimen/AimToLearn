"""Demonstrations des nouveaux gestes : chaque scenario dessine sa scene et rend l'etat du curseur.

Comme dans game/demo.py, tout est calcule a partir du temps t ecoule dans la boucle
(pas d'etat). Les positions sont donnees en fraction de la zone d'animation.
"""

import math
from collections.abc import Callable

import pygame

from config.levels import LevelConfig
from game.effects import PARTICLE_LIFETIME
from game.render import draw_target
from game.render_widgets import (
    draw_context_menu,
    draw_file_icon,
    draw_forbidden,
    draw_good,
    draw_path,
    draw_progress_ring,
    draw_selection,
    draw_slider,
    draw_tooltip,
    draw_window,
)
from game.rounds.menu import MENU_ITEMS
from game.targets import Target
from lib.geometry import Area

Point = tuple[float, float]
# (curseur, bouton enfonce "left"/"right"/None, point de la gerbe ou None, age de la gerbe)
DemoState = tuple[Point, str | None, Point | None, float]

PRESS_TIME = 0.12  # duree d'affichage d'un bouton enfonce (s)
DEMO_MAX_SIZE = 60  # taille max des cibles dans le panneau (px)
DEMO_ITEM_HEIGHT = 30  # lignes du menu, plus serrees que dans le jeu pour tenir dans le panneau


def lerp(a: Point, b: Point, ratio: float) -> Point:
    """Interpolation lineaire entre deux points."""
    return a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio


def ease(ratio: float) -> float:
    """Acceleration puis deceleration (smoothstep), borne a [0, 1]."""
    ratio = min(max(ratio, 0.0), 1.0)
    return ratio * ratio * (3 - 2 * ratio)


def track(t: float, keys: list[tuple[float, Point]]) -> Point:
    """Position du curseur a l'instant t, d'une etape (instant, position) a la suivante.

    Le curseur reste sur place entre deux etapes de meme position, et glisse
    (avec acceleration et deceleration) entre deux positions differentes.
    """
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t <= t1:
            return lerp(p0, p1, ease((t - t0) / (t1 - t0)))
    return keys[-1][1]


def _at(area: pygame.Rect, fx: float, fy: float) -> Point:
    """Point de la zone d'animation donne en fraction de sa largeur et de sa hauteur."""
    return area.x + area.w * fx, area.y + area.h * fy


def _burst(t: float, at_time: float, pos: Point) -> tuple[Point | None, float]:
    """Gerbe de reussite lancee a l'instant at_time (None avant et une fois finie)."""
    if at_time <= t < at_time + PARTICLE_LIFETIME:
        return pos, t - at_time
    return None, 0.0


def _start(area: pygame.Rect) -> Point:
    """Position de depart du curseur, en bas a gauche."""
    return area.x + 30, area.bottom - 25


def _size(level: LevelConfig) -> float:
    """Taille des cibles du niveau, bornee pour tenir dans le panneau."""
    return min(level.size, DEMO_MAX_SIZE)


def sequence_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Trois ronds numerotes, cliques dans l'ordre."""
    spots = [_at(area, 0.25, 0.35), _at(area, 0.62, 0.72), _at(area, 0.85, 0.3)]
    clicks = (0.8, 1.6, 2.4)
    size = _size(level)
    for i, (spot, click) in enumerate(zip(spots, clicks)):
        if t < click:
            draw_target(surface, Target(x=spot[0], y=spot[1], size=size, shape="circle", label=str(i + 1)), 0)
    keys = [(0.0, _start(area))]
    for spot, click in zip(spots, clicks):
        keys += [(click - 0.1, spot), (click, spot)]
    pressed = "left" if any(c <= t < c + PRESS_TIME for c in clicks) else None
    hit = next(((spots[i], t - c) for i, c in enumerate(clicks) if c <= t < c + PARTICLE_LIFETIME), (None, 0.0))
    return track(t, keys), pressed, hit[0], hit[1]


def forbidden_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Un rond vert clique, puis un rond rouge laisse disparaitre sans cliquer."""
    size = _size(level)
    green, red = _at(area, 0.7, 0.5), _at(area, 0.3, 0.45)
    click, red_start, red_end = 1.1, 1.7, 3.4
    if t < click:
        draw_good(surface, green[0], green[1], size)
    if red_start <= t < red_end:
        # Cible rouge avec son arc de temps restant : elle s'en va toute seule
        red_target = Target(x=red[0], y=red[1], size=size, shape="circle", lifetime=red_end - red_start,
                            age=t - red_start, forbidden=True)
        draw_target(surface, red_target, 0)
    cursor = track(t, [(0.0, _start(area)), (click - 0.1, green)])
    pressed = "left" if click <= t < click + PRESS_TIME else None
    return (cursor, pressed, *_burst(t, click, green))


def dwell_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig, hover: bool) -> DemoState:
    """Clic maintenu (bouton enfonce) ou survol (sans clic) jusqu'a ce que l'anneau soit plein."""
    size = _size(level)
    spot = _at(area, 0.6, 0.45)
    arrive, done = 0.8, 0.8 + level.dwell_time
    press = arrive + 0.1
    fill_start = arrive if hover else press
    if t < done:
        draw_target(surface, Target(x=spot[0], y=spot[1], size=size, shape="circle"), 0)
        ratio = 0.0 if t < fill_start else (t - fill_start) / (done - fill_start)
        draw_progress_ring(surface, spot[0], spot[1], size, ratio)
    cursor = track(t, [(0.0, _start(area)), (arrive, spot)])
    if hover and done <= t < done + 0.9:
        draw_tooltip(surface, cursor, "Info-bulle")
    pressed = "left" if not hover and press <= t < done + 0.1 else None
    return (cursor, pressed, *_burst(t, done, spot))


def hold_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Clic maintenu."""
    return dwell_scene(surface, area, t, level, hover=False)


def hover_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Survol sans clic, puis info-bulle."""
    return dwell_scene(surface, area, t, level, hover=True)


def menu_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Clic droit sur le fichier, menu, clic gauche sur la deuxieme ligne."""
    file_pos = _at(area, 0.3, 0.3)
    right_click, left_click = 0.9, 2.2
    wanted = 1  # "Copier"
    menu = Area(file_pos[0], file_pos[1], 170, DEMO_ITEM_HEIGHT * len(MENU_ITEMS))
    line = (menu.x + 70, menu.y + (wanted + 0.5) * DEMO_ITEM_HEIGHT)
    if t < left_click:
        draw_file_icon(surface, file_pos[0], file_pos[1], _size(level))
    if right_click <= t < left_click:
        hovered = MENU_ITEMS[wanted] if t > left_click - 0.4 else None
        draw_context_menu(surface, menu, MENU_ITEMS, DEMO_ITEM_HEIGHT, hovered)
    cursor = track(t, [(0.0, _start(area)), (right_click - 0.1, file_pos), (right_click + 0.3, file_pos),
                       (left_click - 0.2, line)])
    pressed = None
    if right_click <= t < right_click + PRESS_TIME:
        pressed = "right"
    elif left_click <= t < left_click + PRESS_TIME:
        pressed = "left"
    return (cursor, pressed, *_burst(t, left_click, line))


def path_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """La fleche se pose sur le rond vert et suit le couloir jusqu'au rond jaune."""
    fractions = ((0.08, 0.25), (0.4, 0.25), (0.4, 0.75), (0.7, 0.75), (0.7, 0.4), (0.92, 0.4))
    points = [_at(area, fx, fy) for fx, fy in fractions]
    half = 22.0
    arrive, end = 0.7, 3.0
    tracking = arrive <= t < end
    if t < end + 0.3:
        draw_path(surface, points, half, tracking)
    if t < arrive:
        cursor = lerp(_start(area), points[0], ease(t / arrive))
    else:
        cursor = _along(points, ease((t - arrive) / (end - arrive)))
    return (cursor, None, *_burst(t, end, points[-1]))


def _along(points: list[Point], ratio: float) -> Point:
    """Point situe a ratio (0 a 1) de la longueur d'une ligne brisee."""
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    remaining = ratio * sum(lengths)
    for (a, b), length in zip(zip(points, points[1:]), lengths):
        if remaining <= length:
            return lerp(a, b, remaining / length if length else 0.0)
        remaining -= length
    return points[-1]


def slider_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Le bouton du curseur est attrape et glisse jusqu'a la marque jaune."""
    x0, y = area.x + area.w * 0.1, area.y + area.h * 0.55
    length = area.w * 0.8
    knob_start, goal = x0 + length * 0.2, x0 + length * 0.75
    grab, move_end, release = 0.9, 2.3, 2.5
    knob = knob_start + (goal - knob_start) * ease((t - grab - 0.1) / (move_end - grab - 0.1))

    def value(x: float) -> int:
        return round((x - x0) / length * 100)

    draw_slider(surface, (x0, y), length, knob, goal, level.size, level.zone_size, value(knob), value(goal),
                abs(knob - goal) <= level.zone_size / 2)
    cursor = track(t, [(0.0, _start(area)), (grab - 0.1, (knob_start, y))]) if t < grab else (knob, y)
    pressed = "left" if grab <= t < release else None
    return (cursor, pressed, *_burst(t, release, (goal, y)))


def resize_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Le coin de la fenetre est attrape et tire jusqu'au cadre en pointilles."""
    x, y = area.x + area.w * 0.08, area.y + area.h * 0.1
    start = (area.w * 0.35, area.h * 0.42)
    goal = (area.w * 0.7, area.h * 0.78)
    grab, move_end, release = 0.9, 2.4, 2.6
    ratio = ease((t - grab - 0.1) / (move_end - grab - 0.1))
    size = lerp(start, goal, ratio)
    draw_window(surface, Area(x, y, size[0], size[1]), goal, ratio >= 1.0)
    corner = (x + size[0] - 4, y + size[1] - 4)
    cursor = track(t, [(0.0, _start(area)), (grab - 0.1, corner)]) if t < grab else corner
    pressed = "left" if grab <= t < release else None
    return (cursor, pressed, *_burst(t, release, corner))


def lasso_scene(surface: pygame.Surface, area: pygame.Rect, t: float, level: LevelConfig) -> DemoState:
    """Un rectangle trace dans le vide entoure les ronds verts, sans toucher les rouges."""
    size = min(level.size, 40)
    goods = [_at(area, 0.45, 0.35), _at(area, 0.58, 0.6), _at(area, 0.36, 0.66)]
    bads = [_at(area, 0.13, 0.3), _at(area, 0.85, 0.45), _at(area, 0.75, 0.15), _at(area, 0.2, 0.82)]
    anchor, far = _at(area, 0.27, 0.14), _at(area, 0.67, 0.86)
    grab, move_end, release = 0.9, 2.3, 2.5
    corner = lerp(anchor, far, ease((t - grab - 0.1) / (move_end - grab - 0.1)))
    selecting = grab <= t < release
    selection = Area(anchor[0], anchor[1], corner[0] - anchor[0], corner[1] - anchor[1])
    if t < release:
        for gx, gy in goods:
            inside = selecting and gx <= corner[0] and gy <= corner[1]
            draw_good(surface, gx, gy, size, inside)
    for bx, by in bads:
        draw_forbidden(surface, bx, by, size)
    if selecting:
        draw_selection(surface, selection)
    cursor = track(t, [(0.0, _start(area)), (grab - 0.1, anchor)]) if t < grab else corner
    pressed = "left" if selecting else None
    center = _at(area, 0.47, 0.5)
    return (cursor, pressed, *_burst(t, release, center))


Scenario = Callable[[pygame.Surface, pygame.Rect, float, LevelConfig], DemoState]
# Scenario et duree de boucle (s), par cle de demonstration (voir GestureDemo._scenario_key)
SCENARIOS: dict[str, tuple[Scenario, float]] = {
    "sequence": (sequence_scene, 3.4),
    "forbidden": (forbidden_scene, 4.0),
    "hold": (hold_scene, 3.2),
    "hover": (hover_scene, 3.2),
    "menu": (menu_scene, 3.4),
    "path": (path_scene, 3.8),
    "slider": (slider_scene, 3.4),
    "resize": (resize_scene, 3.6),
    "lasso": (lasso_scene, 3.4),
}
