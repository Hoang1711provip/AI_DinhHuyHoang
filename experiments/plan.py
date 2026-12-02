"""Lịch đấu và cấu hình dùng chung giữa các thực nghiệm."""

from dataclasses import dataclass, replace
from random import Random

from game.board import O, X


BASE_SEED = 42
PAIRS = 50


@dataclass(frozen=True)
class Agent:
    name: str
    depth: int | None = None
    limit: int | None = None
    iterations: int | None = None
    c: float | None = None
    rollout: str | None = None


@dataclass(frozen=True)
class Matchup:
    id: str
    a: Agent
    b: Agent


RANDOM = Agent("random")
MINIMAX = Agent("minimax_alpha_beta", depth=2, limit=5)
MCTS = Agent("mcts_uct", iterations=300, c=1.4, rollout="random")
BASELINE = Matchup("minimax_mcts_base", MINIMAX, MCTS)

SUITES = {
    "TN01": (
        Matchup("random_minimax", RANDOM, MINIMAX),
        Matchup("random_mcts", RANDOM, MCTS),
        BASELINE,
    ),
    "TN02": tuple(
        BASELINE if c == MCTS.c else
        Matchup(f"minimax_mcts_c{c}", MINIMAX, replace(MCTS, c=c))
        for c in (0.5, 1.0, 1.4, 2.0)
    ),
    "TN03": tuple(
        BASELINE if budget == MCTS.iterations else
        Matchup(f"minimax_mcts_i{budget}", MINIMAX, replace(MCTS, iterations=budget))
        for budget in (100, 300, 500)
    ),
    "TN04": (
        BASELINE,
        Matchup("minimax_mcts_heuristic", MINIMAX, replace(MCTS, rollout="heuristic")),
    ),
}


def unique_matchups(suites):
    return tuple(dict.fromkeys(matchup for suite in suites for matchup in SUITES[suite]))


def schedule(pairs, suites):
    seeds = Random(BASE_SEED).sample(range(2 ** 32), PAIRS)
    for matchup in unique_matchups(suites):
        for pair, seed in enumerate(seeds[:pairs], 1):
            for a_side in (X, O):
                yield matchup, pair, seed, a_side

