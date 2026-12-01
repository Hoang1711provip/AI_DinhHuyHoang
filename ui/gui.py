"""Giao diện Tkinter cho trò chơi Caro phong cách làng quê."""

import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Event
from time import monotonic
from tkinter import ttk
from uuid import uuid4

from PIL import ImageTk

from config import (
    ALGORITHMS, DEFAULT_DEPTH, DEFAULT_LIMIT, EXPLORATIONS, ITERATIONS, MAX_DEPTH,
    MCTS, MCTS_ALGORITHMS, MCTS_HEURISTIC, MINIMAX, RANDOM, RANDOM_GUIDED
)
from game.board import DIRECTIONS, EMPTY, O, SIZE, SYMBOLS, X, inside, wins_at
from game.game import choose_ai_move, move_label, new_board
from game.storage import HistoryError, HistoryStore, settings_snapshot, summarize, timestamp
from ui import dialogs
from ui.theme import (
    GOLD, INK, MUTED, O_COLOR, PANEL_BG, X_COLOR, render_bamboo_counter, render_board_paper,
    render_button_face, render_header_banner, render_landscape, render_panel_bubble,
    render_score_banner, render_scroll_banner
)


class SceneButton:
    """Nút bấm vẽ trên Canvas giữ góc bo tròn trong suốt và API configure."""

    def __init__(self, canvas, x, y, width, height, text, command, kind="blue"):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.command = command
        self.state = "normal"
        self.hovered = False
        self.faces = {
            name: ImageTk.PhotoImage(render_button_face(width, height, kind=kind, state=name))
            for name in ("normal", "hover", "disabled")
        }
        self.tag = f"btn_{id(self)}"
        self.bg_id = canvas.create_image(x, y, image=self.faces["normal"],
                                         anchor="nw", tags=("scene_ui", self.tag))
        self.text_id = canvas.create_text(
            x + width / 2, y + height / 2 - 1, text=text, fill="white",
            font=("Segoe UI", 9, "bold"), tags=("scene_ui", self.tag),
        )
        canvas.tag_bind(self.tag, "<Enter>", self._on_enter)
        canvas.tag_bind(self.tag, "<Leave>", self._on_leave)
        canvas.tag_bind(self.tag, "<Button-1>", self._on_click)

    def _refresh(self):
        face = "disabled" if self.state == "disabled" else ("hover" if self.hovered else "normal")
        fg = "#dce4ea" if self.state == "disabled" else "white"
        self.canvas.itemconfigure(self.bg_id, image=self.faces[face])
        self.canvas.itemconfigure(self.text_id, fill=fg)

    def _on_enter(self, _event):
        if self.state != "disabled":
            self.hovered = True
            self.canvas.configure(cursor="hand2")
            self._refresh()

    def _on_leave(self, _event):
        self.hovered = False
        self.canvas.configure(cursor="")
        self._refresh()

    def _on_click(self, _event):
        if self.state != "disabled" and self.command is not None:
            self.command()

    def configure(self, text=None, state=None):
        if text is not None:
            self.canvas.itemconfigure(self.text_id, text=text)
        if state is not None:
            self.state = state
            if state == "disabled":
                self.hovered = False
                self.canvas.configure(cursor="")
            self._refresh()


