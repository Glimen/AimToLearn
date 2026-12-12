"""Fenetre de confirmation : il faut recopier un mot pour valider une action sans retour."""

from collections.abc import Callable

import pygame

from config.settings import COLORS, SCREEN_HEIGHT, SCREEN_WIDTH
from lib.ui import Button, draw_panel, draw_text, draw_title, wrap_text

CONFIRM = "confirm"
CANCEL = "cancel"
CURSOR_BLINK = 0.5  # demi-periode du clignotement du curseur de saisie (s)
MAX_LENGTH = 20
PANEL = pygame.Rect(0, 0, 760, 400)


class ConfirmDialog:
    """Fenetre modale : un message, une zone de saisie, Confirmer (si le mot est bon) et Annuler.

    Attributes:
        typed: Texte saisi.
    """

    def __init__(self, title: str, message: str, word: str, is_valid: Callable[[str], bool]) -> None:
        """Ouvre la fenetre et la saisie clavier.

        Args:
            title: Titre de la fenetre.
            message: Explication de ce qui va etre efface.
            word: Mot a recopier, affiche dans la consigne.
            is_valid: Fonction qui dit si le texte saisi confirme l'action.
        """
        self.title, self.message, self.word = title, message, word
        self.is_valid = is_valid
        self.typed = ""
        self.elapsed = 0.0
        self.panel = PANEL.copy()
        self.panel.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        cx = self.panel.centerx
        self.confirm_button = Button("Effacer", (cx - 140, self.panel.bottom - 50), 240)
        self.cancel_button = Button("Annuler", (cx + 140, self.panel.bottom - 50), 240)
        pygame.key.start_text_input()

    @property
    def ready(self) -> bool:
        """Vrai si le mot saisi est le bon : le bouton Effacer devient actif."""
        return self.is_valid(self.typed)

    def update(self, dt: float) -> None:
        """Horloge du clignotement du curseur."""
        self.elapsed += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Saisie, Entree ou Effacer pour confirmer, Echap ou Annuler pour renoncer.

        Returns:
            CONFIRM ou CANCEL quand la fenetre se ferme (la saisie clavier est alors arretee),
            None sinon.
        """
        self.confirm_button.enabled = self.ready
        result = None
        if event.type == pygame.TEXTINPUT:
            # TEXTINPUT respecte la disposition du clavier (AZERTY, accents...)
            self.typed = (self.typed + event.text)[:MAX_LENGTH]
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE:
            self.typed = self.typed[:-1]
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            result = CANCEL
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.ready:
            result = CONFIRM
        elif self.confirm_button.is_clicked(event):
            result = CONFIRM
        elif self.cancel_button.is_clicked(event):
            result = CANCEL
        if result is not None:
            pygame.key.stop_text_input()
        return result

    def draw(self, surface: pygame.Surface) -> None:
        """Voile sombre sur l'ecran, puis la fenetre."""
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill(COLORS["overlay"])
        surface.blit(overlay, (0, 0))
        # Fond opaque sous la carte semi-transparente : l'ecran du dessous ne doit pas se lire a travers
        pygame.draw.rect(surface, COLORS["background"], self.panel, border_radius=18)
        draw_panel(surface, self.panel)
        cx = self.panel.centerx
        draw_title(surface, self.title, 46, COLORS["highlight"], center=(cx, self.panel.top + 45))
        y = self.panel.top + 100
        for line in wrap_text(self.message, 32, self.panel.w - 60):
            draw_text(surface, line, 32, COLORS["text"], center=(cx, y))
            y += 36
        draw_text(surface, f"Pour confirmer, écris : {self.word}", 32, COLORS["text_dim"], center=(cx, self.panel.top + 190))
        box = pygame.Rect(0, 0, 400, 56)
        box.center = (cx, self.panel.top + 250)
        pygame.draw.rect(surface, COLORS["hud"], box, border_radius=8)
        pygame.draw.rect(surface, COLORS["good"] if self.ready else COLORS["highlight"], box, 2, border_radius=8)
        cursor = "_" if int(self.elapsed / CURSOR_BLINK) % 2 == 0 else " "
        draw_text(surface, self.typed + cursor, 40, COLORS["text"], center=box.center)
        self.confirm_button.enabled = self.ready
        self.confirm_button.draw(surface)
        self.cancel_button.draw(surface)
