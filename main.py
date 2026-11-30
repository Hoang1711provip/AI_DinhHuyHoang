"""Điểm chạy của trò chơi Caro 9 × 9."""

import sys


if __name__ == "__main__":
    if "--cli" in sys.argv[1:]:
        from ui.cli import launch_cli

        try:
            launch_cli()
        except (EOFError, KeyboardInterrupt):
            print("\nĐã thoát trò chơi.")
    else:
        from ui.gui import launch_gui

        launch_gui()
