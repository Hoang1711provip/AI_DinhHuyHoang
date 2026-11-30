"""Hàm đánh giá và xếp hạng nước ứng viên cho MiniMax."""

from game.board import DIRECTIONS, EMPTY, SIZE, WIN_LENGTH, inside, line_length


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
