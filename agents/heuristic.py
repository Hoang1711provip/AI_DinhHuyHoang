"""Hàm đánh giá thế cờ và xếp hạng nước ứng viên."""

from functools import lru_cache

from game.board import DIRECTIONS, EMPTY, SIZE, SYMBOLS, WIN_LENGTH, inside, line_length


WINDOW_SCORES = (0, 1, 8, 50, 600, 5_000)
OPEN_FOUR_BONUS = 8_000
OPEN_THREE_BONUS = 220
BROKEN_THREE_BONUS = 160
SWAP_PLAYERS = str.maketrans("XO", "OX")


LINES = tuple(
    tuple(
        (row + step * dr, col + step * dc)
        for step in range(SIZE)
        if inside(row + step * dr, col + step * dc)
    )
    for row in range(SIZE)
    for col in range(SIZE)
    for dr, dc in DIRECTIONS
    if not inside(row - dr, col - dc)
    and inside(row + (WIN_LENGTH - 1) * dr, col + (WIN_LENGTH - 1) * dc)
)
LINES_BY_MOVE = {
    (row, col): tuple((line, line.index((row, col))) for line in LINES if (row, col) in line)
    for row in range(SIZE)
    for col in range(SIZE)
}


def score_patterns(line):
    """Chấm các mẫu của X trên một đường cờ, với dấu chấm là ô trống."""
    score = 0
    for start in range(len(line) - WIN_LENGTH + 1):
        window = line[start:start + WIN_LENGTH]
        if "O" not in window:
            score += WINDOW_SCORES[window.count("X")]

    # Mẫu đe dọa theo Allis, Searching for Solutions in Games and AI, mục 5.2.2.
    # Trừ mẫu đối xứng dài 7 ô vì cùng một bộ ba khớp hai mẫu dài 6 ô.
    open_threes = line.count(".XXX..") + line.count("..XXX.") - line.count("..XXX..")
    broken_threes = line.count(".XX.X.") + line.count(".X.XX.")
    score += OPEN_FOUR_BONUS * line.count(".XXXX.")
    score += OPEN_THREE_BONUS * open_threes + BROKEN_THREE_BONUS * broken_threes
    return score


@lru_cache(maxsize=32_768)
def line_score(line):
    return score_patterns(line) - score_patterns(line.translate(SWAP_PLAYERS))


def evaluate(board, ai):
    """Lấy tổng điểm mẫu của AI trừ tổng điểm mẫu của đối thủ."""
    return ai * sum(
        line_score("".join(SYMBOLS[board[row][col]] for row, col in line))
        for line in LINES
    )


def score_change(board, player, move):
    """Tính phần thay đổi điểm của X khi đánh vào một ô trống."""
    total = 0
    for line, index in LINES_BY_MOVE[move]:
        before = "".join(SYMBOLS[board[row][col]] for row, col in line)
        after = before[:index] + SYMBOLS[player] + before[index + 1:]
        total += line_score(after) - line_score(before)
    return total


def move_priority(board, player, move):
    """Ưu tiên thắng ngay, chặn thắng, nối chuỗi rồi đến gần tâm."""
    row, col = move
    center = SIZE // 2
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

    return sorted(nearby, key=lambda move: move_priority(board, player, move), reverse=True)[:limit]
