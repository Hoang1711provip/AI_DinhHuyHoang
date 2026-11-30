"""Luật chung và biểu diễn bàn cờ Caro."""


SIZE = 9
EMPTY = 0
X, O = 1, -1
SYMBOLS = {EMPTY: ".", X: "X", O: "O"}
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
WIN_LENGTH = 5
COLUMNS = "ABCDEFGHI"
MASK_STRIDE = SIZE + 1
CELL_MASKS = tuple(
    tuple(1 << (row * MASK_STRIDE + col) for col in range(SIZE))
    for row in range(SIZE)
)
BOARD_MASK = sum(sum(row) for row in CELL_MASKS)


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


def board_masks(board):
    """Mã hóa hai bên, với một bit đệm sau mỗi hàng."""
    masks = {X: 0, O: 0}
    for row, cells in enumerate(board):
        for col, player in enumerate(cells):
            if player != EMPTY:
                masks[player] |= CELL_MASKS[row][col]
    return masks[X], masks[O]


def winning_mask(stones, empty):
    """Tìm các ô trống hoàn thành một đoạn năm quân, theo cả bốn hướng."""
    result = 0
    for step in (1, MASK_STRIDE, MASK_STRIDE - 1, MASK_STRIDE + 1):
        # Canh năm vị trí về đầu đoạn, rồi thử lần lượt thiếu từng vị trí.
        a, b = stones, stones >> step
        c, d, e = stones >> (2 * step), stones >> (3 * step), stones >> (4 * step)
        result |= (b & c & d & e) | ((a & c & d & e) << step)
        result |= ((a & b & d & e) << (2 * step)) | ((a & b & c & e) << (3 * step))
        result |= (a & b & c & d) << (4 * step)
    return result & empty


def first_mask_move(mask):
    """Trả về tọa độ của bit thấp nhất trong mặt nạ khác 0."""
    return divmod((mask & -mask).bit_length() - 1, MASK_STRIDE)
