"""Chạy và xác thực từng ván bằng các thuật toán hiện có."""

from math import isfinite
from random import Random
from time import perf_counter

from agents import mcts, minimax, random_agent
from game.board import DIRECTIONS, EMPTY, O, SIZE, SYMBOLS, WIN_LENGTH, X, inside, wins_at
from game.game import move_label, new_board


WINNING_LINES = tuple(
    tuple((row + offset * dr, col + offset * dc) for offset in range(WIN_LENGTH))
    for row in range(SIZE)
    for col in range(SIZE)
    for dr, dc in DIRECTIONS
    if inside(row + (WIN_LENGTH - 1) * dr, col + (WIN_LENGTH - 1) * dc)
)


def choose_move(board, side, agent, rng):
    if agent.name == "random":
        started = perf_counter()
        move = random_agent.choose_move(board, rng)
        return move, perf_counter() - started, {}
    if agent.name == "minimax_alpha_beta":
        move, nodes, elapsed = minimax.choose_move(board, side, agent.depth, agent.limit)
        return move, elapsed, {"nodes_visited": nodes}
    if agent.name == "mcts_uct":
        move, visits, elapsed = mcts.choose_move(
            board, side, agent.iterations, agent.c, rng,
            heuristic=agent.rollout == "heuristic",
        )
        return move, elapsed, {
            "selected_move_visits": visits,
            "iterations_completed": agent.iterations if visits else 0,
        }
    raise ValueError(f"Thuật toán không hợp lệ: {agent.name}")


def check_move(board, move):
    if (not isinstance(move, (list, tuple)) or len(move) != 2
            or any(type(index) is not int for index in move) or not inside(*move)):
        raise ValueError(f"Tọa độ nước đi không hợp lệ: {move!r}")
    row, col = move
    if board[row][col] != EMPTY:
        raise ValueError(f"Ô đã có quân: {move_label(move)}")


def validate_result(moves, winner):
    """Phát lại ván và xác định kết quả bằng các đoạn năm ô độc lập."""
    if not 1 <= len(moves) <= SIZE * SIZE:
        raise ValueError("Số nước đi không hợp lệ.")
    board = new_board()
    detected = EMPTY
    for index, entry in enumerate(moves, 1):
        side = X if index % 2 else O
        move = (entry["row"] - 1, entry["col"] - 1)
        if entry["side"] != SYMBOLS[side] or entry["ply"] != index:
            raise ValueError("Lịch sử sai thứ tự hoặc sai lượt.")
        check_move(board, move)
        board[move[0]][move[1]] = side
        if any(all(board[row][col] == side for row, col in line) for line in WINNING_LINES):
            detected = side
            if index != len(moves):
                raise ValueError("Có nước đi sau khi ván đã kết thúc.")
    if detected != winner or (winner == EMPTY and len(moves) != SIZE * SIZE):
        raise ValueError("Kết quả ván không khớp với lịch sử nước đi.")


def play_game(matchup, seed, a_side):
    agents = {a_side: matchup.a, -a_side: matchup.b}
    # Biến thể MCTS cùng seed nhận cùng chuỗi ban đầu. Random dùng luồng riêng.
    rngs = {side: Random(f"{seed}:{agent.name}") for side, agent in agents.items()}
    board = new_board()
    moves = []
    winner = EMPTY
    for ply in range(1, SIZE * SIZE + 1):
        side = X if ply % 2 else O
        agent = agents[side]
        snapshot = [row[:] for row in board]
        move, elapsed, stats = choose_move(snapshot, side, agent, rngs[side])
        if snapshot != board:
            raise ValueError(f"{agent.name} đã thay đổi bàn cờ đầu vào.")
        check_move(board, move)
        if not isfinite(elapsed) or elapsed < 0:
            raise ValueError(f"Thời gian suy luận không hợp lệ: {elapsed!r}")
        row, col = move
        board[row][col] = side
        moves.append({
            "ply": ply, "side": SYMBOLS[side], "agent_slot": "A" if side == a_side else "B",
            "algorithm": agent.name, "move": move_label(move), "row": row + 1, "col": col + 1,
            "elapsed_ms": elapsed * 1_000, **stats,
        })
        if wins_at(board, move, side):
            winner = side
            break

    validate_result(moves, winner)
    return {
        "winner_side": SYMBOLS[winner] if winner else "",
        "result_a": "draw" if not winner else ("win" if winner == a_side else "loss"),
        "moves": moves,
    }

