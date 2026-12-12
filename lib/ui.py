"""Briques d'interface : polices, texte, fond, cartes, boutons."""

import math
from functools import lru_cache

import pygame

from config.settings import COLORS, FONT_PATH, FONT_SCALE
from lib.logger import get_logger

logger = get_logger(__name__)

BUTTON_RADIUS = 14
BUTTON_SHADOW_OFFSET = 5  # decalage vertical de l'ombre sous un bouton (px)
BUTTON_HOVER_GROW = 6  # agrandissement d'un bouton survole (px)
PANEL_RADIUS = 18


@lru_cache(maxsize=None)
def get_font(size: int) -> pygame.font.Font:
    """Retourne la police du jeu a la taille demandee (mise en cache).

    Args:
        size: Taille exprimee dans l'echelle de la police par defaut de pygame
            (convertie par FONT_SCALE pour garder la meme largeur de texte).
    """
    try:
        return pygame.font.Font(FONT_PATH, round(size * FONT_SCALE))
    except (FileNotFoundError, OSError) as e:
        # Fichier absent du paquet (build incomplet) : le jeu reste jouable
        logger.error("Police %s introuvable, police par defaut utilisee : %s", FONT_PATH, e)
        return pygame.font.Font(None, size)


@lru_cache(maxsize=None)
def _gradient(width: int, height: int) -> pygame.Surface:
    """Fond en degrade vertical, calcule une seule fois par taille d'ecran."""
    gradient = pygame.Surface((width, height))
    top, bottom = COLORS["background_top"], COLORS["background_bottom"]
    for y in range(height):
        t = y / max(1, height - 1)
        color = [round(a + (b - a) * t) for a, b in zip(top, bottom)]
        pygame.draw.line(gradient, color, (0, y), (width - 1, y))
    return gradient


def draw_background(surface: pygame.Surface) -> None:
    """Remplit l'ecran avec le fond en degrade."""
    surface.blit(_gradient(*surface.get_size()), (0, 0))


