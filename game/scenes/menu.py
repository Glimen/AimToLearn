"""Menu principal."""

import pygame

from config.settings import COLORS, IS_WEB, SCREEN_HEIGHT, SCREEN_WIDTH
from game.scene_manager import Scene, SceneManager
from game.scoring import Session
from game.tortoise import draw_tortoise
from lib.storage import save_muted
from lib.ui import Button, SoundButton, draw_background, draw_text, draw_title
from version import __version__


class MenuScene(Scene):
    """Ecran d'accueil : jouer, choisir un niveau, voir les scores, quitter (desktop), couper le son."""

    def __init__(self, manager: SceneManager) -> None:
        super().__init__(manager)
        cx = SCREEN_WIDTH // 2
        self.play_button = Button("Jouer", (cx, 340))
        self.select_button = Button("Choisir un niveau", (cx, 420))
        self.scores_button = Button("Meilleurs scores", (cx, 500))
        # Dans le navigateur, on ferme l'onglet : pas de bouton Quitter
        self.quit_button = None if IS_WEB else Button("Quitter", (cx, 580))
        self.sound_button = SoundButton((SCREEN_WIDTH - 50, 50))

    def handle_event(self, event: pygame.event.Event) -> None:
        """Clic sur un bouton du menu."""
        # Imports locaux : les ecrans se referencent mutuellement (import circulaire sinon)
        if self.sound_button.is_clicked(event):
            sounds = self.manager.sounds
            sounds.muted = not sounds.muted
            save_muted(sounds.muted)
        elif self.play_button.is_clicked(event):
            from game.scenes.level import LevelScene

            self.manager.go_to(LevelScene(self.manager, Session(), 0))
        elif self.select_button.is_clicked(event):
            from game.scenes.level_select import LevelSelectScene

            self.manager.go_to(LevelSelectScene(self.manager))
        elif self.scores_button.is_clicked(event):
            from game.scenes.scoreboard import ScoreboardScene

            self.manager.go_to(ScoreboardScene(self.manager))
        elif self.quit_button is not None and self.quit_button.is_clicked(event):
            self.manager.running = False

    def draw(self, surface: pygame.Surface) -> None:
        """Titre et boutons."""
        draw_background(surface)
        cx = SCREEN_WIDTH // 2
        draw_title(surface, "AimToLearn", 110, COLORS["highlight"], center=(cx, 170))
        draw_text(surface, "Apprends à maîtriser ta souris", 38, COLORS["text_dim"], center=(cx, 250))
        for button in (self.play_button, self.select_button, self.scores_button, self.quit_button):
            if button is not None:
                button.draw(surface)
        self.sound_button.draw(surface, self.manager.sounds.muted)
        draw_text(surface, f"v{__version__}", 22, COLORS["text_dim"],
                  bottomright=(SCREEN_WIDTH - 12, SCREEN_HEIGHT - 8))
        # Tortue du studio qui passe de temps en temps en bas de l'ecran (game/tortoise.py)
        draw_tortoise(surface, pygame.time.get_ticks() / 1000)
