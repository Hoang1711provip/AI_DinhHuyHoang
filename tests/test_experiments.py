"""Kiểm thử lịch đấu và xác thực kết quả thực nghiệm."""

import unittest
from collections import Counter

from experiments.plan import BASELINE, SUITES, schedule
from experiments.runner import validate_result
from game.board import O, X


class ExperimentTests(unittest.TestCase):
    def test_schedule_reuses_configurations_and_swaps_sides(self):
        games = list(schedule(50, SUITES))
        self.assertEqual(len(games), 900)
        self.assertEqual(Counter(match.id for match, *_ in games)[BASELINE.id], 100)
        baseline_seeds = {seed for match, _, seed, _ in games if match == BASELINE}
        self.assertEqual(len(baseline_seeds), 50)
        for matchups in SUITES.values():
            for matchup in matchups:
                records = [(seed, side) for match, _, seed, side in games if match == matchup]
                self.assertEqual(Counter(records), Counter(
                    (seed, side) for seed in baseline_seeds for side in (X, O)
                ))

    def test_validate_result_rejects_illegal_moves_and_false_winner(self):
        def entry(ply, row, col):
            return {"ply": ply, "side": "X" if ply % 2 else "O", "row": row, "col": col}

        moves = [entry(ply, 1 if ply % 2 else 2, (ply + 1) // 2) for ply in range(1, 10)]
        validate_result(moves, X)
        with self.assertRaises(ValueError):
            validate_result(moves, O)
        with self.assertRaises(ValueError):
            validate_result(moves + [entry(10, 2, 5)], X)
        with self.assertRaises(ValueError):
            validate_result([entry(1, 1, 1), entry(2, 1, 1)], O)
