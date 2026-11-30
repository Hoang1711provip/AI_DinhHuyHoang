"""MiniMax với tùy chọn cắt tỉa Alpha-Beta."""

from concurrent.futures import CancelledError
from time import perf_counter

from agents.heuristic import candidate_moves, evaluate
from game.board import EMPTY, wins_at


WIN_SCORE = 1_000_000


def choose_move(board, ai, depth, limit, prune=True, cancelled=None):
    """Tìm nước đi từ một trạng thái chưa kết thúc và đếm cả nút gốc."""
    started = perf_counter()
    board = [row[:] for row in board]
    nodes = 0
    empty_count = sum(row.count(EMPTY) for row in board)

    def minimax(player, remaining, empty, alpha, beta, last_move=None):
        nonlocal nodes
        if cancelled is not None and cancelled.is_set():
            raise CancelledError
        nodes += 1
        if last_move is not None and wins_at(board, last_move, -player):
            # Thắng sớm và trì hoãn thua nếu không thể tránh.
            score = WIN_SCORE + remaining
            return (score if -player == ai else -score), None
        if empty == 0:
            return 0, None
        if remaining == 0:
            return evaluate(board, ai), None

        maximizing = player == ai
        best_score = float("-inf") if maximizing else float("inf")
        best_move = None
        for move in candidate_moves(board, player, limit):
            row, col = move
            board[row][col] = player
            score, _ = minimax(-player, remaining - 1, empty - 1, alpha, beta, move)
            board[row][col] = EMPTY

            if (maximizing and score > best_score) or (not maximizing and score < best_score):
                best_score, best_move = score, move
            if maximizing:
                alpha = max(alpha, best_score)
            else:
                beta = min(beta, best_score)
            if prune and alpha >= beta:
                break
        return best_score, best_move

    _, move = minimax(ai, depth, empty_count, float("-inf"), float("inf"))
    return move, nodes, perf_counter() - started
