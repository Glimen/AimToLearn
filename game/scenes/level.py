"""Ecran de jeu d'un niveau : traduit la souris en actions et dessine l'etat du niveau."""

import random
from dataclasses import dataclass

import pygame

from config.levels import (
    GESTURE_DRAG,
    GESTURE_HOLD,
    GESTURE_HOVER,
    GESTURE_LASSO,
    GESTURE_MENU,
    GESTURE_PATH,
    GESTURE_RESIZE,
    GESTURE_RIGHT_CLICK,
    GESTURE_SCROLL,
    GESTURE_SLIDER,
    LEVELS,
)
from config.settings import COLORS, END_OF_LEVEL_DELAY, HUD_HEIGHT, SCREEN_HEIGHT, SCREEN_WIDTH
from game import round as rnd
from game.demo import GestureDemo
from game.effects import HIT_BURST_COLORS, ParticleBurst
from game.render import draw_drop_zone, draw_grid, draw_lit_cell, draw_shape, draw_target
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
from game.rounds import create_round
from game.rounds.menu import ITEM_HEIGHT, MENU_ITEMS
from game.rounds.resize import HANDLE_BOTTOM, HANDLE_CORNER, HANDLE_RIGHT
from game.rounds.slider import TRACK_LENGTH
from game.scene_manager import Scene, SceneManager
from game.scoring import Session, compute_level_score
from lib.geometry import Area
from lib.logger import get_logger
from lib.ui import Button, draw_background, draw_text, draw_title, wrap_text

logger = get_logger(__name__)
_system_cursor_ok = True  # passe a False si le systeme refuse de changer la fleche

MARKER_DURATION = 0.35  # duree de l'anneau affiche a chaque clic (s)
MESSAGE_DURATION = 1.5  # duree d'affichage d'un message d'aide (s)
SCROLLBAR_WIDTH = 14
PROGRESS_HEIGHT = 5  # barre de progression au bas du bandeau (px)
DEMO_PANEL_SIZE = (720, 250)  # panneau de demonstration de l'ecran de consigne
TOOLTIP_DURATION = 0.8  # duree de l'info-bulle affichee apres un survol reussi (s)
TOOLTIP_TEXT = "Bravo, c'est une info-bulle !"

SHAPE_LABELS = {"circle": "le cercle", "square": "le carré", "triangle": "le triangle", "star": "l'étoile"}

OUTCOME_SOUNDS = {
    rnd.HIT: "hit",
    rnd.PROGRESS: "progress",
    rnd.MISS: "miss",
    rnd.DECOY: "miss",
    rnd.WRONG_BUTTON: "miss",
    rnd.DROP_MISS: "miss",
    rnd.EXPIRE: "expire",
    rnd.FORBIDDEN: "miss",
    rnd.AVOIDED: "progress",
    rnd.HOLD_SHORT: "miss",
    rnd.SLIPPED: "miss",
    rnd.HOVER_CLICK: "miss",
    rnd.OFF_PATH: "miss",
    rnd.MENU_OPEN: "progress",
    rnd.WRONG_ITEM: "miss",
    rnd.LASSO_EMPTY: "miss",
    rnd.LASSO_MISSING: "miss",
    rnd.LASSO_FORBIDDEN: "miss",
    rnd.GRAB_MISS: "miss",
    rnd.SLIDER_MISS: "miss",
}
# Erreurs a l'endroit d'un clic : un anneau rouge les montre
CLICK_ERRORS = (
    rnd.MISS, rnd.DECOY, rnd.WRONG_BUTTON, rnd.FORBIDDEN, rnd.HOVER_CLICK,
    rnd.WRONG_ITEM, rnd.LASSO_EMPTY, rnd.GRAB_MISS,
)
# Messages d'aide fixes ; les autres dependent du niveau (voir _message_for)
OUTCOME_MESSAGES = {
    rnd.DROP_MISS: "Relâche le rond dans le carré vert",
    rnd.EXPIRE: "Trop tard !",
    rnd.FORBIDDEN: "Pas le rouge ! Laisse-le disparaître",
    rnd.HOLD_SHORT: "Garde le bouton enfoncé jusqu'à ce que l'anneau soit plein",
    rnd.SLIPPED: "Ne bouge pas la souris pendant l'appui",
    rnd.HOVER_CLICK: "Ne clique pas : laisse juste la flèche sur la cible",
    rnd.OFF_PATH: "Sorti du chemin : reviens au rond vert",
    rnd.LASSO_EMPTY: "Commence le rectangle dans le vide, pas sur un rond",
    rnd.LASSO_MISSING: "Il manque des ronds verts dans le rectangle",
    rnd.LASSO_FORBIDDEN: "Le rectangle touche un rond rouge",
    rnd.SLIDER_MISS: "Relâche quand le bouton est sur la marque jaune",
    rnd.NOT_YET: "Pas encore la bonne taille : continue",
}
# Bonnes nouvelles : message en vert au lieu du rouge des erreurs
GOOD_OUTCOMES = (rnd.AVOIDED,)
# Fleche systeme selon la poignee de fenetre survolee ou tenue (niveau redimensionner)
RESIZE_CURSORS = {
    HANDLE_RIGHT: pygame.SYSTEM_CURSOR_SIZEWE,
    HANDLE_BOTTOM: pygame.SYSTEM_CURSOR_SIZENS,
    HANDLE_CORNER: pygame.SYSTEM_CURSOR_SIZENWSE,
}


