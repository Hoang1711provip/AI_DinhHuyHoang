"""Chọn ngẫu nhiên đồng đều trong các ô trống."""

import random

from game.board import legal_moves


def choose_move(board, rng=None):
    moves = legal_moves(board)
    rng = random if rng is None else rng
    return rng.choice(moves) if moves else None
