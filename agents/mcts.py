"""Monte Carlo Tree Search với UCT và mô phỏng ngẫu nhiên."""

import random
from concurrent.futures import CancelledError
from math import log, sqrt
from time import perf_counter

from game.board import legal_moves, wins_at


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


def select(node, board, exploration):
    """Đi theo UCT đến nút còn nước chưa mở rộng hoặc đã kết thúc."""
    while not node.pending and node.children:
        node = max(node.children, key=lambda child: child.uct(exploration))
        row, col = node.move
        board[row][col] = -node.player
    return node


def expand(node, board, rng):
    """Thêm một nút con và đánh nước tương ứng trên bàn cờ mô phỏng."""
    if not node.pending:
        return node
    move = node.pending.pop(rng.randrange(len(node.pending)))
    row, col = move
    board[row][col] = node.player
    winner = node.player if wins_at(board, move, node.player) else None
    pending = [] if winner is not None else legal_moves(board)
    child = Node(-node.player, pending, move, node, winner)
    node.children.append(child)
    return child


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


def backpropagate(node, winner):
    """Cộng lượt thăm và điểm từ nút vừa xét lên đến gốc."""
    while node is not None:
        node.visits += 1
        # Với mỗi nút con, chấm cho bên vừa đánh: thắng 1, hòa 0,5, thua 0.
        if node.parent is not None:
            node.reward += 0.5 if winner is None else int(winner == -node.player)
        node = node.parent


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
        node = select(root, snapshot, exploration)
        node = expand(node, snapshot, rng)
        winner = node.winner
        if node.pending:
            winner = rollout(snapshot, node.player, node.pending[:], rng)
        backpropagate(node, winner)

    best = max(root.children, key=lambda child: child.visits)
    return best.move, best.visits, perf_counter() - started
