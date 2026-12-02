# Cờ Caro AI 9 × 9

Trò chơi Cờ Caro có hai chế độ **người đấu với máy** và **máy đấu với máy**. X đi trước, hai bên luân phiên đánh vào ô trống. Có ít nhất 5 quân liên tiếp theo hàng ngang, cột dọc hoặc đường chéo là thắng. Bàn đầy mà chưa có bên thắng thì hòa. GUI hiển thị trạng thái từng máy, lịch sử và thống kê ván đấu.

## Cấu trúc dự án

| Tệp hoặc thư mục | Chức năng |
| --- | --- |
| `main.py`, `config.py` | Điểm chạy và các lựa chọn cấu hình của trò chơi. |
| `game/` | `board.py` chứa luật và thao tác bàn cờ, `game.py` điều phối gọi AI, `storage.py` lưu lịch sử và tổng hợp thống kê. |
| `agents/` | `random_agent.py` chứa hai chế độ Random, `minimax.py` chứa MiniMax + Alpha-Beta, `mcts.py` chứa MCTS + UCT, `heuristic.py` chấm thế cờ và xếp hạng nước đi. |
| `ui/` | `gui.py` và `cli.py` là hai giao diện. `dialogs.py` chứa các hộp thoại, `theme.py` dựng hình ảnh bằng Pillow. |
| `experiments/` | `__main__.py` điều phối chạy, `plan.py` lập lịch, `runner.py` chạy và kiểm tra từng ván, `output.py` lưu checkpoint và xuất CSV/XLSX. |
| `tests/` | Kiểm thử logic GUI, lưu trữ và lịch đấu thực nghiệm. |
| `results/`, `results_v2/` | Dữ liệu đợt đầu và đợt TN02–TN03 với Guided Random. |

## Cài đặt và chạy trên Windows

