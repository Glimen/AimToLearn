"""Tests des nouveaux gestes : series, feu rouge, bords, appui maintenu, survol, chemin,
menu, lasso, curseur et redimensionnement."""

import math
import random
import unittest

from config.levels import (
    GESTURE_HOLD,
    GESTURE_HOVER,
    GESTURE_LASSO,
    GESTURE_MENU,
    GESTURE_PATH,
    GESTURE_RESIZE,
    GESTURE_SLIDER,
    LEVELS,
    LevelConfig,
)
from game import round as rnd
from game.rounds import create_round
from game.rounds.dwell import DwellRound
from game.rounds.lasso import LassoRound
from game.rounds.menu import ITEM_HEIGHT, MENU_ITEMS, MenuRound
from game.rounds.path import PathRound
from game.rounds.resize import ResizeRound
from game.rounds.slider import SliderRound
from game.scoring import fitts_index, steering_index
from lib.geometry import Area, circle_touches_area, distance_to_polyline

VIEWPORT = Area(0, 70, 1280, 650)
CORNER = (1, 71)
FRAME = 1 / 60


def make(total: int = 3, seed: int = 42, **level_args: object) -> rnd.LevelRound:
    """Cree et demarre le deroulement adapte au geste, avec un aleatoire reproductible."""
    level = LevelConfig(name="test", instruction="", **level_args)
    game_round = create_round(level, VIEWPORT, random.Random(seed), total_targets=total)
    game_round.start(CORNER)
    return game_round


def center(game_round: rnd.LevelRound) -> tuple[float, float]:
    """Centre de la cible courante."""
    return game_round.target.x, game_round.target.y


class FactoryTest(unittest.TestCase):
    """create_round choisit la bonne classe ; chaque niveau du jeu se cree et demarre."""

    def test_classes(self) -> None:
        expected = {
            GESTURE_HOLD: DwellRound, GESTURE_HOVER: DwellRound, GESTURE_PATH: PathRound,
            GESTURE_MENU: MenuRound, GESTURE_LASSO: LassoRound, GESTURE_SLIDER: SliderRound,
            GESTURE_RESIZE: ResizeRound,
        }
        for gesture, cls in expected.items():
            self.assertIsInstance(make(gesture=gesture, size=40, dwell_time=1.0, zone_size=24, tolerance=10), cls)
        self.assertIs(type(make()), rnd.LevelRound)

    def test_every_level_starts(self) -> None:
        for level in LEVELS:
            game_round = create_round(level, VIEWPORT, random.Random(1))
            game_round.start(CORNER)
            self.assertFalse(game_round.finished, level.name)
            self.assertEqual(game_round.stats.total_targets, level.target_count)


class SequenceTest(unittest.TestCase):
    """Series numerotees : clic dans l'ordre."""

    def test_order(self) -> None:
        game_round = make(total=7, sequence=5, size=70)
        self.assertEqual(game_round.target.label, "1")
        self.assertEqual([d.label for d in game_round.decoys], ["2", "3", "4", "5"])
        later = game_round.decoys[0]
        self.assertEqual(game_round.press(1, (later.x, later.y)), rnd.DECOY)
        for expected in ("1", "2", "3", "4", "5", "1", "2"):
            self.assertEqual(game_round.target.label, expected)
            self.assertEqual(game_round.press(1, center(game_round)), rnd.HIT)
        self.assertTrue(game_round.finished)

    def test_series_targets_do_not_overlap(self) -> None:
        game_round = make(total=5, sequence=5, size=70)
        circles = [game_round.target] + game_round.decoys
        for i, a in enumerate(circles):
            for b in circles[i + 1:]:
                self.assertGreaterEqual(math.dist((a.x, a.y), (b.x, b.y)), 70)


