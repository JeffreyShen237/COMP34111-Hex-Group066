"""Move clock for the 5-minute engine limit (A: Xinhao Shen).

The engine times wall-clock spent inside make_move, totalled over the game.
It does not tell us remaining time, so we track it here.

Marked games: 300 s per player. We keep a safety margin because the
marking machine can be slower than a laptop.
"""

from time import perf_counter

# Engine limit is 300 s. Leave unused time so we never TIMEOUT.
TOTAL_BUDGET_S = 280.0
MIN_MOVE_S = 0.02
MAX_SHARE = 0.12


class TimeManager:
    """Per-game chess clock. One instance per agent."""

    def __init__(self, total_seconds: float = TOTAL_BUDGET_S):
        self.total = total_seconds
        self.used = 0.0
        self._move_start = 0.0
        self._deadline = 0.0

    def remaining(self) -> float:
        return self.total - self.used

    def begin_move(self, empty_count: int) -> float:
        """Start a move. Returns the seconds allocated to this call."""
        self._move_start = perf_counter()
        alloc = self._allocate(empty_count)
        self._deadline = self._move_start + alloc
        return alloc

    def should_stop(self) -> bool:
        """True when this move's budget is used. Poll this inside MCTS."""
        return perf_counter() >= self._deadline

    def remaining_this_move(self) -> float:
        return self._deadline - perf_counter()

    def end_move(self) -> float:
        elapsed = perf_counter() - self._move_start
        self.used += elapsed
        return elapsed

    def _allocate(self, empty_count: int) -> float:
        remaining = self.remaining()
        if remaining <= MIN_MOVE_S:
            return max(0.0, remaining)
        # Games often end before the board is full; empty//2 is a
        # conservative overestimate of our remaining moves, so we
        # spend less per move early and keep a reserve.
        expected_moves = max(1, empty_count // 2)
        share = remaining / expected_moves
        if expected_moves > 5:
            share = min(share, remaining * MAX_SHARE)
        return max(MIN_MOVE_S, min(share, remaining - 0.01))
