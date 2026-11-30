"""Các cửa sổ hướng dẫn, lịch sử và thống kê."""

import tkinter as tk
from tkinter import ttk

from game.storage import AI_MODE, HUMAN_MODE, summarize


def open_dialog(root, title, width, height):
    window = tk.Toplevel(root)
    window.title(title)
    window.configure(bg="#e7f2f8")
    window.geometry(f"{width}x{height}")
    window.transient(root)
    return window


def show_rules(root):
    window = open_dialog(root, "Luật chơi", 470, 230)
    tk.Label(window, text="LUẬT CỜ CARO", bg="#e7f2f8", fg="#243b4a",
             font=("Segoe UI", 16, "bold")).pack(pady=(16, 10))
    tk.Label(
        window,
        text="Bàn cờ có 9 hàng và 9 cột. X đi trước.\n"
             "Có ít nhất 5 quân liên tiếp theo hàng, cột hoặc đường chéo là thắng.\n"
             "Bàn đầy mà chưa có người thắng thì hòa.",
        bg="#e7f2f8", fg="#243b4a", font=("Segoe UI", 10),
        justify="left", wraplength=420,
    ).pack(padx=20)
    ttk.Button(window, text="Đóng", command=window.destroy).pack(pady=16)


def result_label(record):
    result = record.get("result")
    if result == "cancelled":
        return "Bị hủy"
    if result == "draw":
        return "Hòa"
    winner = "X" if result == "x_win" else "O"
    if record.get("mode") == AI_MODE:
        return f"Máy {winner} thắng"
    return "Thắng" if record.get("human") == winner else "Thua"


def show_history(root, records):
    window = open_dialog(root, "Lịch sử trận đấu", 900, 500)
    tk.Label(window, text="LỊCH SỬ TRẬN ĐẤU", bg="#e7f2f8", fg="#243b4a",
             font=("Segoe UI", 16, "bold")).pack(pady=(12, 8))
    choices = ("Tất cả", HUMAN_MODE, AI_MODE, "Thắng", "Thua", "Hòa", "Bị hủy")
    selected = tk.StringVar(value=choices[0])
    field = ttk.Combobox(window, textvariable=selected, values=choices,
                         state="readonly", width=28)
    field.pack(anchor="w", padx=16, pady=(0, 8))
    columns = ("number", "date", "mode", "algorithm", "result", "moves", "duration")
    table = ttk.Treeview(window, columns=columns, show="headings")
    for key, title, width in zip(
        columns,
        ("STT", "Ngày giờ", "Chế độ", "Thuật toán máy", "Kết quả", "Nước", "Giây"),
        (42, 155, 155, 240, 100, 55, 55),
    ):
        table.heading(key, text=title)
        table.column(key, width=width, anchor="center" if key in
                     ("number", "moves", "duration") else "w")
    table.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    def fill(_event=None):
        table.delete(*table.get_children())
        for index, item in enumerate(reversed(records), 1):
            label = result_label(item)
            choice = selected.get()
            if choice in (HUMAN_MODE, AI_MODE) and item.get("mode") != choice:
                continue
            if choice in ("Thắng", "Thua", "Hòa", "Bị hủy") and label != choice:
                continue
            algorithm = " / ".join(filter(None, (
                item.get("algorithm_x"), item.get("algorithm_o")
            )))
            table.insert("", "end", values=(
                index, item.get("ended_at", "")[:19], item.get("mode", ""),
                algorithm, label, item.get("moves", 0),
                item.get("duration_seconds", 0),
            ))

    field.bind("<<ComboboxSelected>>", fill)
    fill()


def show_statistics(root, records):
    window = open_dialog(root, "Thống kê", 530, 450)
    tk.Label(window, text="THỐNG KÊ TRẬN ĐẤU", bg="#e7f2f8", fg="#243b4a",
             font=("Segoe UI", 16, "bold")).pack(pady=(14, 10))
    for title, data in (
        ("Tất cả", summarize(records)),
        (HUMAN_MODE, summarize(records, HUMAN_MODE)),
        (AI_MODE, summarize(records, AI_MODE)),
    ):
        frame = tk.Frame(window, bg="#d4e8f4", padx=12, pady=8)
        frame.pack(fill="x", padx=18, pady=5)
        tk.Label(frame, text=title, bg="#d4e8f4", fg="#243b4a",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        line = (f"Đã chơi {data['played']} · Hoàn thành {data['completed']} · "
                f"Hòa {data['draws']} · Hủy {data['cancelled']}\n"
                f"X thắng {data['x_wins']} · O thắng {data['o_wins']}")
        if title == HUMAN_MODE:
            line += (f"\nBạn thắng {data['human_wins']} · Bạn thua "
                     f"{data['human_losses']} · Tỷ lệ thắng {data['win_rate']:.1f}%")
        tk.Label(frame, text=line, bg="#d4e8f4", fg="#243b4a",
                 font=("Segoe UI", 10), justify="left").pack(anchor="w")
    ttk.Button(window, text="Đóng", command=window.destroy).pack(pady=10)
