"""Monte Carlo Tree Search với UCT và mô phỏng ngẫu nhiên."""

import random
from concurrent.futures import CancelledError
from math import log, sqrt
from time import perf_counter

from board import legal_moves, wins_at


class Node:
    def __init__(self, player, pending, move=None, parent=None, winner=None):
        self.player = player
        self.pending = pending
        self.move = move
        self.parent = parent
        self.winner = winner
        self.children = []
        self.visits = 0
        self.reward = 0.0

    def uct(self, exploration):
        if self.visits == 0:
            return float("inf")
        return self.reward / self.visits + exploration * sqrt(log(self.parent.visits) / self.visits)


def rollout(board, player, moves, rng):
    """Trả về quân thắng, hoặc None nếu hòa."""
    while moves:
        index = rng.randrange(len(moves))
        move = moves[index]
        moves[index] = moves[-1]
        moves.pop()
        row, col = move
        board[row][col] = player
        if wins_at(board, move, player):
            return player
        player = -player
    return None


def choose_move(board, player, iterations=300, exploration=1.4, rng=None, cancelled=None):
    """Tìm nước đi từ ván đang diễn ra và trả về số lượt thăm nước đã chọn."""
    started = perf_counter()
    if iterations < 1 or not 0 < exploration < float("inf"):
        raise ValueError("Số lượt mô phỏng phải dương và c phải dương, hữu hạn.")
    rng = random if rng is None else rng
    root = Node(player, legal_moves(board))
    if not root.pending:
        return None, 0, perf_counter() - started

    for _ in range(iterations):
        if cancelled is not None and cancelled.is_set():
            raise CancelledError
        snapshot = [row[:] for row in board]
        node = root

        # Selection: lần theo các nút con có UCT cao nhất.
        while not node.pending and node.children:
            node = max(node.children, key=lambda child: child.uct(exploration))
            row, col = node.move
            snapshot[row][col] = -node.player

        # Expansion: thử một nước chưa mở rộng.
        if node.pending:
            move = node.pending.pop(rng.randrange(len(node.pending)))
            row, col = move
            snapshot[row][col] = node.player
            winner = node.player if wins_at(snapshot, move, node.player) else None
            pending = [] if winner is not None else legal_moves(snapshot)
            child = Node(-node.player, pending, move, node, winner)
            node.children.append(child)
            node = child

        # Simulation: chơi ngẫu nhiên đến khi có bên thắng hoặc bàn đầy.
        winner = node.winner
        if node.pending:
            winner = rollout(snapshot, node.player, node.pending[:], rng)

        # Backpropagation: chấm theo góc nhìn của bên vừa đưa ván đến nút.
        while node is not None:
            node.visits += 1
            node.reward += 0.5 if winner is None else int(winner == -node.player)
            node = node.parent

    best = max(root.children, key=lambda child: child.visits)
    return best.move, best.visits, perf_counter() - started
