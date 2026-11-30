"""Kiểm thử lưu lịch sử và các quy tắc thống kê."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from game.storage import AI_MODE, HUMAN_MODE, HistoryError, HistoryStore, summarize


class HistoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "caro_history.json"

    def tearDown(self):
        self.directory.cleanup()

    def game(self, game_id, mode=HUMAN_MODE, human="X", result="x_win",
             reason="normal_win", moves=9):
        return {
            "game_id": game_id, "mode": mode, "human": human, "result": result,
            "reason": reason, "moves": moves,
        }

    def test_persistence_and_idempotence(self):
        history = HistoryStore(self.path)
        self.assertTrue(history.record(self.game("one")))
        self.assertFalse(history.record(self.game("one")))
        reopened = HistoryStore(self.path)
        self.assertEqual(len(reopened.records), 1)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 1)

    def test_corrupt_history_is_preserved(self):
        self.path.write_text("{bad", encoding="utf-8")
        with self.assertRaises(HistoryError):
            HistoryStore(self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{bad")

    def test_write_error_preserves_previous_history(self):
        history = HistoryStore(self.path)
        history.record(self.game("one"))
        original = self.path.read_text(encoding="utf-8")
        with patch("game.storage.os.replace", side_effect=PermissionError("denied")):
            with self.assertRaises(HistoryError):
                history.record(self.game("two"))
        self.assertEqual(len(history.records), 1)
        self.assertEqual(self.path.read_text(encoding="utf-8"), original)

    def test_statistics_separate_modes_and_results(self):
        records = [
            self.game("one"),
            self.game("two", human="O", result="x_win"),
            self.game("three", result="draw", reason="board_full"),
            self.game("four", mode=AI_MODE, human=None, result="o_win"),
            self.game("five", result="cancelled", reason="restart", moves=3),
            self.game("six", result="cancelled", reason="manual_end", moves=0),
            self.game("seven", human="O", result="x_win", reason="resignation", moves=0),
        ]
        all_games = summarize(records)
        human_games = summarize(records, HUMAN_MODE)
        ai_games = summarize(records, AI_MODE)
        self.assertEqual(all_games["played"], 6)
        self.assertEqual(all_games["completed"], 5)
        self.assertEqual(all_games["cancelled"], 1)
        self.assertEqual(human_games["human_wins"], 1)
        self.assertEqual(human_games["human_losses"], 2)
        self.assertEqual(ai_games["human_wins"], 0)
        self.assertEqual(ai_games["o_wins"], 1)
        self.assertEqual(human_games["win_rate"], 25)


if __name__ == "__main__":
    unittest.main()
