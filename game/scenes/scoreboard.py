"""Tableau des meilleurs scores."""

import pygame

from config.levels import LEVELS
from config.settings import COLORS, SCREEN_WIDTH
from game.highscores import CONFIRMATION_WORD, is_confirmed, remove_entry
from game.scene_manager import Scene, SceneManager
from lib.dialog import CONFIRM, ConfirmDialog
from lib.storage import load_entries, save_entries
from lib.ui import Button, draw_background, draw_panel, draw_text, draw_title

ROW_HEIGHT = 40
TABLE_TOP = 160
# Abscisses des colonnes : rang, nom, points, niveaux
COLUMNS = (275, 355, 775, 915)
# Carte derriere le tableau : bords gauche et droit, haut (au-dessus des en-tetes)
PANEL_LEFT, PANEL_RIGHT, PANEL_TOP = 205, 1075, 105
PANEL_MIN_ROWS = 4  # hauteur minimale, qui couvre aussi le message "aucun score"
DELETE_X = 1035  # centre des boutons d'effacement, au bout de chaque ligne
DELETE_SIZE = 30
BOTTOM_BUTTONS_Y = 640


class ScoreboardScene(Scene):
    """Affiche le top 10, avec la ligne du dernier score en surbrillance.

    Chaque score peut etre efface (bouton X au bout de sa ligne), ou tous d'un coup ;
    une fenetre demande alors de recopier un mot, pour ne rien effacer par erreur.
    """

    def __init__(self, manager: SceneManager, highlight: int | None = None) -> None:
        super().__init__(manager)
        self.highlight = highlight
        self.dialog: ConfirmDialog | None = None
        self.pending: int | None = None  # rang du score a effacer, None = tous
        self._load()

    def _load(self, entries: list[dict] | None = None) -> None:
        """Charge (ou recoit) les scores et place les boutons qui en dependent."""
        self.entries = load_entries() if entries is None else entries
        cx = SCREEN_WIDTH // 2
        self.delete_buttons = [
            Button("X", (DELETE_X, TABLE_TOP + 10 + i * ROW_HEIGHT), DELETE_SIZE, DELETE_SIZE)
            for i in range(len(self.entries))
        ]
        if self.entries:
            self.menu_button = Button("Menu", (cx - 170, BOTTOM_BUTTONS_Y))
            self.clear_button: Button | None = Button("Tout effacer", (cx + 170, BOTTOM_BUTTONS_Y))
        else:
            self.menu_button = Button("Menu", (cx, BOTTOM_BUTTONS_Y))
            self.clear_button = None

    def update(self, dt: float) -> None:
        """Clignotement du curseur de la fenetre de confirmation."""
        if self.dialog is not None:
            self.dialog.update(dt)

    def handle_event(self, event: pygame.event.Event) -> None:
        """Fenetre de confirmation en priorite ; sinon effacement ou retour au menu (bouton ou Echap)."""
        if self.dialog is not None:
            result = self.dialog.handle_event(event)
            if result is not None:
                if result == CONFIRM:
                    self._delete()
                self.dialog = None
            return
        is_escape = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        if is_escape or self.menu_button.is_clicked(event):
            from game.scenes.menu import MenuScene  # import local : reference circulaire

            self.manager.go_to(MenuScene(self.manager))
            return
        if self.clear_button is not None and self.clear_button.is_clicked(event):
            self._ask(None, "Effacer tous les scores ?", "Tout le tableau des scores sera vidé.")
            return
        for index, button in enumerate(self.delete_buttons):
            if button.is_clicked(event):
                entry = self.entries[index]
                message = f"Le score de {entry['name']} ({entry['points']} points) sera retiré du tableau."
                self._ask(index, "Effacer ce score ?", message)
                return

    def _ask(self, index: int | None, title: str, message: str) -> None:
        """Ouvre la fenetre de confirmation pour un score (index) ou pour tous (None)."""
        self.pending = index
        self.dialog = ConfirmDialog(title, message, CONFIRMATION_WORD, is_confirmed)

    def _delete(self) -> None:
        """Efface le score confirme (ou tous) et enregistre le tableau."""
        entries = [] if self.pending is None else remove_entry(self.entries, self.pending)
        save_entries(entries)
        self.highlight = None  # les rangs ont change
        self._load(entries)

    def draw(self, surface: pygame.Surface) -> None:
        """En-tete puis une ligne par score."""
        draw_background(surface)
        cx = SCREEN_WIDTH // 2
        draw_title(surface, "Meilleurs scores", 64, COLORS["highlight"], center=(cx, 70))
        # La carte s'arrete sous la derniere ligne : pas de grand vide avec peu de scores
        rows = max(len(self.entries), PANEL_MIN_ROWS)
        bottom = TABLE_TOP + 10 + rows * ROW_HEIGHT
        draw_panel(surface, pygame.Rect(PANEL_LEFT, PANEL_TOP, PANEL_RIGHT - PANEL_LEFT, bottom - PANEL_TOP))
        if not self.entries:
            draw_text(
                surface, "Aucun score pour l'instant. À toi de jouer !", 36, COLORS["text_dim"],
                center=((PANEL_LEFT + PANEL_RIGHT) // 2, (PANEL_TOP + bottom) // 2),
            )
        else:
            headers = ("#", "Nom", "Points", "Niveaux")
            for x, header in zip(COLUMNS, headers):
                draw_text(surface, header, 30, COLORS["text_dim"], midleft=(x, TABLE_TOP - 30))
            for i, entry in enumerate(self.entries):
                color = COLORS["highlight"] if i == self.highlight else COLORS["text"]
                y = TABLE_TOP + 10 + i * ROW_HEIGHT
                cells = (str(i + 1), entry["name"], str(entry["points"]), f"{entry.get('levels', 0)}/{len(LEVELS)}")
                for x, cell in zip(COLUMNS, cells):
                    draw_text(surface, cell, 34, color, midleft=(x, y))
            for button in self.delete_buttons:
                button.draw(surface)
        self.menu_button.draw(surface)
        if self.clear_button is not None:
            self.clear_button.draw(surface)
        if self.dialog is not None:
            self.dialog.draw(surface)