class ForbiddenTest(unittest.TestCase):
    """Feu rouge, feu vert : les cibles rouges ne se cliquent pas."""

    def _forbidden_round(self) -> rnd.LevelRound:
        game_round = make(total=10, forbidden_ratio=1.0, lifetime=2.0)
        self.assertFalse(game_round.target.forbidden)  # jamais la premiere
        game_round.press(1, center(game_round))
        self.assertTrue(game_round.target.forbidden)
        return game_round

    def test_click_on_forbidden_is_an_error(self) -> None:
        game_round = self._forbidden_round()
        self.assertEqual(game_round.press(1, center(game_round)), rnd.FORBIDDEN)
        stats = game_round.stats
        self.assertEqual((stats.clicks, stats.clicks_on_target, stats.hits, stats.missed), (2, 1, 1, 0))

    def test_forbidden_left_alone_does_not_count(self) -> None:
        game_round = self._forbidden_round()
        outcome = rnd.NONE
        while outcome == rnd.NONE:
            outcome = game_round.update(0.1, CORNER)
        self.assertEqual(outcome, rnd.AVOIDED)
        self.assertEqual(game_round.stats.missed, 0)
        self.assertEqual(game_round.stats.resolved, 1)

    def test_streak_is_limited(self) -> None:
        game_round = self._forbidden_round()
        for _ in range(4):
            game_round.update(5.0, CORNER)
        streak = 0
        for _ in range(3):  # apres 2 rouges, une verte
            if not game_round.target.forbidden:
                break
            streak += 1
            game_round.update(5.0, CORNER)
        self.assertLessEqual(streak, 2)


class EdgesTest(unittest.TestCase):
    """Cibles collees aux bords gauche, droit ou bas."""

    def test_targets_touch_an_edge(self) -> None:
        game_round = make(total=40, edges=True, size=70, shapes=("square",))
        while not game_round.finished:
            t = game_round.target
            r = t.size / 2
            touches = (
                t.x - r == VIEWPORT.x or t.x + r == VIEWPORT.x + VIEWPORT.w or t.y + r == VIEWPORT.y + VIEWPORT.h
            )
            self.assertTrue(touches, (t.x, t.y))
            # Le dernier pixel du bord est dans la cible
            edge_x = VIEWPORT.x if t.x - r == VIEWPORT.x else VIEWPORT.x + VIEWPORT.w - 1
            if t.y + r == VIEWPORT.y + VIEWPORT.h:
                self.assertTrue(t.contains(t.x, VIEWPORT.y + VIEWPORT.h - 1))
            else:
                self.assertTrue(t.contains(edge_x, t.y))
            game_round.press(1, center(game_round))


class HoldTest(unittest.TestCase):
    """Clic maintenu."""

    def test_short_press_then_full_hold(self) -> None:
        game_round = make(total=1, gesture=GESTURE_HOLD, size=90, dwell_time=1.0)
        pos = center(game_round)
        self.assertEqual(game_round.press(1, pos), rnd.PROGRESS)
        game_round.update(0.5, pos)
        self.assertAlmostEqual(game_round.dwell_ratio, 0.5)
        self.assertEqual(game_round.release(1, pos), rnd.HOLD_SHORT)
        self.assertEqual(game_round.press(1, pos), rnd.PROGRESS)
        outcome = rnd.NONE
        for _ in range(70):
            outcome = game_round.update(FRAME, pos)
            if outcome != rnd.NONE:
                break
        self.assertEqual(outcome, rnd.HIT)
        stats = game_round.stats
        self.assertEqual((stats.clicks, stats.clicks_on_target), (2, 1))
        self.assertLess(stats.samples[0][1], 1.0)  # l'attente imposee est retiree du temps

    def test_slipping_off_cancels(self) -> None:
        game_round = make(total=1, gesture=GESTURE_HOLD, size=90, dwell_time=1.0)
        game_round.press(1, center(game_round))
        self.assertEqual(game_round.update(FRAME, CORNER), rnd.SLIPPED)
        self.assertEqual(game_round.dwell_ratio, 0.0)


class HoverTest(unittest.TestCase):
    """Survol sans clic."""

    def test_hover_success_and_click_error(self) -> None:
        game_round = make(total=1, gesture=GESTURE_HOVER, size=70, dwell_time=1.0)
        pos = center(game_round)
        game_round.update(0.5, pos)
        self.assertEqual(game_round.press(1, pos), rnd.HOVER_CLICK)
        self.assertEqual(game_round.dwell_ratio, 0.0)  # le clic remet a zero
        outcome = rnd.NONE
        for _ in range(70):
            outcome = game_round.update(FRAME, pos)
            if outcome != rnd.NONE:
                break
        self.assertEqual(outcome, rnd.HIT)
        stats = game_round.stats
        self.assertEqual((stats.clicks, stats.clicks_on_target), (2, 1))

    def test_leaving_resets(self) -> None:
        game_round = make(total=1, gesture=GESTURE_HOVER, size=70, dwell_time=1.0)
        game_round.update(0.6, center(game_round))
        game_round.update(FRAME, CORNER)
        self.assertEqual(game_round.dwell_ratio, 0.0)


