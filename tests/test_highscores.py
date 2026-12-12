"""Tests de l'effacement des scores (confirmation et retrait d'une ligne)."""

import unittest

from game.highscores import is_confirmed, remove_entry

ENTRIES = [
    {"name": "Ana", "points": 900, "levels": 20},
    {"name": "Bob", "points": 700, "levels": 15},
    {"name": "Cy", "points": 500, "levels": 10},
]


class ConfirmationTest(unittest.TestCase):
    """Le mot de confirmation doit etre recopie, la casse et les espaces autour ne comptent pas."""

    def test_accepted(self) -> None:
        for typed in ("EFFACER", "effacer", "  Effacer "):
            self.assertTrue(is_confirmed(typed), typed)

    def test_refused(self) -> None:
        for typed in ("", "EFFACE", "EFFACER!", "oui"):
            self.assertFalse(is_confirmed(typed), typed)


class RemoveEntryTest(unittest.TestCase):
    """Retrait d'un score par son rang."""

    def test_remove_middle(self) -> None:
        self.assertEqual([e["name"] for e in remove_entry(ENTRIES, 1)], ["Ana", "Cy"])
        self.assertEqual(len(ENTRIES), 3)  # la liste d'origine n'est pas modifiee

    def test_unknown_index(self) -> None:
        self.assertEqual(remove_entry(ENTRIES, 9), ENTRIES)


if __name__ == "__main__":
    unittest.main()
