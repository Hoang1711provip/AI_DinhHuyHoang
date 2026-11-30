"""Monte Carlo Tree Search với UCT và hai cách mô phỏng."""

import random
from concurrent.futures import CancelledError
from math import isqrt, log, sqrt
from time import perf_counter

from agents.heuristic import move_priority
from config import MAX_ITERATIONS
from game.board import (
    BOARD_MASK, CELL_MASKS, X, board_masks, first_mask_move, legal_moves, winning_mask, wins_at
)


INITIAL_WIDTH = 4
ROLLOUT_SAMPLE = 8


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
    """Đi theo UCT đến nút được phép mở thêm nhánh hoặc đã kết thúc."""
    while node.children:
        width = INITIAL_WIDTH + isqrt(node.visits)
        if node.pending and len(node.children) < width:
            break
        node = max(node.children, key=lambda child: child.uct(exploration))
        row, col = node.move
        board[row][col] = -node.player
    return node


def expand(node, board, rng):
    """Thêm một nút con và đánh nước tương ứng trên bàn cờ mô phỏng."""
    if not node.pending:
        return node
    if not node.children:
        rng.shuffle(node.pending)
        node.pending.sort(key=lambda move: move_priority(board, node.player, move)[:-2])
    move = node.pending.pop()
    row, col = move
    board[row][col] = node.player
    winner = node.player if wins_at(board, move, node.player) else None
    pending = [] if winner is not None else legal_moves(board)
    child = Node(-node.player, pending, move, node, winner)
    node.children.append(child)
    return child


def rollout(board, player, moves, rng, *, heuristic=False):
    """Chơi thử đến hết ván, trả về quân thắng hoặc None nếu hòa."""
    if heuristic:
        x_stones, o_stones = board_masks(board)
        own, other = (x_stones, o_stones) if player == X else (o_stones, x_stones)
        empty = sum(CELL_MASKS[row][col] for row, col in moves)
    while moves:
        if heuristic:
            urgent = winning_mask(own, empty) or winning_mask(other, empty)
            if urgent:
                move = first_mask_move(urgent)
            else:
                sample = rng.sample(moves, min(ROLLOUT_SAMPLE, len(moves)))
                move = max(sample, key=lambda move: move_priority(board, player, move))
            index = moves.index(move)
        else:
            index = rng.randrange(len(moves))
        move = moves[index]
        moves[index] = moves[-1]
        moves.pop()
        row, col = move
        board[row][col] = player
        if wins_at(board, move, player):
            return player
        if heuristic:
            bit = CELL_MASKS[row][col]
            empty ^= bit
            own, other = other, own | bit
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


def choose_move(
    board, player, iterations=300, exploration=1.4, rng=None, cancelled=None, *, heuristic=False
):
    """Tìm nước đi từ ván đang diễn ra và trả về số lượt thăm nước đã chọn."""
    started = perf_counter()
    if not 1 <= iterations <= MAX_ITERATIONS:
        raise ValueError(f"Số lượt mô phỏng phải từ 1 đến {MAX_ITERATIONS}.")
    if not 0 < exploration < float("inf"):
        raise ValueError("Hệ số c phải dương và hữu hạn.")
    if cancelled is not None and cancelled.is_set():
        raise CancelledError
    rng = random if rng is None else rng
    x_stones, o_stones = board_masks(board)
    own, other = (x_stones, o_stones) if player == X else (o_stones, x_stones)
    empty = BOARD_MASK ^ (own | other)
    urgent = winning_mask(own, empty) or winning_mask(other, empty)
    if urgent:
        return first_mask_move(urgent), 0, perf_counter() - started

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
            winner = rollout(snapshot, node.player, node.pending[:], rng, heuristic=heuristic)
        backpropagate(node, winner)

    best = max(root.children, key=lambda child: child.visits)
    return best.move, best.visits, perf_counter() - started