class PathTest(unittest.TestCase):
    """Suivre le chemin."""

    def test_follow_and_leave(self) -> None:
        game_round = make(total=2, gesture=GESTURE_PATH, size=70)
        path = game_round.path
        self.assertEqual(game_round.motion(path[0]), rnd.PROGRESS)
        # Saut vers un point hors du couloir : detecte meme en un seul mouvement
        far = (path[0][0], path[0][1] + 300 if path[0][1] < 400 else path[0][1] - 300)
        self.assertEqual(game_round.motion(far), rnd.OFF_PATH)
        self.assertFalse(game_round.tracking)
        game_round.motion(path[0])
        outcome = rnd.NONE
        for point in path[1:]:
            outcome = game_round.motion(point)
        self.assertEqual(outcome, rnd.HIT)
        stats = game_round.stats
        self.assertEqual((stats.clicks, stats.clicks_on_target, stats.hits), (2, 1, 1))

    def test_path_stays_in_viewport(self) -> None:
        for seed in range(20):
            game_round = make(total=1, seed=seed, gesture=GESTURE_PATH, size=70)
            for x, y in game_round.path:
                self.assertTrue(VIEWPORT.contains(x, y))

    def test_clicks_are_ignored(self) -> None:
        game_round = make(gesture=GESTURE_PATH, size=70)
        self.assertEqual(game_round.press(1, (5, 100)), rnd.NONE)
        self.assertEqual(game_round.stats.clicks, 0)


class MenuTest(unittest.TestCase):
    """Clic droit puis choix dans le menu."""

    def _line(self, game_round: MenuRound, item: str) -> tuple[float, float]:
        menu = game_round.menu
        return menu.x + 50, menu.y + (MENU_ITEMS.index(item) + 0.5) * ITEM_HEIGHT

    def test_menu_flow(self) -> None:
        game_round = make(total=1, gesture=GESTURE_MENU, size=80, shapes=("square",))
        pos = center(game_round)
        self.assertEqual(game_round.press(1, pos), rnd.WRONG_BUTTON)
        self.assertEqual(game_round.press(3, pos), rnd.MENU_OPEN)
        wrong = next(i for i in MENU_ITEMS if i != game_round.wanted)
        self.assertEqual(game_round.press(1, self._line(game_round, wrong)), rnd.WRONG_ITEM)
        self.assertIsNone(game_round.menu)  # le menu s'est referme
        game_round.press(3, pos)
        self.assertEqual(game_round.press(1, self._line(game_round, game_round.wanted)), rnd.HIT)
        stats = game_round.stats
        self.assertEqual((stats.clicks, stats.clicks_on_target), (5, 3))

    def test_menu_stays_in_viewport(self) -> None:
        game_round = make(gesture=GESTURE_MENU, size=80, shapes=("square",))
        game_round.target.x, game_round.target.y = 1250, 690  # fichier dans le coin bas-droit
        game_round.press(3, (1250, 690))
        menu = game_round.menu
        self.assertLessEqual(menu.x + menu.w, VIEWPORT.x + VIEWPORT.w)
        self.assertLessEqual(menu.y + menu.h, VIEWPORT.y + VIEWPORT.h)


class LassoTest(unittest.TestCase):
    """Selection au lasso."""

    def _bounds(self, game_round: LassoRound, margin: float) -> tuple[tuple[float, float], tuple[float, float]]:
        r = game_round.level.size / 2 + margin
        xs, ys = [c.x for c in game_round.goods], [c.y for c in game_round.goods]
        return (min(xs) - r, min(ys) - r), (max(xs) + r, max(ys) + r)

    def test_groups_are_always_solvable(self) -> None:
        for seed in range(30):
            game_round = make(total=1, seed=seed, gesture=GESTURE_LASSO, size=44, decoys=4)
            self.assertEqual(len(game_round.goods), 3)
            start, end = self._bounds(game_round, 2)
            game_round.press(1, start)
            self.assertEqual(game_round.release(1, end), rnd.HIT, seed)

    def test_errors(self) -> None:
        game_round = make(total=1, gesture=GESTURE_LASSO, size=44, decoys=4)
        good = game_round.goods[0]
        self.assertEqual(game_round.press(1, (good.x, good.y)), rnd.LASSO_EMPTY)
        start, _ = self._bounds(game_round, 2)
        game_round.press(1, start)
        self.assertEqual(game_round.release(1, (start[0] + 3, start[1] + 3)), rnd.LASSO_MISSING)
        bad = game_round.bads[0]
        game_round.press(1, start)
        game_round.motion((bad.x, bad.y))
        self.assertTrue(game_round.is_selected(bad))
        # Le point de depart est dans la marge reservee autour des verts : jamais sur un rouge
        self.assertEqual(game_round.release(1, (bad.x, bad.y)), rnd.LASSO_FORBIDDEN)
        self.assertEqual(game_round.stats.clicks_on_target, 0)


