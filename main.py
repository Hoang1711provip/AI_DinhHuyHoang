"""Cờ Caro 9 × 9 với giao diện Tkinter và terminal."""

import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import perf_counter
from tkinter import ttk

from board import COLUMNS, EMPTY, O, SIZE, SYMBOLS, X, inside, wins_at
from mcts_ai import choose_move as choose_mcts_move
from minimax_ai import choose_move
from random_ai import choose_move as choose_random_move


RANDOM, MINIMAX, MCTS = "Random", "MiniMax + Alpha-Beta", "MCTS + UCT"
ALGORITHMS = (RANDOM, MINIMAX, MCTS)
MAX_DEPTH = 6
DEFAULT_DEPTH = 6
DEFAULT_LIMIT = 8
ITERATIONS = (100, 300, 500)
EXPLORATIONS = (0.5, 1.0, 1.4, 2.0)


def choose_ai_move(board, player, algorithm, settings, cancelled=None):
    depth, limit, iterations, exploration = settings
    if algorithm == MINIMAX:
        move, nodes, elapsed = choose_move(board, player, depth, limit, cancelled=cancelled)
        details = f"Độ sâu {depth} · {nodes} nút · "
    elif algorithm == MCTS:
        move, visits, elapsed = choose_mcts_move(
            board, player, iterations, exploration, cancelled=cancelled
        )
        details = f"{iterations} mô phỏng · c = {exploration}\n{visits} lượt thăm nước chọn · "
    else:
        started = perf_counter()
        move = choose_random_move(board)
        elapsed = perf_counter() - started
        details = ""
    return move, f"{algorithm}\n{details}{elapsed * 1000:.1f} ms"


def move_label(move):
    row, col = move
    return f"{COLUMNS[col]}{row + 1}"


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
    board = [[EMPTY] * SIZE for _ in range(SIZE)]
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


def main():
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
                index = read_number(f"Thuật toán cho máy {SYMBOLS[player]} [2]: ", 1, 3, 2)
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
        if MCTS in algorithms.values():
            print(" · ".join(f"{index} = {value}" for index, value in enumerate(ITERATIONS, 1)))
            iterations = ITERATIONS[read_number("Chọn số lượt mô phỏng [2]: ", 1, 3, 2) - 1]
            print(" · ".join(f"{index} = {value}" for index, value in enumerate(EXPLORATIONS, 1)))
            exploration = EXPLORATIONS[read_number("Chọn hệ số UCT c [3]: ", 1, 4, 3) - 1]
        play_game(human, algorithms, (depth, limit, iterations, exploration))


