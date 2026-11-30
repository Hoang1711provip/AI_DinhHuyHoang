# Cờ Caro AI 9 × 9

Trò chơi Cờ Caro trên bàn 9 × 9 với chế độ người đấu với máy và máy đấu với máy. Máy có các thuật toán Random, Random có ưu tiên, MiniMax + Alpha-Beta, MCTS + UCT và MCTS + UCT (Heuristic).

## Chạy chương trình

Cần Python 3 có Tkinter. Cài gói đồ họa rồi mở trò chơi tại thư mục dự án:

```powershell
py -m pip install -r requirements.txt
```

Sau đó:

```powershell
py main.py
```

Chơi trong terminal:

```powershell
py main.py --cli
```

X đi trước. Năm quân liên tiếp theo hàng, cột hoặc đường chéo là thắng. Bàn đầy mà chưa có người thắng thì hòa.

## Cấu hình và lịch sử

Các tùy chọn AI được áp dụng khi bắt đầu ván mới. Lịch sử ván đấu lưu vào `%LOCALAPPDATA%\CaroAI\caro_history.json` trên Windows, hoặc `~/.caro_ai/caro_history.json` khi không có `LOCALAPPDATA`. GUI và CLI dùng chung tệp này. Thống kê được tính từ các bản ghi lịch sử, không dùng bộ đếm riêng.

## Kiểm thử

```powershell
py -m unittest discover -s tests -v
```
