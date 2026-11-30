"""MiniMax với tùy chọn cắt tỉa Alpha-Beta."""

from concurrent.futures import CancelledError
from time import perf_counter

from board import DIRECTIONS, EMPTY, SIZE, WIN_LENGTH, inside, line_length, wins_at


WIN_SCORE = 1_000_000
WINDOW_SCORES = (0, 1, 8, 50, 600, 5_000)


WINDOWS = tuple(
    tuple((row + step * dr, col + step * dc) for step in range(WIN_LENGTH))
    for row in range(SIZE)
    for col in range(SIZE)
    for dr, dc in DIRECTIONS
    if inside(row + (WIN_LENGTH - 1) * dr, col + (WIN_LENGTH - 1) * dc)
)


def evaluate(board, ai):
    """Chấm các đoạn 5 ô còn khả năng tạo chuỗi, theo góc nhìn của AI."""
    score = 0
    for window in WINDOWS:
        cells = [board[row][col] for row, col in window]
        own = cells.count(ai)
        other = cells.count(-ai)
        if not other:
            score += WINDOW_SCORES[own]
        if not own:
            score -= WINDOW_SCORES[other]
    return score


def candidate_moves(board, player, limit):
    occupied = [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if board[row][col] != EMPTY
    ]
    center = SIZE // 2
    if not occupied:
        return [(center, center)]

    # Xét các ô trống trong phạm vi hai ô quanh những quân đã đánh.
    nearby = {
        (r, c)
        for row, col in occupied
        for r in range(max(0, row - 2), min(SIZE, row + 3))
        for c in range(max(0, col - 2), min(SIZE, col + 3))
        if board[r][c] == EMPTY
    }

    def priority(move):
        row, col = move
        own = [line_length(board, row, col, player, dr, dc) for dr, dc in DIRECTIONS]
        other = [line_length(board, row, col, -player, dr, dc) for dr, dc in DIRECTIONS]
        return (
            max(own) >= WIN_LENGTH,
            max(other) >= WIN_LENGTH,
            sum(length ** 3 for length in own + other),
            -abs(row - center) - abs(col - center),
            -row,
            -col,
        )

    return sorted(nearby, key=priority, reverse=True)[:limit]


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
