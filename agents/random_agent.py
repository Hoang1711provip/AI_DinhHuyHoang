"""Chọn nước ngẫu nhiên thuần hoặc có ưu tiên."""

import random

from agents.heuristic import move_priority
from game.board import legal_moves


GUIDED_MOVE_LIMIT = 8


def choose_move(board, rng=None):
    moves = legal_moves(board)
    rng = random if rng is None else rng
    return rng.choice(moves) if moves else None


def choose_guided_move(board, player, rng=None):
    """Ưu tiên thắng hoặc chặn thắng, rồi bốc thăm có trọng số."""
    moves = legal_moves(board)
    if not moves:
        return None
    rng = random if rng is None else rng
    rng.shuffle(moves)
    ranked = [(move_priority(board, player, move)[:-2], move) for move in moves]
    ranked.sort(key=lambda option: option[0], reverse=True)
    best_priority = ranked[0][0]
    if best_priority[0]:
        return rng.choice([move for priority, move in ranked if priority[0]])
    if best_priority[1]:
        return rng.choice([move for priority, move in ranked if priority[1]])

    candidates = [move for _, move in ranked[:GUIDED_MOVE_LIMIT]]
    return rng.choices(candidates, weights=range(len(candidates), 0, -1))[0]
