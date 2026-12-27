"""Offline integer-score and visit-boundary checks using synthetic players."""
import unittest
from unittest.mock import patch

from core.engine import DartGameEngine
from core.player import Player
from core.utils import is_valid_dart_score, validate_dart_throw


class ThrowValidationTests(unittest.TestCase):
    def setUp(self):
        self.player = Player("Fixture A")
        other = Player("Fixture B")
        self.engine = DartGameEngine(mode="501", players=[self.player, other])
        # These synthetic non-winning visits must not persist a game.
        for name in ("save_game", "update_personal_best"):
            mock = patch("core.database." + name, side_effect=AssertionError("Persistence forbidden"))
            mock.start()
            self.addCleanup(mock.stop)

    def state(self):
        state = self.engine.state
        return (self.player.score, len(state.history), len(state.undo_stack),
                state.current_player_idx, state.turn_number)

    def reject_without_mutation(self, values):
        before = self.state()
        result = self.engine.record_throw(values)
        self.assertIn("Invalid throw", result)
        self.assertEqual(self.state(), before)

    def test_integer_score_validation(self):
        for value in (0, 1, 25, 50, 60):
            self.assertTrue(is_valid_dart_score(value))
        for value in (True, False, 20.0, 0.0, "20", None, [], {}, 61):
            with self.subTest(value=value):
                self.assertFalse(is_valid_dart_score(value))

    def test_bad_score_types_cannot_record_visit(self):
        for value in (True, 20.0, []):
            with self.subTest(value=value):
                self.reject_without_mutation([value, 0, 0])

    def test_overlong_visit_is_not_silently_truncated(self):
        self.reject_without_mutation([20, 20, 20, 20])

    def test_non_sequence_is_not_a_zero_visit_or_exception(self):
        for values in (None, False, 20, "20", {}):
            with self.subTest(values=values):
                self.assertFalse(validate_dart_throw(values)[0])
                self.reject_without_mutation(values)

    def test_normal_integer_visit_remains_valid(self):
        result = self.engine.record_throw([20, 5, 1])
        self.assertNotIn("Invalid", result)
        self.assertEqual(self.player.score, 475)
        self.assertEqual(self.engine.state.history[-1].total, 26)

    def test_explicit_empty_visit_still_records_misses(self):
        result = self.engine.record_throw([])
        self.assertNotIn("Invalid", result)
        self.assertEqual(self.player.score, 501)
        self.assertEqual(self.engine.state.history[-1].darts, [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
