"""MiniMax với tùy chọn cắt tỉa Alpha-Beta."""

from concurrent.futures import CancelledError
from time import perf_counter

from agents.heuristic import candidate_moves, evaluate, score_change
from game.board import BOARD_MASK, CELL_MASKS, EMPTY, X, board_masks, first_mask_move, winning_mask


WIN_SCORE = 1_000_000
FORCED_EXTENSION = 2


def choose_move(board, ai, depth, limit, prune=True, cancelled=None):
    """Tìm nước đi từ một trạng thái chưa kết thúc và đếm cả nút gốc."""
    started = perf_counter()
    board = [row[:] for row in board]
    nodes = 0
    x_stones, o_stones = board_masks(board)
    first, second = (x_stones, o_stones) if ai == X else (o_stones, x_stones)
    positions = {}

    def minimax(player, own, other, ply, score, alpha, beta):
        nonlocal nodes
        if cancelled is not None and cancelled.is_set():
            raise CancelledError
        nodes += 1
        empty = BOARD_MASK ^ (own | other)
        if empty == 0:
            return 0, None

        # Trong một lượt tìm kiếm, số quân xác định tầng và ngân sách mở rộng.
        key = (own, other)
        cached = positions.get(key)
        if cached is not None:
            value, move, bound = cached
            if bound == 0 or (bound == -1 and value <= alpha) or (bound == 1 and value >= beta):
                return value, move

        maximizing = player == ai
        sign = 1 if maximizing else -1
        wins = winning_mask(own, empty)
        if wins:
            return sign * (WIN_SCORE - ply - 1), first_mask_move(wins)
        threats = winning_mask(other, empty)
        if threats.bit_count() > 1:
            return -sign * (WIN_SCORE - ply - 2), first_mask_move(threats)
        if ply >= depth and (not threats or ply >= depth + FORCED_EXTENSION):
            positions[key] = (ai * score, None, 0)
            return ai * score, None

        alpha_start, beta_start = alpha, beta
        best_score = float("-inf") if maximizing else float("inf")
        best_move = None
        moves = [first_mask_move(threats)] if threats else candidate_moves(board, player, limit)
        for move in moves:
            row, col = move
            next_score = score + score_change(board, player, move)
            board[row][col] = player
            value, _ = minimax(
                -player, other, own | CELL_MASKS[row][col], ply + 1, next_score, alpha, beta
            )
            board[row][col] = EMPTY

            if (maximizing and value > best_score) or (not maximizing and value < best_score):
                best_score, best_move = value, move
            if prune:
                if maximizing:
                    alpha = max(alpha, best_score)
                else:
                    beta = min(beta, best_score)
                if alpha >= beta:
                    break
        # -1 là cận trên, 1 là cận dưới, 0 là điểm chính xác.
        bound = -1 if best_score <= alpha_start else int(best_score >= beta_start)
        positions[key] = (best_score, best_move, bound)
        return best_score, best_move

    _, move = minimax(ai, first, second, 0, evaluate(board, X), float("-inf"), float("inf"))
    return move, nodes, perf_counter() - started
