"""Giao diện Tkinter cho trò chơi Caro."""

import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from tkinter import ttk

from config import (
    ALGORITHMS, DEFAULT_DEPTH, DEFAULT_LIMIT, EXPLORATIONS, ITERATIONS, MAX_DEPTH,
    MCTS, MCTS_ALGORITHMS, MCTS_HEURISTIC, MINIMAX, RANDOM, RANDOM_GUIDED
)
from game.board import COLUMNS, EMPTY, O, SIZE, SYMBOLS, X, inside, wins_at
from game.game import choose_ai_move, move_label, new_board


class CaroWindow:
    CELL = 54
    MARGIN = 34
    PAPER = "#f4f1eb"
    INK = "#24342e"
    SURFACE = "#e8e3da"
    COLORS = {X: "#226455", O: "#ab492f"}
    HUMAN_MODE = "Người đấu với máy"
    AI_MODE = "Máy đấu với máy"
    SEARCH_STATUS = {
        RANDOM: "Đang bốc thăm một ô trống…",
        RANDOM_GUIDED: "Đang kiểm tra nước thắng, chặn và xếp hạng…",
        MINIMAX: "Đang duyệt cây và cắt tỉa Alpha-Beta…",
        MCTS: "Đang tìm kiếm UCT và mô phỏng ngẫu nhiên…",
        MCTS_HEURISTIC: "Đang kiểm tra chiến thuật và mô phỏng có ưu tiên…",
    }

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
        self.machine_labels = {}
        for column, player in enumerate((X, O)):
            turns.columnconfigure(column, weight=1, uniform="turns")
            padding = (0, 4) if player == X else (4, 0)
            label = tk.Label(turns, font=("Segoe UI", 11, "bold"), pady=10)
            label.grid(row=0, column=column, sticky="ew", padx=padding)
            self.turn_labels[player] = label
            details = tk.Label(
                turns, bg=self.SURFACE, fg=self.INK, font=("Segoe UI", 9),
                anchor="nw", justify="left", wraplength=176, padx=8, pady=8
            )
            details.grid(row=1, column=column, sticky="nsew", padx=padding, pady=(4, 0))
            self.machine_labels[player] = details

        self.status = tk.StringVar()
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
        has_mcts = any(algorithm in MCTS_ALGORITHMS for algorithm in algorithms)
        for field in (self.iterations, self.exploration):
            field.configure(state="readonly" if has_mcts else "disabled")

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

    def machine_details(self, player):
        algorithm = self.algorithms[player]
        depth, limit, iterations, exploration = self.settings
        lines = [algorithm]
        if algorithm == MINIMAX:
            lines.append(f"Độ sâu {depth} · Tối đa {limit} ứng viên")
        elif algorithm in MCTS_ALGORITHMS:
            lines.append(f"Ngân sách {iterations} mô phỏng · c = {exploration}")
        elif algorithm == RANDOM_GUIDED:
            lines.append("Ưu tiên thắng hoặc chặn, rồi bốc thăm có trọng số.")
        else:
            lines.append("Các ô trống có xác suất như nhau.")

        if self.finished:
            lines.append("Ván đã kết thúc.")
        elif self.paused:
            lines.append("Tạm dừng.")
        elif player != self.player:
            lines.append("Chờ lượt.")
        elif self.search is None:
            lines.append("Chuẩn bị chọn nước.")
        else:
            lines.append(self.SEARCH_STATUS[algorithm])

        lines.extend(("", self.last_search.get(player, "Chưa đánh nước nào.")))
        return "\n".join(lines)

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
            details = self.machine_labels[player]
            if player == self.human:
                details.grid_remove()
            else:
                details.grid()
                details.configure(text=self.machine_details(player))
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
        self.board = new_board()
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
        self.last_search = {}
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
        self.update_controls()
        self.poll_search()

    def poll_search(self):
        self.timer = None
        if not self.search.done():
            self.timer = self.root.after(25, self.poll_search)
            return
        move, details = self.search.result()
        self.search = self.cancelled = None
        _, _, result = details.partition("\n")
        self.last_search[self.player] = f"Nước trước: {move_label(move)}\n{result}"
        self.place_move(move)


def launch_gui():
    root = tk.Tk()
    CaroWindow(root)
    root.mainloop()