Dùng **Python 3.12** có **Tkinter**. Bộ thực nghiệm đã chạy trên Python 3.12.0. GUI cần Pillow, bộ thực nghiệm cần `openpyxl` và `psutil`. CLI chơi cờ chỉ dùng thư viện chuẩn. Mở PowerShell tại thư mục gốc:

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python main.py          # GUI
& $python main.py --cli    # Terminal
```

Nếu đã có `.venv`, dùng lại môi trường đó. Trong PyCharm, chọn trình thông dịch trong `.venv` rồi chạy `main.py`.

## Chơi và cấu hình thuật toán

- **GUI** — Mở **Cấu hình**, chọn chế độ, bên người chơi nếu có, thuật toán và thông số cho từng máy. Bắt đầu ván mới để áp dụng. Nhấp ô trống khi đến lượt. GUI có thể tạm dừng, tiếp tục, đầu hàng hoặc kết thúc ván.
- **CLI** — Chọn `1` để người đấu máy, `2` để máy đấu máy, `0` để thoát ở menu. Nhập tọa độ như `E5` khi đến lượt người chơi hoặc `Q` để kết thúc ván. Enter ở lời nhắc số sẽ dùng giá trị mặc định.
- GUI và CLI dùng chung lịch sử tại `%LOCALAPPDATA%\CaroAI\caro_history.json` trên Windows. GUI có mục **Lịch sử** và **Thống kê**.

| Lựa chọn CLI | Thuật toán | Cấu hình và cách chọn nước |
| --- | --- | --- |
| 1 | Random | Chọn đồng đều trong các ô trống. |
| 2 | MiniMax + Alpha-Beta | Độ sâu 1–6, tối đa 1–12 ứng viên, mặc định 6 và 8. |
| 3 | MCTS + UCT | Rollout ngẫu nhiên. Chọn 100, 300 hoặc 500 lượt và `c` trong 0,5 / 1,0 / 1,4 / 2,0. Mặc định 300 và 1,4. |
| 4 | MCTS + UCT (Heuristic) | Cùng tham số MCTS. Rollout ưu tiên thắng/chặn ngay, sau đó chấm một mẫu nước đi. |
| 5 | Guided Random (*Random có ưu tiên*) | Ưu tiên nước thắng hoặc chặn thắng, rồi bốc thăm có trọng số trong tối đa 8 ứng viên xếp hạng cao. |

Mỗi máy có thể đặt tham số MiniMax hoặc MCTS riêng. Cả hai chế độ MCTS có thể chọn ngay nước thắng hoặc chặn ở gốc, với 0 lượt mô phỏng cho nước đó.

## Tái lập thực nghiệm

Bộ chạy dùng Random cơ bản, MiniMax + Alpha-Beta với `depth = 2`, `limit = 5`, và MCTS mặc định với `c = 1.4`, `iterations = 300`, Random Rollout. Các khảo sát chỉ thay đổi tham số trong bảng:

| Thực nghiệm | Cấu hình | Số ván theo sheet |
| --- | --- | ---: |
| TN01 | Random–MiniMax, Random–MCTS, MiniMax–MCTS. | 300 |
| TN02 | MCTS Random Rollout đấu Guided Random. `c = 0.5, 1.0, 1.4, 2.0`, cố định 300 lượt. | 400 |
| TN03 | MCTS Random Rollout đấu Guided Random. 100, 300, 500 lượt, cố định `c = 1.4`. | 300 |
| TN04 | MCTS Random Rollout và Heuristic Rollout lần lượt đấu MiniMax, cùng `c = 1.4` và 300 lượt. | 200 |

Mỗi cấu hình có **100 ván** gồm **50 cặp hoán đổi bên đi trước** trên bàn trống. Dùng seed cơ sở `42` để tạo danh sách 50 seed chung. Mỗi thuật toán có RNG riêng theo `random.Random(f"{pair_seed}:{algorithm}")`. Chạy tuần tự, không giới hạn thời gian, không dùng GUI. Thời gian chọn nước đo bằng `perf_counter()`, quy đổi sang ms. Trung bình của mỗi bên là tổng thời gian chia cho số nước bên đó đã đánh. Bộ chạy kiểm tra tính hợp lệ của nước đi và phát lại để xác nhận kết quả.

### TN01 và TN04

```powershell
& $python -X utf8 -m experiments TN01 --results results_original_repro
& $python -X utf8 -m experiments TN04 --results results_original_repro
```

Dùng cùng thư mục để tái sử dụng cặp MiniMax–MCTS Random Rollout mặc định. Lặp lại cùng lệnh và thư mục để tiếp tục từ checkpoint. Để tái lập **đợt 900 ván ban đầu** vào thư mục riêng, dùng `& $python -X utf8 -m experiments all --results results_original_repro`. TN02 và TN03 của đợt này đấu MiniMax. Để tái lập hai bảng với Guided Random, dùng đoạn bên dưới.

### TN02 và TN03 với Guided Random

Bộ chạy `-m experiments` chưa có tùy chọn chọn đối thủ. Dán khối PowerShell sau tại thư mục gốc để dùng hàm Guided Random có sẵn với bộ chạy hiện tại. Khối này xuất vào `results_v2_repro/` và lưu SQLite trong `results_v2_repro_checkpoint/`.

```powershell
$guidedExperiments = @'
import sys
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from agents.random_agent import choose_guided_move
from experiments import __main__ as driver, output, runner
from experiments.plan import Agent, MCTS, PAIRS, Matchup
from game.board import X, O

guided = Agent("guided_random")
baseline = Matchup("guided_random_mcts_base", guided, MCTS)
suites = {
    "TN02": tuple(baseline if c == MCTS.c else
                 Matchup(f"guided_random_mcts_c{c}", guided, replace(MCTS, c=c))
                 for c in (0.5, 1.0, 1.4, 2.0)),
    "TN03": tuple(baseline if n == MCTS.iterations else
                 Matchup(f"guided_random_mcts_i{n}", guided, replace(MCTS, iterations=n))
                 for n in (100, 300, 500)),
}

