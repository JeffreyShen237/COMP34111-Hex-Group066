# Engine times make_move but doesn't tell us what's left, so we track it.
# 300s limit — keep a bit spare in case the marking machine is slower.

from time import perf_counter

# 280s usable (timeout is 300s)
TOTAL_BUDGET_S = 280.0
MIN_MOVE_S = 0.02
MAX_SHARE = 0.12


class TimeManager:

    def __init__(self, total_seconds: float = TOTAL_BUDGET_S):
        self.total = total_seconds
        self.used = 0.0
        self._move_start = 0.0
        self._deadline = 0.0

    def remaining(self) -> float:
        return self.total - self.used

    def begin_move(self, empty_count: int) -> float:
        """seconds this move is allowed to use"""
        self._move_start = perf_counter()
        alloc = self._allocate(empty_count)
        self._deadline = self._move_start + alloc
        return alloc

    def should_stop(self) -> bool:
        """mcts should stop when this is true"""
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
        # slightly overestimate remaining moves so we don't blow the clock early
        expected_moves = max(1, empty_count // 2)
        share = remaining / expected_moves
        if expected_moves > 5:
            share = min(share, remaining * MAX_SHARE)
        return max(MIN_MOVE_S, min(share, remaining - 0.01))