class CaroWindow:
    CELL = 54
    MARGIN = 34
    PAPER = "#f4f1eb"
    INK = "#24342e"
    MUTED = "#53655d"
    SURFACE = "#e8e3da"
    COLORS = {X: "#226455", O: "#ab492f"}
    HUMAN_MODE = "Người đấu với máy"
    AI_MODE = "Máy đấu với máy"

    def __init__(self, root):
        self.root = root
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.timer = self.search = self.cancelled = None
        root.title("Cờ Caro 9 × 9")
        root.configure(bg=self.PAPER)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)
        root.protocol("WM_DELETE_WINDOW", self.close)

        tk.Label(root, text="Cờ Caro", font=("Segoe UI", 26, "bold"),
                 bg=self.PAPER, fg=self.INK).grid(
                     row=0, column=0, sticky="w", padx=24, pady=(16, 8))
        span = SIZE * self.CELL + 2 * self.MARGIN
        self.canvas = tk.Canvas(root, width=span, height=span,
                                bg="#f6e3bb", highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nw", padx=(24, 0), pady=(0, 24))
        self.canvas.bind("<Button-1>", self.on_click)

        panel = tk.Frame(root, bg=self.PAPER)
        panel.grid(row=1, column=1, sticky="new", padx=24, pady=(0, 24))

        turns = tk.Frame(panel, bg=self.PAPER)
        turns.pack(fill="x")
        self.turn_labels = {}
        for column, player in enumerate((X, O)):
            turns.columnconfigure(column, weight=1, uniform="turns")
            label = tk.Label(turns, font=("Segoe UI", 11, "bold"), pady=10)
            label.grid(row=0, column=column, sticky="ew", padx=(0, 4) if player == X else (4, 0))
            self.turn_labels[player] = label

        self.status = tk.StringVar()
        self.stats = tk.StringVar()
        tk.Label(panel, textvariable=self.status, bg=self.PAPER, fg=self.INK,
                 font=("Segoe UI", 11, "bold"), wraplength=380, justify="left").pack(
                     anchor="w", pady=(10, 14))

        options = tk.Frame(panel, bg=self.PAPER)
        options.pack(fill="x")
        options.columnconfigure((0, 1), weight=1, uniform="options")
        self.mode = self.option(options, 0, 0, "Chế độ", (self.HUMAN_MODE, self.AI_MODE), 0)
        self.side = self.option(options, 0, 1, "Quân của bạn", ("X", "O"), 0)
        self.algorithm_x = self.option(options, 1, 0, "Thuật toán máy X", ALGORITHMS, 1)
        self.algorithm_o = self.option(options, 1, 1, "Thuật toán máy O", ALGORITHMS, 1)
        self.depth = self.option(
            options, 2, 0, "Độ sâu MiniMax", tuple(range(1, MAX_DEPTH + 1)), DEFAULT_DEPTH - 1
        )
        self.limit = self.option(
            options, 2, 1, "Nước ứng viên tối đa", tuple(range(1, 13)), DEFAULT_LIMIT - 1
        )
        self.iterations = self.option(options, 3, 0, "Lượt mô phỏng MCTS", ITERATIONS, 1)
        self.exploration = self.option(options, 3, 1, "Hệ số UCT c", EXPLORATIONS, 2)
        for field in (self.mode, self.side, self.algorithm_x, self.algorithm_o):
            field.bind("<<ComboboxSelected>>", self.on_options_change)
        self.on_options_change()
        tk.Button(panel, text="Bắt đầu ván mới", command=self.new_game,
                  bg=self.COLORS[X], fg="white", activebackground="#194d42",
                  activeforeground="white", relief="flat", cursor="hand2",
                  font=("Segoe UI", 11, "bold"), pady=5).pack(fill="x", pady=(8, 8))
        actions = tk.Frame(panel, bg=self.PAPER)
        actions.pack(fill="x")
        actions.columnconfigure((0, 1, 2), weight=1, uniform="actions")
        self.pause_button = ttk.Button(actions, text="Tạm dừng", command=self.toggle_pause)
        self.resign_button = ttk.Button(actions, text="Đầu hàng", command=self.resign)
        self.end_button = ttk.Button(actions, text="Kết thúc ván", command=self.end_game)
        for column, button in enumerate((self.pause_button, self.resign_button, self.end_button)):
            button.grid(row=0, column=column, sticky="ew", padx=(0, 4) if column < 2 else 0)

        tk.Label(panel, textvariable=self.stats, bg=self.PAPER, fg=self.MUTED,
                 font=("Segoe UI", 10), justify="left").pack(anchor="w", pady=(12, 6))
        self.new_game()
        root.update_idletasks()
        root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())

    def option(self, panel, row, column, title, values, selected):
        group = tk.Frame(panel, bg=self.PAPER)
        group.grid(row=row, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
        tk.Label(group, text=title, bg=self.PAPER, fg=self.INK,
                 font=("Segoe UI", 10)).pack(anchor="w")
        field = ttk.Combobox(group, values=values, state="readonly", width=24)
        field.current(selected)
        field.pack(fill="x", pady=(2, 5))
        return field

    def selected_human(self):
        if self.mode.get() == self.HUMAN_MODE:
            return X if self.side.get() == "X" else O
        return None

    def on_options_change(self, _event=None):
        human = self.selected_human()
        self.side.configure(state="readonly" if human is not None else "disabled")
        algorithms = []
        for player, field in ((X, self.algorithm_x), (O, self.algorithm_o)):
            field.configure(state="disabled" if player == human else "readonly")
            if player != human:
                algorithms.append(field.get())
        for field in (self.depth, self.limit):
            field.configure(state="readonly" if MINIMAX in algorithms else "disabled")
        for field in (self.iterations, self.exploration):
            field.configure(state="readonly" if MCTS in algorithms else "disabled")

    def stop_search(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.search is not None:
            self.cancelled.set()
            self.search.cancel()
            self.search = self.cancelled = None

    def close(self):
        self.stop_search()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def resigning_player(self):
        return self.human if self.human is not None else self.player

    def update_controls(self):
        for player, label in self.turn_labels.items():
            active = self.player == player and not self.finished
            role = "Bạn" if player == self.human else "Máy"
            turn = "\nTạm dừng" if self.paused else "\nĐến lượt"
            label.configure(
                text=f"{SYMBOLS[player]} · {role}" + (turn if active else ""),
                bg=self.COLORS[player] if active else self.SURFACE,
                fg="white" if active else self.INK,
                height=2
            )
        state = "disabled" if self.finished else "normal"
        self.pause_button.configure(text="Tiếp tục" if self.paused else "Tạm dừng", state=state)
        self.resign_button.configure(text=f"Đầu hàng ({SYMBOLS[self.resigning_player()]})", state=state)
        self.end_button.configure(state=state)

    def toggle_pause(self):
        if self.finished:
            return
        self.paused = not self.paused
        if self.paused:
            self.stop_search()
            self.status.set(f"Đã tạm dừng ở lượt {SYMBOLS[self.player]}.")
            self.update_controls()
        else:
            self.next_turn()

    def finish_game(self, message):
        self.stop_search()
        self.paused = False
        self.finished = True
        self.status.set(message)
        self.update_controls()

    def resign(self):
        if not self.finished:
            player = self.resigning_player()
            self.finish_game(f"{SYMBOLS[player]} đầu hàng. {SYMBOLS[-player]} thắng!")

    def end_game(self):
        if not self.finished:
            self.finish_game("Đã kết thúc ván. Không tính thắng, thua hay hòa.")

    def new_game(self):
        self.stop_search()
        self.board = [[EMPTY] * SIZE for _ in range(SIZE)]
        self.player = X
        self.human = self.selected_human()
        self.algorithms = {X: self.algorithm_x.get(), O: self.algorithm_o.get()}
        self.settings = (
            int(self.depth.get()), int(self.limit.get()),
            int(self.iterations.get()), float(self.exploration.get())
        )
        self.move_count = 0
        self.finished = False
        self.paused = False
        self.stats.set("")
        self.draw_board()
        self.next_turn()

    def draw_board(self, last_move=None):
        self.canvas.delete("all")
        start = self.MARGIN
        end = start + SIZE * self.CELL
        for index in range(SIZE + 1):
            pos = start + index * self.CELL
            self.canvas.create_line(start, pos, end, pos, fill="#917a55")
            self.canvas.create_line(pos, start, pos, end, fill="#917a55")
        for index, label in enumerate(COLUMNS):
            center = start + (index + 0.5) * self.CELL
            self.canvas.create_text(center, 16, text=label, fill=self.INK)
            self.canvas.create_text(16, center, text=str(index + 1), fill=self.INK)

        for row, cells in enumerate(self.board):
            for col, player in enumerate(cells):
                if player == EMPTY:
                    continue
                x = start + (col + 0.5) * self.CELL
                y = start + (row + 0.5) * self.CELL
                color = self.COLORS[player]
                if (row, col) == last_move:
                    self.canvas.create_oval(x - 20, y - 20, x + 20, y + 20,
                                            outline=color, width=2)
                self.canvas.create_oval(x - 16, y - 16, x + 16, y + 16,
                                        fill=color, outline="")
                self.canvas.create_text(x, y, text=SYMBOLS[player], fill="white",
                                        font=("Segoe UI", 13, "bold"))

    def on_click(self, event):
        if self.finished or self.paused or self.player != self.human:
            return
        row = (event.y - self.MARGIN) // self.CELL
        col = (event.x - self.MARGIN) // self.CELL
        if inside(row, col):
            if self.board[row][col] == EMPTY:
                self.place_move((row, col))
            else:
                self.status.set("Ô này đã có quân. Hãy chọn ô trống.")

    def place_move(self, move):
        row, col = move
        self.board[row][col] = self.player
        self.move_count += 1
        self.draw_board(move)
        if wins_at(self.board, move, self.player):
            self.finish_game(f"{SYMBOLS[self.player]} thắng!")
        elif self.move_count == SIZE * SIZE:
            self.finish_game("Hòa! Bàn cờ đã đầy.")
        else:
            self.player = -self.player
            self.next_turn()

    def next_turn(self):
        self.update_controls()
        symbol = SYMBOLS[self.player]
        if self.player == self.human:
            self.status.set(f"Lượt của bạn · {symbol}")
        else:
            self.status.set(f"Máy {symbol} đang suy nghĩ…")
            self.timer = self.root.after(220, self.start_search)

    def start_search(self):
        self.timer = None
        snapshot = [row[:] for row in self.board]
        self.cancelled = Event()
        self.search = self.executor.submit(
            choose_ai_move, snapshot, self.player, self.algorithms[self.player], self.settings,
            self.cancelled
        )
        self.poll_search()

    def poll_search(self):
        self.timer = None
        if not self.search.done():
            self.timer = self.root.after(25, self.poll_search)
            return
        move, details = self.search.result()
        self.search = self.cancelled = None
        self.stats.set(f"Máy {SYMBOLS[self.player]} đánh {move_label(move)}\n{details}")
        self.place_move(move)


def launch_gui():
    root = tk.Tk()
    CaroWindow(root)
    root.mainloop()


if __name__ == "__main__":
    if "--cli" in sys.argv[1:]:
        try:
            main()
        except (EOFError, KeyboardInterrupt):
            print("\nĐã thoát trò chơi.")
    else:
        launch_gui()