def matchups_for(names):
    return tuple(dict.fromkeys(match for name in names for match in suites[name]))

env = driver.environment_info(PAIRS)
env["experiments"] = {name: [match.id for match in matches] for name, matches in suites.items()}
env["matchups"] = [asdict(match) for match in matchups_for(suites)]

def guided_schedule(pairs, names):
    for match in matchups_for(names):
        for pair, seed in enumerate(env["pair_seeds"][:pairs], 1):
            for side in (X, O):
                yield match, pair, seed, side

original_choose = runner.choose_move
def choose_move(board, side, agent, rng):
    if agent != guided:
        return original_choose(board, side, agent, rng)
    start = perf_counter()
    move = choose_guided_move(board, side, rng)
    return move, perf_counter() - start, {}

selection = sys.argv[1].upper()
if selection not in (*suites, "ALL"):
    raise SystemExit("Use TN02, TN03 or ALL")
names = tuple(suites) if selection == "ALL" else (selection,)
destination = Path("results_v2_repro").resolve()
destination.mkdir(exist_ok=True)
checkpoint_dir = destination.with_name(destination.name + "_checkpoint")

with (patch.object(runner, "choose_move", choose_move),
      patch.object(output, "SUITES", suites),
      patch.multiple(driver, SUITES=suites, schedule=guided_schedule,
                     unique_matchups=matchups_for, environment_info=lambda pairs: env,
                     checkpoint=lambda directory, metadata: output.checkpoint(checkpoint_dir, metadata))):
    driver.run(destination, PAIRS, names)
'@

# Chạy từng thực nghiệm. Cùng thư mục nên cấu hình trùng chỉ chạy một lần.
$guidedExperiments | & $python -X utf8 - TN02
$guidedExperiments | & $python -X utf8 - TN03

# Hoặc chạy cả hai bằng một lệnh, tổng cộng 600 ván.
# $guidedExperiments | & $python -X utf8 - ALL
```

## Dữ liệu kết quả

- [`results/`](results/) lưu đợt 900 ván ban đầu, gồm bốn sheet TN01–TN04. TN02 và TN03 ở đây dùng MiniMax.
- [`results_v2/`](results_v2/) lưu 600 ván chính thức với Guided Random cho TN02–TN03, gồm sáu cấu hình duy nhất. Cấu hình `c = 1.4`, 300 lượt được dùng chung cho hai sheet.

| Tệp | Nội dung |
| --- | --- |
| `environment.json` | CPU, RAM, hệ điều hành, phiên bản Python, mã băm các tệp nguồn liên quan, cấu hình và danh sách seed. |
| `raw_games.csv` | Một dòng mỗi ván, có `matchup_id`, `game_id`, seed, bên đi trước, kết quả và lịch sử tọa độ. `result_a` tính theo bên A. |
| `raw_moves.csv` | Một dòng mỗi nước, nối với bảng ván qua `game_id`. Có lượt, quân, thuật toán, tọa độ, `elapsed_ms`, số nút MiniMax hoặc số lượt mô phỏng và lượt thăm của nước MCTS. |
| `summary.xlsx` | Cấu hình, số và tỷ lệ thắng–hòa–thua cùng thời gian A/B trung bình theo ms/nước. TN01 tính theo thuật toán A. TN02–TN04 tính theo góc nhìn MCTS. |
| `checkpoint.sqlite3` | Tệp cục bộ do bộ chạy tạo để lưu từng ván, tiếp tục và xuất lại dữ liệu. Git bỏ qua checkpoint. Các thư mục kết quả trên GitHub chứa bốn tệp xuất. |

## Kiểm thử

```powershell
& $python -m unittest discover -s tests -v
```

Cài Pillow để các bài kiểm thử GUI được chạy.
