"""Lưu lịch sử ván cờ và tổng hợp thống kê."""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from game.board import SYMBOLS

SCHEMA_VERSION = 1
HUMAN_MODE = "Người đấu với máy"
AI_MODE = "Máy đấu với máy"


class HistoryError(Exception):
    """Không thể đọc hoặc ghi lịch sử an toàn."""


def history_path():
    base = os.getenv("LOCALAPPDATA")
    directory = Path(base) / "CaroAI" if base else Path.home() / ".caro_ai"
    return directory / "caro_history.json"


def timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def settings_snapshot(settings):
    """Ghi cấu hình của từng máy bằng ký hiệu quân cờ."""
    fields = ("depth", "limit", "iterations", "exploration")
    return {SYMBOLS[player]: dict(zip(fields, values)) for player, values in settings.items()}


class HistoryStore:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else history_path()
        self.records = []
        self.load()

    def load(self):
        if not self.path.exists():
            self.records = []
            return
        try:
            content = self.path.read_text(encoding="utf-8")
            data = json.loads(content)
            if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("Phiên bản dữ liệu không hợp lệ")
            records = data.get("games")
            if not isinstance(records, list) or any(
                not isinstance(record, dict) or not record.get("game_id") for record in records
            ):
                raise ValueError("Danh sách ván cờ không hợp lệ")
            self.records = records
        except (OSError, UnicodeError, ValueError) as exc:
            raise HistoryError(f"Không đọc được lịch sử {self.path}: {exc}") from exc

    def record(self, game):
        if any(item["game_id"] == game["game_id"] for item in self.records):
            return False
        records = self.records + [game]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary = tempfile.mkstemp(
                prefix="caro_", suffix=".tmp", dir=self.path.parent
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                    json.dump({"schema_version": SCHEMA_VERSION, "games": records},
                              stream, ensure_ascii=False, indent=2)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, self.path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        except OSError as exc:
            raise HistoryError(f"Không lưu được lịch sử {self.path}: {exc}") from exc
        self.records = records
        return True


def summarize(records, mode=None):
    selected = [item for item in records if mode is None or item.get("mode") == mode]
    played = [item for item in selected if item.get("moves", 0) > 0 or
              item.get("reason") == "resignation"]
    completed = [item for item in played if item.get("result") != "cancelled"]
    human = [item for item in completed if item.get("mode") == HUMAN_MODE]
    wins = sum(item.get("result") == ("x_win" if item.get("human") == "X" else "o_win")
               for item in human)
    losses = sum(item.get("result") == ("o_win" if item.get("human") == "X" else "x_win")
                 for item in human)
    return {
        "played": len(played), "completed": len(completed),
        "human_wins": wins, "human_losses": losses,
        "draws": sum(item.get("result") == "draw" for item in played),
        "cancelled": sum(item.get("result") == "cancelled" for item in played),
        "x_wins": sum(item.get("result") == "x_win" for item in played),
        "o_wins": sum(item.get("result") == "o_win" for item in played),
        "win_rate": 100 * wins / len(human) if human else 0,
    }