@dataclass
class _Marker:
    """Anneau de retour visuel a l'endroit d'un clic."""

    x: float
    y: float
    color: tuple[int, ...]
    age: float = 0.0


class LevelScene(Scene):
    """Un niveau : ecran de consigne, puis 15 cibles, puis passage au bilan."""

    def __init__(self, manager: SceneManager, session: Session, level_index: int, from_select: bool = False) -> None:
        """Prepare le niveau, consigne affichee.

        Args:
            manager: Gestionnaire de scenes.
            session: Session en cours.
            level_index: Index du niveau dans LEVELS.
            from_select: Vrai si le niveau est ouvert depuis le choix du niveau : la
                consigne propose alors de revenir a ce choix, en cas d'erreur de niveau.
        """
        super().__init__(manager)
        self.session = session
        self.level_index = level_index
        self.level = LEVELS[level_index]
        self.viewport = Area(0, HUD_HEIGHT, SCREEN_WIDTH, SCREEN_HEIGHT - HUD_HEIGHT)
        self.round = create_round(self.level, self.viewport, random.Random())
        self.started = False  # False tant que la consigne est affichee
        self.demo = GestureDemo(self.level, self.round.fixed_shape)
        self.end_timer = 0.0
        self.markers: list[_Marker] = []
        self.particles = ParticleBurst()
        self.message = ""
        self.message_color = COLORS["miss"]
        self.message_timer = 0.0
        self.tooltip_timer = 0.0  # info-bulle affichee apres un survol reussi
        self.tooltip_pos: tuple[int, int] = (0, 0)
        self.mouse_grabbed = False  # fleche retenue dans la fenetre (niveau des bords)
        self.system_cursor = pygame.SYSTEM_CURSOR_ARROW
        self.back_button = Button("Changer de niveau", (SCREEN_WIDTH // 2, 640), 340) if from_select else None

    # --- Evenements ----------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        """Echap abandonne ; sinon transmet la souris au niveau."""
        is_escape = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        # Consigne ouverte depuis le choix du niveau : bouton (ou Echap) pour y revenir
        if not self.started and self.back_button is not None and (is_escape or self.back_button.is_clicked(event)):
            from game.scenes.level_select import LevelSelectScene  # import local : reference circulaire

            self.manager.go_to(LevelSelectScene(self.manager))
            return
        if is_escape:
            self._end_session()
            return
        # Les boutons 4 et 5 sont les anciens evenements de molette : ce ne sont pas des clics
        is_click = event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 2, 3)
        if not self.started:
            if is_click:  # ce clic lance le niveau, il n'est pas compte
                self.started = True
                self.round.start(event.pos)
            return
        if is_click:
            self._feedback(self.round.press(event.button, event.pos), event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            self._feedback(self.round.release(event.button, event.pos), event.pos)
        elif event.type == pygame.MOUSEMOTION:
            self._feedback(self.round.motion(event.pos), event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            self.round.wheel(event.y)

    def _feedback(self, outcome: str, pos: tuple[int, int] | None) -> None:
        """Son, anneau et message d'aide correspondant au resultat d'une action."""
        sound = OUTCOME_SOUNDS.get(outcome)
        if sound:
            self.manager.sounds.play(sound)
        if pos is not None and outcome == rnd.HIT:
            # Cible touchee : gerbe aux couleurs de la cible, plus gratifiante qu'un anneau
            self.particles.burst(pos[0], pos[1], HIT_BURST_COLORS)
            if self.level.gesture == GESTURE_HOVER:
                self.tooltip_pos, self.tooltip_timer = pos, TOOLTIP_DURATION
        elif pos is not None and outcome in CLICK_ERRORS:
            self.markers.append(_Marker(pos[0], pos[1], COLORS["miss"]))
        message = self._message_for(outcome)
        if message:
            self.message, self.message_timer = message, MESSAGE_DURATION
            self.message_color = COLORS["hit"] if outcome in GOOD_OUTCOMES else COLORS["miss"]

    def _message_for(self, outcome: str) -> str:
        """Message d'aide pedagogique a afficher apres une erreur."""
        gesture = self.level.gesture
        if outcome == rnd.WRONG_BUTTON:
            if gesture == GESTURE_MENU:
                return "Fais un clic droit sur le fichier pour ouvrir le menu"
            side = "droit" if gesture == GESTURE_RIGHT_CLICK else "gauche"
            return f"Utilise le bouton {side} de la souris"
        if outcome == rnd.DECOY:
            if self.level.sequence and self.round.target is not None:
                return f"Clique d'abord sur le {self.round.target.label}"
            return "Ce n'est pas la bonne forme"
        if outcome == rnd.AVOIDED:
            return "Bravo, tu ne l'as pas touché"
        if outcome == rnd.WRONG_ITEM:
            return f"Ce n'est pas la bonne ligne : choisis « {self.round.wanted} »"
        if outcome == rnd.GRAB_MISS:
            if gesture == GESTURE_SLIDER:
                return "Attrape le bouton rond du curseur"
            return "Attrape le bord ou le coin de la fenêtre"
        return OUTCOME_MESSAGES.get(outcome, "")

    # --- Logique -------------------------------------------------------------------

    def update(self, dt: float) -> None:
        """Avance le niveau et passe au bilan une fois termine."""
        for marker in self.markers:
            marker.age += dt
        self.markers = [m for m in self.markers if m.age < MARKER_DURATION]
        self.particles.update(dt)
        self.message_timer = max(0.0, self.message_timer - dt)
        self.tooltip_timer = max(0.0, self.tooltip_timer - dt)
        if not self.started:
            self.demo.update(dt)
            return
        cursor = pygame.mouse.get_pos()
        self._feedback(self.round.update(dt, cursor), cursor)
        self._update_mouse(cursor)
        if self.round.finished:
            # Courte pause pour voir le dernier retour avant le bilan
            self.end_timer += dt
            if self.end_timer >= END_OF_LEVEL_DELAY:
                score = compute_level_score(self.round.stats)
                self.session.record(self.level_index, score)
                from game.scenes.level_result import LevelResultScene  # import local : reference circulaire

                self.manager.go_to(LevelResultScene(self.manager, self.session, self.level_index, score))

    def _update_mouse(self, cursor: tuple[int, int]) -> None:
        """Retient la fleche dans la fenetre (niveau des bords), change sa forme (redimensionner)."""
        grab = self.level.edges and not self.round.finished
        if grab != self.mouse_grabbed:
            self._set_grab(grab)
        if self.level.gesture == GESTURE_RESIZE:
            handle = None if self.round.finished else (self.round.handle or self.round.handle_at(cursor))
            self._set_system_cursor(RESIZE_CURSORS.get(handle, pygame.SYSTEM_CURSOR_ARROW))

    def _set_grab(self, grab: bool) -> None:
        """Retient ou libere la fleche (sans effet dans le navigateur)."""
        self.mouse_grabbed = grab
        try:
            pygame.event.set_grab(grab)
        except pygame.error as e:
            logger.warning("Capture de la souris impossible : %s", e)

    def _set_system_cursor(self, cursor: int) -> None:
        """Change la forme de la fleche systeme, seulement si elle change."""
        global _system_cursor_ok
        if cursor == self.system_cursor or not _system_cursor_ok:
            return
        self.system_cursor = cursor
        try:
            pygame.mouse.set_system_cursor(cursor)
        except pygame.error as e:
            # Systeme sans fleches de redimensionnement : on le dit une fois, puis on s'en passe
            _system_cursor_ok = False
            logger.warning("Changement de curseur impossible, fleche normale gardee : %s", e)

    def leave(self) -> None:
        """Rend la fleche normale et libre en quittant le niveau."""
        if self.mouse_grabbed:
            self._set_grab(False)
        self._set_system_cursor(pygame.SYSTEM_CURSOR_ARROW)

    def _end_session(self) -> None:
        """Abandon : bilan de session si au moins un niveau est termine, menu sinon."""
        if self.session.results:
            from game.scenes.session_result import SessionResultScene

            self.manager.go_to(SessionResultScene(self.manager, self.session))
        else:
            from game.scenes.menu import MenuScene

            self.manager.go_to(MenuScene(self.manager))

    # --- Dessin --------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Zone de jeu, bandeau, puis consigne par-dessus si le niveau n'a pas commence."""
        draw_background(surface)
        offset = self.round.scroll_offset
        # Tout ce qui est dans le monde du niveau est coupe au bord de la zone de jeu
        surface.set_clip(pygame.Rect(self.viewport))
        if self.level.grid:
            # Quadrillage aligne sur le coin de la zone de jeu, comme le placement des cibles
            draw_grid(surface, pygame.Rect(self.viewport), self.level.size, (self.viewport.x, self.viewport.y))
        if self.round.drop_zone is not None:
            draw_drop_zone(surface, self.round.drop_zone, offset)
        self._draw_targets(surface, offset)
        surface.set_clip(None)
        if self.tooltip_timer > 0:
            draw_tooltip(surface, self.tooltip_pos, TOOLTIP_TEXT)

        for marker in self.markers:
            radius = 6 + marker.age / MARKER_DURATION * 24
            pygame.draw.circle(surface, marker.color, (marker.x, marker.y), radius, 3)
        self.particles.draw(surface)
        if self.level.gesture == GESTURE_SCROLL:
            self._draw_scrollbar(surface)
        self._draw_hud(surface)
        if not self.started:
            self._draw_instructions(surface)

    def _draw_targets(self, surface: pygame.Surface, offset: float) -> None:
        """Cible et leurres, ou element d'interface imite par le niveau (menu, chemin...)."""
        r, gesture = self.round, self.level.gesture
        if gesture == GESTURE_PATH:
            if r.path:
                draw_path(surface, r.path, r.half_width, r.tracking)
            return
        if gesture == GESTURE_LASSO:
            for circle in r.goods:
                draw_good(surface, circle.x, circle.y, circle.size, r.is_selected(circle))
            for circle in r.bads:
                draw_forbidden(surface, circle.x, circle.y, circle.size, r.is_selected(circle))
            if r.selection is not None:
                draw_selection(surface, r.selection)
            return
        if gesture == GESTURE_SLIDER:
            if r.active:
                draw_slider(
                    surface, (r.track_x, r.track_y), TRACK_LENGTH, r.knob_x, r.goal_x, self.level.size,
                    self.level.zone_size, r.value_at(r.knob_x), r.value_at(r.goal_x), r.on_goal,
                )
            return
        if gesture == GESTURE_RESIZE:
            if r.window is not None:
                draw_window(surface, r.window, r.goal, r.fits)
            return
        if gesture == GESTURE_MENU:
            if r.target is not None:
                draw_file_icon(surface, r.target.x, r.target.y, r.target.size)
            if r.menu is not None:
                draw_context_menu(surface, r.menu, MENU_ITEMS, ITEM_HEIGHT, r.item_at(pygame.mouse.get_pos()))
            return

        for decoy in r.decoys:
            if self.level.sequence:
                draw_target(surface, decoy, offset)  # cibles suivantes de la serie, numerotees
            else:
                draw_shape(surface, decoy.shape, decoy.x, decoy.y - offset, decoy.size, COLORS["target"], COLORS["target_outline"])
        if r.target is None:
            return
        if self.level.grid:
            draw_lit_cell(surface, r.target, offset)
            return
        # Avec des leurres, l'arc du temps restant designerait la cible : on le masque
        color = COLORS["good"] if self.level.forbidden_ratio else None
        draw_target(surface, r.target, offset, show_timer=not r.decoys, color=color)
        if gesture in (GESTURE_HOLD, GESTURE_HOVER):
            draw_progress_ring(surface, r.target.x, r.target.y - offset, r.target.size, r.dwell_ratio)

    def _draw_hud(self, surface: pygame.Surface) -> None:
        """Bandeau : niveau, progression, cibles ratees, aide contextuelle."""
        pygame.draw.rect(surface, COLORS["hud"], (0, 0, SCREEN_WIDTH, HUD_HEIGHT))
        stats = self.round.stats
        # Barre de progression : part des cibles deja traitees (touchees ou ratees)
        bar_y = HUD_HEIGHT - PROGRESS_HEIGHT
        pygame.draw.rect(surface, COLORS["timer_track"], (0, bar_y, SCREEN_WIDTH, PROGRESS_HEIGHT))
        done_width = round(SCREEN_WIDTH * stats.resolved / stats.total_targets)
        pygame.draw.rect(surface, COLORS["highlight"], (0, bar_y, done_width, PROGRESS_HEIGHT))
        current = min(stats.resolved + 1, stats.total_targets)
        title = f"Niveau {self.level_index + 1}/{len(LEVELS)} : {self.level.name}"
        draw_text(surface, title, 30, COLORS["text"], midleft=(20, 22))
        draw_text(surface, f"Cible {current}/{stats.total_targets}", 30, COLORS["text"], center=(SCREEN_WIDTH // 2, 22))
        draw_text(surface, f"Ratées : {stats.missed}", 30, COLORS["text"], midright=(SCREEN_WIDTH - 20, 22))

        hint, color = self._hud_hint()
        if hint:
            draw_text(surface, hint, 28, color, center=(SCREEN_WIDTH // 2, 52))

    def _hud_hint(self) -> tuple[str, tuple[int, ...]]:
        """Deuxieme ligne du bandeau : message d'erreur en priorite, sinon aide du niveau."""
        if self.message_timer > 0:
            return self.message, self.message_color
        if self.round.finished or not self.started:
            return "", COLORS["text"]
        hint = self._gesture_hint()
        if hint:
            return hint, COLORS["highlight"]
        target = self.round.target
        if target is None:
            return "", COLORS["text"]
        if self.round.fixed_shape:
            return f"Clique sur {SHAPE_LABELS[target.shape]}", COLORS["highlight"]
        if self.level.gesture == GESTURE_SCROLL and self.round.target_direction != 0:
            where = "plus haut" if self.round.target_direction < 0 else "plus bas"
            return f"La cible est {where} : fais tourner la molette", COLORS["highlight"]
        if self.level.gesture == GESTURE_DRAG and self.round.grabbing:
            return "Garde le bouton enfoncé jusqu'au carré vert", COLORS["highlight"]
        return "", COLORS["text"]

    def _gesture_hint(self) -> str:
        """Aide permanente des niveaux qui imitent un element d'interface ("" si aucune)."""
        r, gesture = self.round, self.level.gesture
        if gesture == GESTURE_MENU:
            if r.menu is None:
                return f"Clic droit sur le fichier, puis choisis « {r.wanted} »"
            return f"Choisis « {r.wanted} » avec un clic gauche"
        if gesture == GESTURE_PATH:
            return "Suis le chemin jusqu'au rond jaune" if r.tracking else "Pose la flèche sur le rond vert"
        if gesture == GESTURE_SLIDER:
            return f"Règle le curseur sur {r.value_at(r.goal_x)}"
        if gesture == GESTURE_RESIZE:
            return "Donne à la fenêtre la taille du cadre en pointillés"
        if gesture == GESTURE_LASSO:
            return "Entoure tous les ronds verts, sans toucher les rouges"
        if gesture == GESTURE_HOVER:
            return "Laisse la flèche sur la cible, sans cliquer"
        if gesture == GESTURE_HOLD and r.dwell_ratio > 0:
            return "Garde le bouton enfoncé..."
        if r.target is not None and r.target.forbidden:
            return "Rouge : ne clique pas !"
        if self.level.sequence and r.target is not None:
            return f"Clique sur le {r.target.label}"
        return ""

    def _draw_scrollbar(self, surface: pygame.Surface) -> None:
        """Ascenseur a droite, avec un repere jaune a la hauteur de la cible."""
        vp, world = self.viewport, self.round.world
        ratio = vp.h / world.h
        x = vp.x + vp.w - SCROLLBAR_WIDTH
        pygame.draw.rect(surface, COLORS["hud"], (x, vp.y, SCROLLBAR_WIDTH, vp.h))
        thumb_y = vp.y + self.round.scroll_offset * ratio
        pygame.draw.rect(surface, COLORS["scrollbar"], (x, thumb_y, SCROLLBAR_WIDTH, vp.h * ratio), border_radius=6)
        if self.round.target is not None:
            marker_y = vp.y + (self.round.target.y - world.y) * ratio
            pygame.draw.rect(surface, COLORS["highlight"], (x, marker_y - 3, SCROLLBAR_WIDTH, 6))

    def _draw_instructions(self, surface: pygame.Surface) -> None:
        """Voile sombre avec le nom du niveau, sa consigne et la demonstration du geste."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill(COLORS["overlay"])
        surface.blit(overlay, (0, 0))
        cx = SCREEN_WIDTH // 2
        draw_title(surface, f"Niveau {self.level_index + 1} : {self.level.name}", 64, COLORS["highlight"], center=(cx, 110))
        y = 175
        for line in wrap_text(self.level.instruction, 36, SCREEN_WIDTH - 300):
            draw_text(surface, line, 36, COLORS["text"], center=(cx, y))
            y += 42
        if self.round.fixed_shape:
            label = f"Ta forme pour tout le niveau : {SHAPE_LABELS[self.round.fixed_shape]}"
            draw_text(surface, label, 36, COLORS["highlight"], center=(cx, y))
        # Position fixe du panneau : consigne (et forme a chercher) sur deux lignes au plus
        panel = pygame.Rect((0, 0), DEMO_PANEL_SIZE)
        panel.midtop = (cx, 270)
        self.demo.draw(surface, panel)
        draw_text(surface, "Clique n'importe où pour commencer", 34, COLORS["text_dim"], center=(cx, 580))
        if self.back_button is not None:
            self.back_button.draw(surface)
        else:
            draw_text(surface, "Échap : terminer la session", 26, COLORS["text_dim"], center=(cx, SCREEN_HEIGHT - 40))
