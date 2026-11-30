"""Cấu hình và giá trị mặc định của các thuật toán."""


RANDOM, MINIMAX, MCTS = "Random", "MiniMax + Alpha-Beta", "MCTS + UCT"
ALGORITHMS = (RANDOM, MINIMAX, MCTS)
MAX_DEPTH = 6
DEFAULT_DEPTH = 6
DEFAULT_LIMIT = 8
ITERATIONS = (100, 300, 500)
EXPLORATIONS = (0.5, 1.0, 1.4, 2.0)
