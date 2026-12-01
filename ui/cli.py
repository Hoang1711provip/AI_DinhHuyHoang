"""Giao diện dòng lệnh cho trò chơi Caro."""

from datetime import datetime
from time import monotonic
from uuid import uuid4

from config import (
    ALGORITHMS, DEFAULT_DEPTH, DEFAULT_LIMIT, EXPLORATIONS, ITERATIONS, MAX_DEPTH,
    MCTS_ALGORITHMS, MINIMAX
)
from game.board import COLUMNS, EMPTY, O, SIZE, SYMBOLS, X, wins_at
from game.game import choose_ai_move, move_label, new_board
from game.storage import AI_MODE, HUMAN_MODE, HistoryError, HistoryStore, settings_snapshot, timestamp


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


def play_game(human, algorithms, settings, history=None):
    board = new_board()
    player = X
    moves = 0
    game_id = str(uuid4())
    started_at = timestamp()
    started_clock = monotonic()

    def finish(result, reason):
        if history is None or moves == 0:
            return
        record = {
            "game_id": game_id, "started_at": started_at,
            "ended_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "mode": HUMAN_MODE if human is not None else AI_MODE,
            "human": SYMBOLS[human] if human is not None else None,
            "algorithm_x": algorithms.get(X), "algorithm_o": algorithms.get(O),
            "settings": settings_snapshot(settings),
            "result": result, "reason": reason, "moves": moves,
            "duration_seconds": round(monotonic() - started_clock, 1),
        }
        try:
            history.record(record)
        except HistoryError as exc:
            print(f"Không lưu được lịch sử: {exc}")

    for _ in range(SIZE * SIZE):
        show_board(board)
        if player == human:
            move = read_move(board, player)
            if move is None:
                finish("cancelled", "manual_end")
                return
        else:
            move, details = choose_ai_move(board, player, algorithms[player], settings[player])
            print(f"Máy {SYMBOLS[player]} đánh {move_label(move)}")
            print(details)

        row, col = move
        board[row][col] = player
        moves += 1
        if wins_at(board, move, player):
            show_board(board)
            print(f"{SYMBOLS[player]} thắng!")
            finish("x_win" if player == X else "o_win", "normal_win")
            return
        player = -player

    show_board(board)
    print("Hòa! Bàn cờ đã đầy.")
    finish("draw", "board_full")


def launch_cli():
    try:
        history = HistoryStore()
    except HistoryError as exc:
        print(f"Không đọc được lịch sử: {exc}")
        history = None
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

        settings = {}
        for player, algorithm in algorithms.items():
            symbol = SYMBOLS[player]
            depth, limit = DEFAULT_DEPTH, DEFAULT_LIMIT
            iterations, exploration = ITERATIONS[1], EXPLORATIONS[2]
            if algorithm == MINIMAX:
                depth = read_number(
                    f"Độ sâu máy {symbol} (1–{MAX_DEPTH}) [{DEFAULT_DEPTH}]: ",
                    1, MAX_DEPTH, DEFAULT_DEPTH
                )
                limit = read_number(
                    f"Nước ứng viên tối đa máy {symbol} (1–12) [{DEFAULT_LIMIT}]: ",
                    1, 12, DEFAULT_LIMIT
                )
            elif algorithm in MCTS_ALGORITHMS:
                print(" · ".join(f"{index} = {value}" for index, value in enumerate(ITERATIONS, 1)))
                index = read_number(f"Lượt mô phỏng máy {symbol} [2]: ", 1, len(ITERATIONS), 2)
                iterations = ITERATIONS[index - 1]
                print(" · ".join(f"{index} = {value}" for index, value in enumerate(EXPLORATIONS, 1)))
                index = read_number(f"Hệ số UCT c máy {symbol} [3]: ", 1, len(EXPLORATIONS), 3)
                exploration = EXPLORATIONS[index - 1]
            settings[player] = (depth, limit, iterations, exploration)
        play_game(human, algorithms, settings, history)
