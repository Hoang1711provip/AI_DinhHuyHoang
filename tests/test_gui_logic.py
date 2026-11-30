"""Kiểm thử tọa độ bàn cờ và kết quả AI cũ."""

import unittest
from concurrent.futures import Future
from types import SimpleNamespace

from config import ALGORITHMS, MCTS_HEURISTIC
from game.board import X
from game.game import new_board

try:
    from ui.gui import CaroWindow
except ModuleNotFoundError:
    CaroWindow = None


@unittest.skipIf(CaroWindow is None, "Cần Pillow để nhập giao diện")
class GuiLogicTests(unittest.TestCase):
    def test_search_status_covers_all_algorithms(self):
        self.assertEqual(set(CaroWindow.SEARCH_STATUS), set(ALGORITHMS))

    def test_heuristic_mcts_details_are_visible(self):
        window = CaroWindow.__new__(CaroWindow)
        window.algorithms = {X: MCTS_HEURISTIC}
        window.settings = (6, 8, 300, 1.4)
        window.finished = window.paused = False
        window.player = X
        window.search = object()
        window.last_search = {}
        details = window.machine_details(X)
        self.assertIn("MCTS + UCT (Heuristic)", details)
        self.assertIn("300 mô phỏng", details)

    def test_click_uses_same_origin_as_board(self):
        window = CaroWindow.__new__(CaroWindow)
        window.origin_x = 20
        window.origin_y = 30
        x, y = window._board_origin()
        event = SimpleNamespace(x=x + 4.5 * window.CELL,
                                y=y + 2.5 * window.CELL)
        self.assertEqual(window._event_cell(event), (2, 4))
        self.assertIsNone(window._event_cell(SimpleNamespace(x=x - 1, y=y)))

    def test_winning_line_follows_existing_board(self):
        window = CaroWindow.__new__(CaroWindow)
        window.board = new_board()
        for col in range(5):
            window.board[3][col] = X
        self.assertEqual(window._winning_endpoints((3, 4), X),
                         ((3, 0), (3, 4)))

    def test_old_ai_result_is_ignored(self):
        window = CaroWindow.__new__(CaroWindow)
        window.closed = window.finished = window.paused = False
        window.generation = 2
        window.game_id = "new"
        window.player = X
        window.search = None
        future = Future()
        future.set_result(((0, 0), "old"))
        window.poll_search(1, "old", X, future)
        self.assertIsNone(window.search)


if __name__ == "__main__":
    unittest.main()
