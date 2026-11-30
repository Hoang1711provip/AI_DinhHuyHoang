"""Các thao tác dùng chung khi điều phối ván cờ."""

from time import perf_counter

from agents.mcts import choose_move as choose_mcts_move
from agents.minimax import choose_move as choose_minimax_move
from agents.random_agent import choose_move as choose_random_move
from config import MCTS, MINIMAX
from game.board import COLUMNS, EMPTY, SIZE


def new_board():
    return [[EMPTY] * SIZE for _ in range(SIZE)]


def choose_ai_move(board, player, algorithm, settings, cancelled=None):
    depth, limit, iterations, exploration = settings
    if algorithm == MINIMAX:
        move, nodes, elapsed = choose_minimax_move(board, player, depth, limit, cancelled=cancelled)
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
