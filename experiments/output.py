"""Checkpoint SQLite và xuất kết quả thô, bảng tổng hợp."""

import csv
import json
import os
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from sqlite3 import connect

from openpyxl import Workbook

from experiments.plan import SUITES
from game.board import X


AGENT_FIELDS = ("name", "depth", "limit", "iterations", "c", "rollout")
MATCH_FIELDS = ["matchup_id", "experiments"] + [
    f"{slot}_{field}" for slot in ("a", "b") for field in AGENT_FIELDS
]
GAME_FIELDS = MATCH_FIELDS + [
    "game_id", "pair", "seed", "a_side", "first_side", "first_agent_slot", "first_algorithm",
    "winner_side", "winner_algorithm", "result_a", "move_count", "move_history",
]
MOVE_FIELDS = MATCH_FIELDS + [
    "game_id", "pair", "seed", "ply", "side", "agent_slot", "algorithm", "move", "row", "col",
    "elapsed_ms", "nodes_visited", "selected_move_visits", "iterations_completed",
]


@contextmanager
def checkpoint(directory, environment):
    directory.mkdir(parents=True, exist_ok=True)
    db = connect(directory / "checkpoint.sqlite3", timeout=60)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS metadata (environment TEXT NOT NULL)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS games (
                    matchup TEXT NOT NULL, pair INTEGER NOT NULL, a_side INTEGER NOT NULL,
                    seed INTEGER NOT NULL, result TEXT NOT NULL,
                    PRIMARY KEY (matchup, pair, a_side)
                )
            """)
            previous = db.execute("SELECT environment FROM metadata").fetchone()
            if previous is None:
                db.execute("INSERT INTO metadata VALUES (?)", (json.dumps(environment),))
            elif json.loads(previous[0]) != environment:
                raise ValueError("Checkpoint khác môi trường, phiên bản mã hoặc cấu hình. Chọn thư mục kết quả khác.")
        yield db
    finally:
        db.close()


@contextmanager
def temporary_output(path):
    temporary = path.with_name(f".{path.stem}.{os.getpid()}.tmp{path.suffix}")
    try:
        yield temporary
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_environment(directory, environment):
    with temporary_output(directory / "environment.json") as path:
        path.write_text(json.dumps(environment, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def matchup_columns(matchup):
    columns = {
        "matchup_id": matchup.id,
        "experiments": ";".join(suite for suite, matchups in SUITES.items() if matchup in matchups),
    }
    for slot, agent in (("a", matchup.a), ("b", matchup.b)):
        columns.update({f"{slot}_{field}": value for field, value in asdict(agent).items()})
    return columns


def iter_results(db):
    query = "SELECT matchup, pair, a_side, seed, result FROM games ORDER BY matchup, pair, a_side DESC"
    for matchup, pair, a_side, seed, result in db.execute(query):
        yield matchup, pair, a_side, seed, json.loads(result)


def export_results(db, directory, matchups, pair_count):
    totals = defaultdict(lambda: {"win": 0, "draw": 0, "loss": 0, "A": 0, "B": 0,
                                  "ms_A": 0.0, "ms_B": 0.0})
    known = {matchup.id: matchup_columns(matchup) for matchup in matchups}
    with (temporary_output(directory / "raw_games.csv") as game_path,
          temporary_output(directory / "raw_moves.csv") as move_path):
        with (game_path.open("w", encoding="utf-8-sig", newline="") as game_file,
              move_path.open("w", encoding="utf-8-sig", newline="") as move_file):
            games = csv.DictWriter(game_file, GAME_FIELDS)
            plies = csv.DictWriter(move_file, MOVE_FIELDS)
            games.writeheader()
            plies.writeheader()
            for matchup, pair, a_side, seed, result in iter_results(db):
                first = "A" if a_side == X else "B"
                a_symbol = "X" if a_side == X else "O"
                common = {
                    **known[matchup], "game_id": f"{matchup}:{pair:02d}:{a_symbol}",
                    "pair": pair, "seed": seed,
                }
                moves = result["moves"]
                winner_slot = {"win": "a", "loss": "b"}.get(result["result_a"])
                games.writerow({
                    **common, "a_side": a_symbol, "first_side": "X", "first_agent_slot": first,
                    "first_algorithm": common[f"{first.lower()}_name"],
                    "winner_side": result["winner_side"],
                    "winner_algorithm": common[f"{winner_slot}_name"] if winner_slot else "",
                    "result_a": result["result_a"], "move_count": len(moves),
                    "move_history": " ".join(move["move"] for move in moves),
                })
                total = totals[matchup]
                total[result["result_a"]] += 1
                for move in moves:
                    plies.writerow({**common, **move})
                    slot = move["agent_slot"]
                    total[slot] += 1
                    total[f"ms_{slot}"] += move["elapsed_ms"]
    save_workbook(directory, totals, pair_count)


def save_workbook(directory, totals, pair_count):
    workbook = Workbook()
    workbook.remove(workbook.active)
    for suite, matchups in SUITES.items():
        sheet = workbook.create_sheet(suite)
        sheet.append([
            *MATCH_FIELDS, "perspective", "games_expected", "games_played",
            "wins", "draws", "losses", "win_rate", "draw_rate", "loss_rate",
            "a_mean_ms_per_move", "b_mean_ms_per_move",
        ])
        for matchup in matchups:
            total = totals[matchup.id]
            win, draw, loss = (total[key] for key in ("win", "draw", "loss"))
            count = win + draw + loss
            # TN01: góc nhìn của thuật toán A. TN02–TN04: B luôn là MCTS.
            perspective = matchup.a.name if suite == "TN01" else matchup.b.name
            if suite != "TN01":
                win, loss = loss, win
            sheet.append([
                *matchup_columns(matchup).values(), perspective, 2 * pair_count, count,
                win, draw, loss, *(value / count if count else None for value in (win, draw, loss)),
                *(total[f"ms_{slot}"] / total[slot] if total[slot] else None for slot in ("A", "B")),
            ])
        for row in sheet.iter_rows(min_row=2):
            for cell in row[-5:-2]:
                cell.number_format = "0.00%"
            for cell in row[-2:]:
                cell.number_format = "0.000"
        sheet.freeze_panes = "B2"
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            column_letter = column[0].column_letter
            sheet.column_dimensions[column_letter].width = min(
                34, max(11, max(len(str(cell.value or "")) for cell in column) + 2)
            )
    with temporary_output(Path(directory) / "summary.xlsx") as path:
        workbook.save(path)

