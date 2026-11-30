"""Giao diện dòng lệnh cho trò chơi Caro."""

from config import (
    ALGORITHMS, DEFAULT_DEPTH, DEFAULT_LIMIT, EXPLORATIONS, ITERATIONS, MAX_DEPTH,
    MCTS_ALGORITHMS, MINIMAX
)
from game.board import COLUMNS, EMPTY, O, SIZE, SYMBOLS, X, wins_at
from game.game import choose_ai_move, move_label, new_board


def show_board(board):
    print("\n  " + " ".join(COLUMNS))
    for index, row in enumerate(board, start=1):
        print(f"{index} " + " ".join(SYMBOLS[cell] for cell in row))


def read_number(prompt, minimum, maximum, default):
    while True:
        value = input(prompt).strip()
        if not value:
            return default
        try:
            number = int(value)
        except ValueError:
            number = minimum - 1
        if minimum <= number <= maximum:
            return number
        print(f"Hãy nhập số từ {minimum} đến {maximum}.")


def read_move(board, player):
    while True:
        value = input(f"Lượt {SYMBOLS[player]} (ví dụ E5, Q để thoát): ").strip().upper()
        if value == "Q":
            return None
        if len(value) == 2 and value[0] in COLUMNS and value[1] in "123456789":
            col, row = COLUMNS.index(value[0]), int(value[1]) - 1
            if board[row][col] == EMPTY:
                return row, col
            print("Ô này đã có quân.")
        else:
            print("Nhập tên cột A–I rồi đến số hàng 1–9.")


def play_game(human, algorithms, settings):
    board = new_board()
    player = X
    for _ in range(SIZE * SIZE):
        show_board(board)
        if player == human:
            move = read_move(board, player)
            if move is None:
                return
        else:
            move, details = choose_ai_move(board, player, algorithms[player], settings)
            print(f"Máy {SYMBOLS[player]} đánh {move_label(move)}")
            print(details)

        row, col = move
        board[row][col] = player
        if wins_at(board, move, player):
            show_board(board)
            print(f"{SYMBOLS[player]} thắng!")
            return
        player = -player

    show_board(board)
    print("Hòa! Bàn cờ đã đầy.")


def launch_cli():
    print("CỜ CARO 9 × 9")
    print("X đi trước. Có ít nhất 5 quân liên tiếp là thắng.")
    while True:
        print("\n1. Người đấu với máy\n2. Máy đấu với máy\n0. Thoát")
        mode = read_number("Chọn chế độ [1]: ", 0, 2, 1)
        if mode == 0:
            return

        human = None
        if mode == 1:
            side = read_number("Chọn quân 1 = X, 2 = O [1]: ", 1, 2, 1)
            human = X if side == 1 else O
        print(" · ".join(f"{index} = {name}" for index, name in enumerate(ALGORITHMS, 1)))
        algorithms = {}
        for player in (X, O):
            if player != human:
                index = read_number(
                    f"Thuật toán cho máy {SYMBOLS[player]} [2]: ", 1, len(ALGORITHMS), 2
                )
                algorithms[player] = ALGORITHMS[index - 1]

        depth, limit = DEFAULT_DEPTH, DEFAULT_LIMIT
        iterations, exploration = ITERATIONS[1], EXPLORATIONS[2]
        if MINIMAX in algorithms.values():
            depth = read_number(
                f"Độ sâu tìm kiếm (1–{MAX_DEPTH}) [{DEFAULT_DEPTH}]: ",
                1, MAX_DEPTH, DEFAULT_DEPTH
            )
            limit = read_number(
                f"Số nước ứng viên tối đa (1–12) [{DEFAULT_LIMIT}]: ", 1, 12, DEFAULT_LIMIT
            )
        if any(algorithm in MCTS_ALGORITHMS for algorithm in algorithms.values()):
            print(" · ".join(f"{index} = {value}" for index, value in enumerate(ITERATIONS, 1)))
            iterations = ITERATIONS[read_number("Chọn số lượt mô phỏng [2]: ", 1, 3, 2) - 1]
            print(" · ".join(f"{index} = {value}" for index, value in enumerate(EXPLORATIONS, 1)))
            exploration = EXPLORATIONS[read_number("Chọn hệ số UCT c [3]: ", 1, 4, 3) - 1]
        play_game(human, algorithms, (depth, limit, iterations, exploration))