class SliderTest(unittest.TestCase):
    """Curseur a regler."""

    def test_slider(self) -> None:
        game_round = make(total=1, gesture=GESTURE_SLIDER, size=34, zone_size=24)
        self.assertEqual(game_round.press(1, (game_round.knob_x + 200, game_round.track_y)), rnd.GRAB_MISS)
        knob = (game_round.knob_x, game_round.track_y)
        self.assertEqual(game_round.press(1, knob), rnd.PROGRESS)
        game_round.motion((knob[0] + 1, knob[1] + 50))  # verticalement, le bouton ne bouge pas
        self.assertEqual(game_round.knob_x, knob[0] + 1)
        self.assertEqual(game_round.release(1, knob), rnd.SLIDER_MISS)
        knob = (game_round.knob_x, game_round.track_y)
        game_round.press(1, knob)
        game_round.motion((game_round.goal_x, knob[1]))
        self.assertTrue(game_round.on_goal)
        self.assertEqual(game_round.release(1, (game_round.goal_x, knob[1])), rnd.HIT)
        self.assertEqual(game_round.value_at(game_round.track_x), 0)


class ResizeTest(unittest.TestCase):
    """Redimensionnement de fenetre."""

    def test_resize_by_corner(self) -> None:
        game_round = make(total=1, gesture=GESTURE_RESIZE, tolerance=12)
        w = game_round.window
        self.assertEqual(game_round.press(1, (w.x + w.w / 2, w.y + w.h / 2)), rnd.GRAB_MISS)
        corner = (w.x + w.w, w.y + w.h)
        self.assertEqual(game_round.handle_at(corner), "corner")
        self.assertEqual(game_round.press(1, corner), rnd.PROGRESS)
        game_round.motion((corner[0] + 1, corner[1] + 1))
        self.assertEqual(game_round.release(1, corner), rnd.NOT_YET)
        w = game_round.window
        game_round.press(1, (w.x + w.w, w.y + w.h))
        game_round.motion((w.x + game_round.goal[0], w.y + game_round.goal[1]))
        self.assertTrue(game_round.fits)
        self.assertEqual(game_round.release(1, (0, 0)), rnd.HIT)
        self.assertTrue(game_round.finished)

    def test_edges_and_limits(self) -> None:
        game_round = make(gesture=GESTURE_RESIZE, tolerance=12)
        w = game_round.window
        self.assertEqual(game_round.handle_at((w.x + w.w, w.y + w.h / 2)), "right")
        self.assertEqual(game_round.handle_at((w.x + w.w / 2, w.y + w.h)), "bottom")
        game_round.press(1, (w.x + w.w, w.y + w.h / 2))
        game_round.motion((-500, 2000))  # bord droit : seule la largeur change, bornee au minimum
        self.assertEqual(game_round.window.w, 180)
        self.assertEqual(game_round.window.h, w.h)

    def test_goal_differs_and_fits_in_viewport(self) -> None:
        for seed in range(30):
            game_round = make(total=1, seed=seed, gesture=GESTURE_RESIZE, tolerance=12)
            w, (gw, gh) = game_round.window, game_round.goal
            self.assertFalse(game_round.fits)
            self.assertLessEqual(w.x + max(w.w, gw), VIEWPORT.x + VIEWPORT.w)
            self.assertLessEqual(w.y + max(w.h, gh), VIEWPORT.y + VIEWPORT.h)


class HelpersTest(unittest.TestCase):
    """Geometrie et indices de difficulte."""

    def test_geometry(self) -> None:
        self.assertAlmostEqual(distance_to_polyline(5, 3, [(0, 0), (10, 0), (10, 10)]), 3)
        self.assertAlmostEqual(distance_to_polyline(-4, -3, [(0, 0), (10, 0)]), 5)
        area = Area(0, 0, 10, 10)
        self.assertTrue(circle_touches_area(14, 5, 5, area))
        self.assertFalse(circle_touches_area(14, 14, 5, area))

    def test_indices(self) -> None:
        self.assertAlmostEqual(fitts_index(700, 100), 3.0)
        self.assertEqual(fitts_index(100, 0), 0.0)
        self.assertAlmostEqual(steering_index(1000, 50), 20 * 0.25)


if __name__ == "__main__":
    unittest.main()