class CaroWindow:
    SCENE_W = 1040
    SCENE_H = 680
    CELL = 50
    BOARD_X = 24
    BOARD_Y = 72
    BOARD_W = 560
    BOARD_H = 560
    GRID_LEFT = 86
    GRID_TOP = 130
    COLORS = {X: X_COLOR, O: O_COLOR}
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
        self.timer = self.search = self.cancelled = self.thinking_timer = None
        self.generation = 0
        self.closed = False
        self.storage_error = ""
        try:
            self.history = HistoryStore()
        except HistoryError as exc:
            self.history = None
            self.storage_error = str(exc)
        totals = summarize(self.history.records) if self.history else summarize([])
        self.scores = {X: totals["x_wins"], O: totals["o_wins"]}
        self.last_move = None
        self.win_line = None
        self.hover_cell = None
        self.origin_x = 0
        self.origin_y = 0
        self._images = {}

        root.title("Cờ Caro 9 × 9")
        root.geometry(f"{self.SCENE_W}x{self.SCENE_H}")
        root.minsize(self.SCENE_W, self.SCENE_H)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self._setup_styles()
        self.canvas = tk.Canvas(root, width=self.SCENE_W, height=self.SCENE_H,
                                highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", self.on_leave)
        self.canvas.bind("<Configure>", self.on_resize)

        self._build_scene_assets()
        self._build_controls()
        self.new_game()

    def _setup_styles(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "Caro.TCombobox",
            fieldbackground="#f4f9fc",
            background="#89b0cb",
            foreground=INK,
            bordercolor="#5b88a8",
            arrowcolor="#284c66",
            padding=(4, 2),
        )
        style.map(
            "Caro.TCombobox",
            fieldbackground=[("disabled", "#d3e2ec"), ("readonly", "#f4f9fc")],
            foreground=[("disabled", "#6a8090"), ("readonly", INK)],
        )

    def _build_scene_assets(self):
        self._images["bg"] = ImageTk.PhotoImage(render_landscape(self.SCENE_W, self.SCENE_H))
        self._images["header"] = ImageTk.PhotoImage(render_header_banner(616, 60))
        self._images["board"] = ImageTk.PhotoImage(
            render_board_paper(
                SIZE, self.CELL, self.GRID_LEFT - self.BOARD_X,
                self.GRID_TOP - self.BOARD_Y, self.BOARD_W, self.BOARD_H,
            )
        )
        self._images["score"] = ImageTk.PhotoImage(render_score_banner(376, 236))
        self._images["panel"] = ImageTk.PhotoImage(render_panel_bubble(416, 314))
        self._images["bamboo"] = ImageTk.PhotoImage(render_bamboo_counter(56, 180, 0))

        self.bg_item = self.canvas.create_image(0, 0, image=self._images["bg"], anchor="nw")
        self.canvas.create_image(16, 10, image=self._images["header"], anchor="nw", tags="scene_ui")
        self.canvas.create_image(self.BOARD_X, self.BOARD_Y, image=self._images["board"],
                                 anchor="nw", tags="scene_ui")
        self.bamboo_item = self.canvas.create_image(
            588, 66, image=self._images["bamboo"], anchor="nw", tags="scene_ui"
        )
        self.canvas.create_image(644, 10, image=self._images["score"], anchor="nw", tags="scene_ui")
        self.canvas.create_image(604, 248, image=self._images["panel"], anchor="nw", tags="scene_ui")

        # 4 nút ban đầu đặt trên thanh tiêu đề phía trên.
        self.new_game_button = SceneButton(
            self.canvas, 178, 22, 128, 32, "Bắt đầu ván mới", self.new_game, kind="orange"
        )
        self.pause_button = SceneButton(
            self.canvas, 312, 22, 86, 32, "Tạm dừng", self.toggle_pause, kind="blue"
        )
        self.resign_button = SceneButton(
            self.canvas, 404, 22, 104, 32, "Đầu hàng (X)", self.resign, kind="blue"
        )
        self.end_button = SceneButton(
            self.canvas, 514, 22, 92, 32, "Kết thúc ván", self.end_game, kind="blue"
        )
        for x, title, callback in (
            (620, "Cấu hình", self.show_settings),
            (718, "Luật chơi", self.show_rules),
            (816, "Lịch sử", self.show_history),
            (914, "Thống kê", self.show_statistics),
        ):
            SceneButton(self.canvas, x, 578, 94, 35, title, callback, kind="blue")

        # Hai thẻ X và O bên trong lá cờ Tỷ số.
        self.score_cards = {}
        card_boxes = {X: (698, 88, 824, 214), O: (840, 88, 966, 214)}
        for player, (x0, y0, x1, y1) in card_boxes.items():
            cx = (x0 + x1) / 2
            self._draw_card_emblem(cx, y0 - 15, player)
            rect = self.canvas.create_rectangle(
                x0, y0, x1, y1, fill="#b4420c", outline="#e6a82a", width=2, tags="scene_ui"
            )
            role_id = self.canvas.create_text(
                cx, y0 + 25, text="", fill="#fff7e2", font=("Segoe UI", 9, "bold"),
                width=118,
                tags="scene_ui",
            )
            badge_id = self.canvas.create_text(
                cx, y0 + 57, text="", fill="#ffe082", font=("Segoe UI", 10, "bold"),
                tags="scene_ui",
            )
            win_id = self.canvas.create_text(
                cx, y0 + 94, text="Thắng: 0", fill="#f6e3c2", font=("Segoe UI", 10),
                tags="scene_ui",
            )
            self.score_cards[player] = (rect, role_id, badge_id, win_id)
        self.summary_id = self.canvas.create_text(
            832, 240, text="", fill="#fff0c7", font=("Segoe UI", 9, "bold"),
            tags="scene_ui"
        )

    def _draw_card_emblem(self, cx, cy, player):
        if player == X:
            r = 8
            self.canvas.create_line(cx - r, cy - r, cx + r, cy + r, fill=X_COLOR,
                                    width=4, capstyle="round", tags="scene_ui")
            self.canvas.create_line(cx + r, cy - r, cx - r, cy + r, fill=X_COLOR,
                                    width=4, capstyle="round", tags="scene_ui")
        else:
            r = 9
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                    outline=O_COLOR, width=4, tags="scene_ui")

    def _build_controls(self):
        panel_bg = "#d4e8f4"
        panel = tk.Frame(self.canvas, bg=panel_bg, width=384, height=294)
        panel.pack_propagate(False)
        self.panel_window = self.canvas.create_window(
            620, 266, window=panel, anchor="nw", width=384, height=294
        )

        self.status = tk.StringVar()
        self.stats = tk.StringVar()
        self.match_summary = tk.StringVar()
        tk.Label(
            panel, textvariable=self.status, bg=panel_bg, fg="#1d3648",
            font=("Segoe UI", 10, "bold"), wraplength=378, justify="left",
        ).pack(anchor="w", pady=(8, 12), padx=8)
        tk.Label(
            panel, textvariable=self.match_summary, bg=panel_bg, fg=INK,
            font=("Segoe UI", 10, "bold"), justify="left",
        ).pack(anchor="w", padx=8, pady=(0, 10))
        tk.Label(
            panel, text="THÔNG TIN TÌM KIẾM", bg=panel_bg, fg=MUTED,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", padx=8)
        tk.Label(
            panel, textvariable=self.stats, bg=panel_bg, fg=MUTED,
            font=("Segoe UI", 9), wraplength=360, justify="left",
        ).pack(anchor="w", padx=8, pady=(4, 0))
        machines = tk.Frame(panel, bg=panel_bg)
        machines.pack(side="bottom", fill="x", padx=8, pady=(4, 5))
        self.machine_labels = {}
        for column, player in enumerate((X, O)):
            machines.columnconfigure(column, weight=1, uniform="machines")
            label = tk.Label(
                machines, bg="#e7f2f8", fg=INK, font=("Segoe UI", 8),
                anchor="nw", justify="left", wraplength=170, height=6,
                padx=5, pady=4
            )
            label.grid(row=0, column=column, sticky="ew",
                       padx=(0, 3) if player == X else (3, 0))
            self.machine_labels[player] = label

        self.settings_window = tk.Toplevel(self.root)
        self.settings_window.title("Cấu hình ván mới")
        self.settings_window.minsize(470, 0)
        self.settings_window.configure(bg=panel_bg)
        self.settings_window.transient(self.root)
        self.settings_window.protocol("WM_DELETE_WINDOW", self.settings_window.withdraw)
        self.settings_window.withdraw()
        tk.Label(
            self.settings_window, text="CẤU HÌNH VÁN MỚI", bg=panel_bg, fg=INK,
            font=("Segoe UI", 15, "bold"),
        ).pack(pady=(12, 4))
        tk.Label(
            self.settings_window,
            text="Thay đổi có hiệu lực khi bắt đầu ván mới.",
            bg=panel_bg, fg=MUTED,
        ).pack()

        options = tk.Frame(self.settings_window, bg=panel_bg)
        options.pack(fill="x", padx=16, pady=12)
        options.columnconfigure((0, 1), weight=1, uniform="options")
        self.mode = self.option(options, 0, 0, "Chế độ", (self.HUMAN_MODE, self.AI_MODE), 0)
        self.side = self.option(options, 0, 1, "Quân của bạn", ("X", "O"), 0)
        self.algorithm_x = self.option(options, 1, 0, "Thuật toán máy X", ALGORITHMS, 1)
        self.algorithm_o = self.option(options, 1, 1, "Thuật toán máy O", ALGORITHMS, 1)
        self.minimax_fields = {}
        self.mcts_fields = {}
        for column, player in enumerate((X, O)):
            symbol = SYMBOLS[player]
            self.minimax_fields[player] = (
                self.option(options, 2, column, f"MiniMax {symbol} · Độ sâu",
                            tuple(range(1, MAX_DEPTH + 1)), DEFAULT_DEPTH - 1),
                self.option(options, 3, column, f"MiniMax {symbol} · Nước ứng viên tối đa",
                            tuple(range(1, 13)), DEFAULT_LIMIT - 1),
            )
            self.mcts_fields[player] = (
                self.option(options, 4, column, f"MCTS {symbol} · Lượt mô phỏng", ITERATIONS, 1),
                self.option(options, 5, column, f"MCTS {symbol} · Hệ số UCT c", EXPLORATIONS, 2),
            )
        for field in (self.mode, self.side, self.algorithm_x, self.algorithm_o):
            field.bind("<<ComboboxSelected>>", self.on_options_change)
        self.on_options_change()

        tk.Button(
            self.settings_window, text="Đóng", command=self.settings_window.withdraw,
            bg="#24709a", fg="white", relief="flat", padx=20, pady=6,
        ).pack(pady=8)

    def option(self, panel, row, column, title, values, selected):
        panel_bg = "#d4e8f4"
        group = tk.Frame(panel, bg=panel_bg)
        group.grid(row=row, column=column, sticky="ew", padx=(0, 5) if column == 0 else (5, 0))
        tk.Label(group, text=title, bg=panel_bg, fg=INK,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        field = ttk.Combobox(group, values=values, state="readonly", width=22,
                             style="Caro.TCombobox", font=("Segoe UI", 9))
        field.current(selected)
        field.pack(fill="x", pady=(1, 2))
        return field

    def on_resize(self, event):
        width, height = max(self.SCENE_W, event.width), max(self.SCENE_H, event.height)
        new_ox = (width - self.SCENE_W) // 2
        new_oy = (height - self.SCENE_H) // 2
        dx, dy = new_ox - self.origin_x, new_oy - self.origin_y
        if dx or dy:
            self.canvas.move("scene_ui", dx, dy)
            self.canvas.move("piece", dx, dy)
            self.canvas.move("hover", dx, dy)
            self.canvas.move("banner", dx, dy)
            cx, cy = self.canvas.coords(self.panel_window)
            self.canvas.coords(self.panel_window, cx + dx, cy + dy)
            self.origin_x, self.origin_y = new_ox, new_oy
        if (width, height) != self._images.get("bg_size"):
            self._images["bg_size"] = (width, height)
            self._images["bg"] = ImageTk.PhotoImage(render_landscape(width, height))
            self.canvas.itemconfigure(self.bg_item, image=self._images["bg"])

    def selected_human(self):
        if self.mode.get() == self.HUMAN_MODE:
            return X if self.side.get() == "X" else O
        return None

    def show_settings(self):
        self.settings_window.deiconify()
        self.settings_window.lift()

    def show_rules(self):
        dialogs.show_rules(self.root)

    def show_history(self):
        dialogs.show_history(self.root, self.history.records if self.history else [])

    def show_statistics(self):
        dialogs.show_statistics(self.root, self.history.records if self.history else [])

    def on_options_change(self, _event=None):
        human = self.selected_human()
        self.side.configure(state="readonly" if human is not None else "disabled")
        for player, field in ((X, self.algorithm_x), (O, self.algorithm_o)):
            is_machine = player != human
            field.configure(state="readonly" if is_machine else "disabled")
            algorithm = field.get()
            has_minimax = is_machine and algorithm == MINIMAX
            for setting in self.minimax_fields[player]:
                setting.configure(state="readonly" if has_minimax else "disabled")
            has_mcts = is_machine and algorithm in MCTS_ALGORITHMS
            for setting in self.mcts_fields[player]:
                setting.configure(state="readonly" if has_mcts else "disabled")

    def stop_search(self):
        self.generation += 1
        self.stop_thinking()
        if self.timer is not None:
            try:
                self.root.after_cancel(self.timer)
            except tk.TclError:
                pass
            self.timer = None
        if self.search is not None:
            self.cancelled.set()
            self.search.cancel()
            self.search = self.cancelled = None

    def stop_thinking(self):
        if self.thinking_timer is not None:
            try:
                self.root.after_cancel(self.thinking_timer)
            except tk.TclError:
                pass
            self.thinking_timer = None

    def animate_thinking(self, generation, step=0):
        self.thinking_timer = None
        if (self.closed or self.finished or self.paused or
                generation != self.generation or self.player == self.human):
            return
        self.status.set(f"Máy {SYMBOLS[self.player]} đang suy nghĩ" +
                        "." * (step % 3 + 1))
        self.thinking_timer = self.root.after(
            360, lambda: self.animate_thinking(generation, step + 1)
        )

    def close(self):
        if self.closed:
            return
        if not self.finished:
            self.save_result("cancelled", "app_close")
        self.closed = True
        self.stop_search()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def resigning_player(self):
        return self.human if self.human is not None else self.player

    def machine_details(self, player):
        algorithm = self.algorithms[player]
        depth, limit, iterations, exploration = self.settings[player]
        lines = [f"Máy {SYMBOLS[player]} · {algorithm}"]
        if algorithm == MINIMAX:
            lines.append(f"Sâu {depth} · {limit} ứng viên")
        elif algorithm in MCTS_ALGORITHMS:
            lines.append(f"{iterations} mô phỏng · c = {exploration}")
        elif algorithm == RANDOM_GUIDED:
            lines.append("Ưu tiên thắng/chặn")
        else:
            lines.append("Chọn ngẫu nhiên")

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

        lines.append(self.last_search.get(player, "Chưa đánh nước nào."))
        return "\n".join(lines)

    def update_controls(self):
        totals = summarize(self.history.records) if self.history else summarize([])
        self.scores = {X: totals["x_wins"], O: totals["o_wins"]}
        self.canvas.itemconfigure(
            self.summary_id,
            text=f"{totals['played']} ván đã chơi  ·  {totals['draws']} ván hòa"
        )
        self.match_summary.set(
            f"Số nước đi: {self.move_count}\n"
            f"Hoàn thành: {totals['completed']}  ·  Bị hủy: {totals['cancelled']}"
        )
        for player, (rect, role_id, badge_id, win_id) in self.score_cards.items():
            active = self.player == player and not self.finished
            role = "Bạn" if player == self.human else "Máy"
            badge = ("Tạm dừng" if self.paused else "Đến lượt") if active else ""
            algorithm = "Người chơi" if player == self.human else self.algorithms[player]
            self.canvas.itemconfigure(
                role_id, text=f"{SYMBOLS[player]} · {role}\n{algorithm}"
            )
            self.canvas.itemconfigure(badge_id, text=badge)
            self.canvas.itemconfigure(win_id, text=f"Thắng: {self.scores[player]}")
            self.canvas.itemconfigure(
                rect,
                fill="#c95014" if active else "#a83d0a",
                outline="#ffd54f" if active else "#e6a82a",
                width=3 if active else 2,
            )
            details = self.machine_labels[player]
            if player == self.human:
                details.grid_remove()
            else:
                details.grid()
                details.configure(text=self.machine_details(player))

        self._images["bamboo"] = ImageTk.PhotoImage(
            render_bamboo_counter(56, 184, self.move_count)
        )
        self.canvas.itemconfigure(self.bamboo_item, image=self._images["bamboo"])
        state = "disabled" if self.finished else "normal"
        self.pause_button.configure(text="Tiếp tục" if self.paused else "Tạm dừng", state=state)
        self.resign_button.configure(
            text=f"Đầu hàng ({SYMBOLS[self.resigning_player()]})", state=state
        )
        self.end_button.configure(state=state)

    def toggle_pause(self):
        if self.finished:
            return
        self.paused = not self.paused
        if self.paused:
            self.stop_search()
            self.hover_cell = None
            self.canvas.delete("hover")
            self.status.set(f"Đã tạm dừng ở lượt {SYMBOLS[self.player]}.")
            self.update_controls()
        else:
            self.next_turn()

    def save_result(self, result, reason):
        if self.history is None or (self.move_count == 0 and reason != "resignation"):
            return
        record = {
            "game_id": self.game_id,
            "started_at": self.started_at,
            "ended_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "mode": self.game_mode,
            "human": SYMBOLS[self.human] if self.human is not None else None,
            "algorithm_x": self.algorithms[X] if self.human != X else None,
            "algorithm_o": self.algorithms[O] if self.human != O else None,
            "settings": settings_snapshot(self.settings),
            "result": result, "reason": reason, "moves": self.move_count,
            "duration_seconds": round(monotonic() - self.started_clock, 1),
        }
        try:
            self.history.record(record)
        except HistoryError as exc:
            self.storage_error = str(exc)
            self.stats.set(f"Không lưu được lịch sử: {exc}")

    def finish_game(self, message, result, reason, banner_title="", banner_subtitle=""):
        if self.finished:
            return
        self.stop_search()
        self.paused = False
        self.finished = True
        self.save_result(result, reason)
        self.hover_cell = None
        self.canvas.delete("hover")
        self.status.set(message)
        if result == "draw":
            banner_title = "Hòa!"
        elif result == "cancelled":
            banner_title = "Ván đã kết thúc"
        elif self.human is None:
            banner_title = f"Máy {'X' if result == 'x_win' else 'O'} thắng!"
        else:
            winner = X if result == "x_win" else O
            banner_title = "Bạn thắng!" if winner == self.human else "Bạn thua!"
        self.update_controls()
        self.draw_result_banner(banner_title or message, banner_subtitle)

    def resign(self):
        if not self.finished:
            player = self.resigning_player()
            winner = -player
            self.finish_game(
                f"{SYMBOLS[player]} đầu hàng. {SYMBOLS[winner]} thắng!",
                "x_win" if winner == X else "o_win", "resignation",
                f"{SYMBOLS[winner]} thắng!",
                f"{SYMBOLS[player]} đã đầu hàng",
            )

    def end_game(self):
        if not self.finished:
            self.finish_game(
                "Đã kết thúc ván. Không tính thắng, thua hay hòa.",
                "cancelled", "manual_end",
                "Kết thúc ván",
                "Không tính thắng, thua hay hòa",
            )

    def new_game(self):
        if hasattr(self, "finished") and not self.finished:
            self.save_result("cancelled", "restart")
        self.stop_search()
        self.board = new_board()
        self.player = X
        self.human = self.selected_human()
        self.game_mode = self.mode.get()
        self.algorithms = {X: self.algorithm_x.get(), O: self.algorithm_o.get()}
        self.settings = {}
        for player in (X, O):
            if player == self.human:
                continue
            depth, limit = self.minimax_fields[player]
            iterations, exploration = self.mcts_fields[player]
            self.settings[player] = (
                int(depth.get()), int(limit.get()), int(iterations.get()), float(exploration.get())
            )
        self.game_id = str(uuid4())
        self.started_at = timestamp()
        self.started_clock = monotonic()
        self.move_count = 0
        self.last_move = None
        self.win_line = None
        self.hover_cell = None
        self.finished = False
        self.paused = False
        self.stats.set(self.storage_error)
        self.canvas.delete("banner")
        self.last_search = {}
        self.draw_board()
        self.next_turn()

    def _board_origin(self):
        return self.origin_x + self.GRID_LEFT, self.origin_y + self.GRID_TOP

    def draw_board(self, last_move=None):
        self.last_move = last_move
        self.canvas.delete("piece")
        self.canvas.delete("hover")
        gx, gy = self._board_origin()

        for row, cells in enumerate(self.board):
            for col, player in enumerate(cells):
                if player == EMPTY:
                    continue
                x = gx + (col + 0.5) * self.CELL
                y = gy + (row + 0.5) * self.CELL
                if (row, col) == last_move:
                    self.canvas.create_rectangle(
                        gx + col * self.CELL + 3, gy + row * self.CELL + 3,
                        gx + (col + 1) * self.CELL - 3, gy + (row + 1) * self.CELL - 3,
                        outline=GOLD, width=2, fill="#fff6d6", tags="piece",
                    )
                self._draw_symbol(x, y, player, tags="piece")

        if self.win_line is not None:
            (r0, c0), (r1, c1) = self.win_line
            self.canvas.create_line(
                gx + (c0 + 0.5) * self.CELL, gy + (r0 + 0.5) * self.CELL,
                gx + (c1 + 0.5) * self.CELL, gy + (r1 + 0.5) * self.CELL,
                fill="#f59e0b", width=4, capstyle="round", tags="piece",
            )

    def _draw_symbol(self, x, y, player, ghost=False, tags="piece"):
        if player == X:
            r = 14
            color = "#86b4d9" if ghost else X_COLOR
            self.canvas.create_line(x - r, y - r, x + r, y + r, fill=color,
                                    width=4 if ghost else 5, capstyle="round", tags=tags)
            self.canvas.create_line(x + r, y - r, x - r, y + r, fill=color,
                                    width=4 if ghost else 5, capstyle="round", tags=tags)
        else:
            r = 15
            color = "#e89c85" if ghost else O_COLOR
            self.canvas.create_oval(x - r, y - r, x + r, y + r, outline=color,
                                    width=4 if ghost else 5, tags=tags)

    def draw_result_banner(self, title, subtitle=""):
        self.canvas.delete("banner")
        self._images["banner"] = ImageTk.PhotoImage(
            render_scroll_banner(320, 62, title, subtitle)
        )
        cx = self.origin_x + self.BOARD_X + self.BOARD_W // 2
        cy = self.origin_y + 626
        self.canvas.create_image(cx, cy, image=self._images["banner"],
                                 anchor="center", tags="banner")

    def _event_cell(self, event):
        gx, gy = self._board_origin()
        col = int((event.x - gx) // self.CELL)
        row = int((event.y - gy) // self.CELL)
        if inside(row, col):
            return row, col
        return None

    def on_motion(self, event):
        if self.finished or self.paused or self.player != self.human:
            if self.hover_cell is not None:
                self.hover_cell = None
                self.canvas.delete("hover")
            return
        cell = self._event_cell(event)
        if cell is not None and self.board[cell[0]][cell[1]] != EMPTY:
            cell = None
        if cell == self.hover_cell:
            return
        self.hover_cell = cell
        self.canvas.delete("hover")
        if cell is not None:
            gx, gy = self._board_origin()
            row, col = cell
            x = gx + (col + 0.5) * self.CELL
            y = gy + (row + 0.5) * self.CELL
            self._draw_symbol(x, y, self.player, ghost=True, tags="hover")

    def on_leave(self, _event):
        self.hover_cell = None
        self.canvas.delete("hover")

    def on_click(self, event):
        if self.finished or self.paused or self.player != self.human:
            return
        cell = self._event_cell(event)
        if cell is None:
            return
        row, col = cell
        if self.board[row][col] == EMPTY:
            self.place_move((row, col))
        else:
            self.status.set("Ô này đã có quân. Hãy chọn ô trống.")

    def _winning_endpoints(self, move, player):
        row, col = move
        for dr, dc in DIRECTIONS:
            cells = [(row, col)]
            for sign in (-1, 1):
                r, c = row + sign * dr, col + sign * dc
                while inside(r, c) and self.board[r][c] == player:
                    cells.append((r, c))
                    r += sign * dr
                    c += sign * dc
            if len(cells) >= 5:
                cells.sort()
                return cells[0], cells[-1]
        return None

    def place_move(self, move):
        row, col = move
        if self.finished or self.paused or not inside(row, col) or self.board[row][col] != EMPTY:
            return
        self.board[row][col] = self.player
        self.move_count += 1
        won = wins_at(self.board, move, self.player)
        if won:
            self.win_line = self._winning_endpoints(move, self.player)
        self.draw_board(move)
        if won:
            self.finish_game(f"{SYMBOLS[self.player]} thắng!",
                             "x_win" if self.player == X else "o_win", "normal_win")
        elif self.move_count == SIZE * SIZE:
            self.finish_game("Hòa! Bàn cờ đã đầy.", "draw", "board_full",
                             "Hòa!", "Bàn cờ 9 × 9 đã đầy")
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
            generation = self.generation
            self.animate_thinking(generation)
            self.timer = self.root.after(220, lambda: self.start_search(generation))

    def start_search(self, generation):
        self.timer = None
        if (self.closed or self.finished or self.paused or
                generation != self.generation or self.player == self.human):
            return
        snapshot = [row[:] for row in self.board]
        self.cancelled = Event()
        self.search = self.executor.submit(
            choose_ai_move, snapshot, self.player, self.algorithms[self.player],
            self.settings[self.player],
            self.cancelled
        )
        self.update_controls()
        self.poll_search(generation, self.game_id, self.player, self.search)

    def poll_search(self, generation, game_id, player, future):
        self.timer = None
        if (self.closed or self.finished or self.paused or
                generation != self.generation or game_id != self.game_id or
                player != self.player or future is not self.search):
            return
        if not future.done():
            self.timer = self.root.after(
                25, lambda: self.poll_search(generation, game_id, player, future)
            )
            return
        try:
            move, details = future.result()
        except Exception as exc:
            self.stop_thinking()
            self.search = self.cancelled = None
            self.status.set(f"Máy gặp lỗi khi tìm nước đi: {exc}")
            return
        self.stop_thinking()
        self.search = self.cancelled = None
        if (not isinstance(move, (tuple, list)) or len(move) != 2 or
                not all(isinstance(value, int) for value in move) or
                not inside(*move) or self.board[move[0]][move[1]] != EMPTY):
            self.status.set("Máy trả về nước đi không hợp lệ. Hãy bắt đầu ván mới.")
            return
        self.stats.set(f"Máy {SYMBOLS[player]} đánh {move_label(move)}\n{details}")
        _, _, result = details.partition("\n")
        self.last_search[player] = (
            f"Nước: {move_label(move)} · {(result.splitlines() or [''])[-1]}"
        )
        self.place_move(move)


def launch_gui():
    root = tk.Tk()
    CaroWindow(root)
    root.mainloop()
