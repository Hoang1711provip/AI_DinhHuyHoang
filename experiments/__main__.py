"""Điểm chạy thực nghiệm Caro, xem --help để biết các tham số."""

import argparse
import hashlib
import json
import platform
import sys
from dataclasses import asdict
from pathlib import Path

import psutil

from experiments.output import checkpoint, export_results, write_environment
from experiments.plan import BASE_SEED, PAIRS, SUITES, schedule, unique_matchups
from experiments.runner import play_game
from game.board import SYMBOLS


def cpu_name():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition(":")
            if name.strip() == "model name":
                return value.strip()
    return platform.processor() or platform.machine()


def environment_info(pairs):
    project = Path(__file__).resolve().parents[1]
    sources = (
        "agents/minimax.py", "agents/mcts.py", "agents/random_agent.py",
        "agents/heuristic.py", "game/board.py", "game/game.py", "config.py",
        "experiments/plan.py", "experiments/runner.py",
    )
    seeds = list(dict.fromkeys(seed for _, _, seed, _ in schedule(pairs, ("TN01",))))
    return {
        "schema_version": 1,
        "cpu": {"model": cpu_name(), "physical_cores": psutil.cpu_count(logical=False),
                "logical_cores": psutil.cpu_count()},
        "ram_bytes": psutil.virtual_memory().total,
        "os": platform.platform(),
        "python": platform.python_version(),
        "source_sha256": {name: hashlib.sha256((project / name).read_bytes()).hexdigest()
                          for name in sources},
        "base_seed": BASE_SEED,
        "pair_seeds": seeds,
        "rng": "random.Random(f'{pair_seed}:{algorithm}')",
        "pairs_per_matchup": pairs,
        "games_per_matchup": 2 * pairs,
        "time_limit_seconds": None,
        "execution": "sequential",
        "experiments": {suite: [matchup.id for matchup in matchups]
                        for suite, matchups in SUITES.items()},
        "matchups": [asdict(matchup) for matchup in unique_matchups(SUITES)],
    }


def run(directory, pairs, suites):
    environment = environment_info(pairs)
    games = list(schedule(pairs, suites))
    with checkpoint(directory, environment) as db:
        write_environment(directory, environment)
        print(f"{', '.join(suites)} · {len(games)} ván · {directory}", flush=True)
        reused = 0
        try:
            for index, (matchup, pair, seed, side) in enumerate(games, 1):
                # Giữ khóa trong ván để hai tiến trình không ghi hoặc tính cùng một ván.
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    key = (matchup.id, pair, side)
                    existing = db.execute(
                        "SELECT 1 FROM games WHERE matchup=? AND pair=? AND a_side=?", key,
                    ).fetchone()
                    if existing:
                        reused += 1
                        continue
                    print(f"[{index}/{len(games)}] {matchup.id} · cặp {pair}/{pairs} · A={SYMBOLS[side]}",
                          end=" ", flush=True)
                    result = play_game(matchup, seed, side)
                    db.execute("INSERT INTO games VALUES (?, ?, ?, ?, ?)",
                               (*key, seed, json.dumps(result)))
                winner = result["winner_side"] or "hòa"
                print(f"→ {winner}, {len(result['moves'])} nước", flush=True)
        finally:
            # SQLite đã lưu từng ván. Các tệp xuất được dựng lại cả khi nhấn Ctrl+C.
            print("\nĐang xuất dữ liệu đã lưu…", flush=True)
            export_results(db, directory, unique_matchups(SUITES), pairs)
        print(f"Hoàn tất {len(games)} ván, gồm {reused} ván dùng lại từ checkpoint.", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Chạy thực nghiệm Caro tuần tự, không dùng GUI.")
    parser.add_argument("experiment", nargs="?", default="all", type=str.upper,
                        choices=["ALL", *SUITES], help="ALL hoặc TN01–TN04")
    parser.add_argument("--results", type=Path, default=Path("results"), help="Thư mục kết quả")
    parser.add_argument("--pairs", type=int, choices=range(1, PAIRS + 1), metavar=f"1–{PAIRS}",
                        default=PAIRS, help="Số cặp mỗi cấu hình. Dùng thư mục riêng khi chạy thử.")
    args = parser.parse_args()
    suites = tuple(SUITES) if args.experiment.upper() == "ALL" else (args.experiment,)
    try:
        run(args.results.resolve(), args.pairs, suites)
    except KeyboardInterrupt:
        print("Đã dừng. Chạy lại cùng lệnh để tiếp tục.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())

