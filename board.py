"""Luật chung và biểu diễn bàn cờ Caro."""


SIZE = 9
EMPTY = 0
X, O = 1, -1
SYMBOLS = {EMPTY: ".", X: "X", O: "O"}
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
WIN_LENGTH = 5
COLUMNS = "ABCDEFGHI"


def inside(row, col):
    return 0 <= row < SIZE and 0 <= col < SIZE


def line_length(board, row, col, player, dr, dc):
    """Đếm chuỗi qua ô đang xét, kể cả khi ô đó vẫn trống."""
    length = 1
    for sign in (-1, 1):
        r, c = row + sign * dr, col + sign * dc
        while inside(r, c) and board[r][c] == player:
            length += 1
            r += sign * dr
            c += sign * dc
    return length


def wins_at(board, move, player):
    row, col = move
    return any(
        line_length(board, row, col, player, dr, dc) >= WIN_LENGTH
        for dr, dc in DIRECTIONS
    )


def legal_moves(board):
    return [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if board[row][col] == EMPTY
    ]