def draw_panel(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Dessine une carte semi-transparente a bords arrondis (fond des bilans et scores)."""
    # La transparence exige une surface intermediaire : draw.rect ignore l'alpha
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, COLORS["panel"], panel.get_rect(), border_radius=PANEL_RADIUS)
    surface.blit(panel, rect.topleft)
    pygame.draw.rect(surface, COLORS["panel_border"], rect, 2, border_radius=PANEL_RADIUS)


def draw_title(surface: pygame.Surface, text: str, size: int, color: tuple[int, ...], **anchor: object) -> pygame.Rect:
    """Dessine un titre avec une ombre portee pour le detacher du fond.

    Args:
        surface: Surface cible.
        text: Titre a afficher.
        size: Taille de police.
        color: Couleur RGB du titre.
        **anchor: Ancrage passe a Rect (ex. center=(x, y)).

    Returns:
        Le rectangle occupe par le titre (hors ombre).
    """
    font = get_font(size)
    rendered = font.render(text, True, color)
    rect = rendered.get_rect(**anchor)
    offset = max(2, size // 20)  # ombre proportionnelle a la taille du titre
    surface.blit(font.render(text, True, COLORS["shadow"]), rect.move(offset, offset))
    surface.blit(rendered, rect)
    return rect


def draw_text(surface: pygame.Surface, text: str, size: int, color: tuple[int, ...], **anchor: object) -> pygame.Rect:
    """Dessine une ligne de texte.

    Args:
        surface: Surface cible.
        text: Texte a afficher.
        size: Taille de police.
        color: Couleur RGB.
        **anchor: Ancrage passe a Rect (ex. center=(x, y), topleft=(x, y)).

    Returns:
        Le rectangle occupe par le texte.
    """
    rendered = get_font(size).render(text, True, color)
    rect = rendered.get_rect(**anchor)
    surface.blit(rendered, rect)
    return rect


def wrap_text(text: str, size: int, max_width: int) -> list[str]:
    """Decoupe un texte en lignes qui tiennent dans une largeur donnee.

    Args:
        text: Texte a decouper.
        size: Taille de police.
        max_width: Largeur maximale d'une ligne en pixels.

    Returns:
        Les lignes.
    """
    font = get_font(size)
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if not current or font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class Button:
    """Bouton rectangulaire cliquable au clic gauche ; grise et inerte si desactive."""

    def __init__(
        self, label: str, center: tuple[int, int], width: int = 300, height: int = 56, enabled: bool = True
    ) -> None:
        self.label = label
        self.enabled = enabled
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.center = center

    def is_clicked(self, event: pygame.event.Event) -> bool:
        """Indique si l'evenement est un clic gauche sur le bouton."""
        return (
            self.enabled
            and event.type == pygame.MOUSEBUTTONDOWN
            and event.button == pygame.BUTTON_LEFT
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, surface: pygame.Surface) -> None:
        """Dessine le bouton en relief, plus clair et plus grand au survol, plat et grise s'il est desactive.

        Seul le dessin grossit au survol : la zone cliquable reste self.rect.
        """
        if not self.enabled:
            pygame.draw.rect(surface, COLORS["button_disabled"], self.rect, border_radius=BUTTON_RADIUS)
            draw_text(surface, self.label, 34, COLORS["text_dim"], center=self.rect.center)
            return
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        face = self.rect.inflate(BUTTON_HOVER_GROW, BUTTON_HOVER_GROW) if hovered else self.rect
        pygame.draw.rect(surface, COLORS["button_shadow"], face.move(0, BUTTON_SHADOW_OFFSET), border_radius=BUTTON_RADIUS)
        pygame.draw.rect(surface, COLORS["button_hover" if hovered else "button"], face, border_radius=BUTTON_RADIUS)
        pygame.draw.rect(surface, COLORS["button_border"], face, 2, border_radius=BUTTON_RADIUS)
        draw_text(surface, self.label, 34, COLORS["text"], center=face.center)


class SoundButton(Button):
    """Bouton carre a icone d'enceinte : barree quand le son est coupe."""

    def __init__(self, center: tuple[int, int], size: int = 56) -> None:
        super().__init__("", center, size, size)

    def draw(self, surface: pygame.Surface, muted: bool = False) -> None:
        """Dessine le bouton (meme relief que Button) et l'enceinte, barree si muted."""
        super().draw(surface)
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        face = self.rect.inflate(BUTTON_HOVER_GROW, BUTTON_HOVER_GROW) if hovered else self.rect
        # Coordonnees de l'icone en fraction de la face : elle suit l'agrandissement au survol
        def at(fx: float, fy: float) -> tuple[int, int]:
            return round(face.left + fx * face.width), round(face.top + fy * face.height)

        color = COLORS["text"]
        # Corps de l'enceinte (petit rectangle) et pavillon (trapeze)
        pygame.draw.polygon(surface, color, [at(0.20, 0.38), at(0.34, 0.38), at(0.52, 0.22),
                                             at(0.52, 0.78), at(0.34, 0.62), at(0.20, 0.62)])
        if muted:
            # Barre en diagonale sur toute l'icone, rouge pour etre comprise d'un coup d'oeil,
            # cernee de sombre pour ressortir sur le bleu du bouton
            for color, width in ((COLORS["shadow"], 9), (COLORS["miss"], 5)):
                ends = (at(0.20, 0.22), at(0.80, 0.78))
                pygame.draw.line(surface, color, *ends, width)
                for end in ends:  # bouts arrondis
                    pygame.draw.circle(surface, color, end, width // 2)
        else:
            # Deux ondes sonores, en lignes brisees : draw.arc epais laisse des trous
            for radius in (0.13, 0.25):
                points = [at(0.52 + radius * math.cos(a / 10), 0.50 + radius * math.sin(a / 10))
                          for a in range(-9, 10)]
                pygame.draw.lines(surface, color, False, points, 3)
