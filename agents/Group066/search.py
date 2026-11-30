"""MCTS search entry (B: Wenyuan Chen).

The agent calls `choose_move` every turn and `should_swap` on turn 2.
Replace `choose_move` with UCT/MCTS. Use `self.rollout.simulate` at
leaves and `clock.should_stop()` as the iteration limit.

Until MCTS is plugged in, this file returns a random legal cell so
the agent still plays legal games.
"""

from random import choice

from src.Move import Move

from agents.Group066.hex_board import HexBoard
from agents.Group066.rollout import Rollout
from agents.Group066.time_manager import TimeManager


class Search:
    def __init__(self, rollout: Rollout):
        self.rollout = rollout

    def should_swap(
        self,
        board: HexBoard,
        opp_move: Move | None,
        clock: TimeManager,
    ) -> bool:
        """Pie rule, turn 2 only. Return True to play Move(-1, -1).

        Placeholder: never swap. Later this can use an opening table
        or a short MCTS evaluation of the first stone.
        """
        return False

    def choose_move(
        self,
        board: HexBoard,
        colour: int,
        clock: TimeManager,
    ) -> int:
        """Return a legal cell index for `colour`.

        Placeholder: uniform random empty cell.
        B: run MCTS here until `clock.should_stop()`, then return the
        child with the most visits (or best win rate).
        """
        moves = board.legal_moves()
        if not moves:
            raise RuntimeError("choose_move called with no legal moves")
        # Touch the clock so the interface is exercised before MCTS exists.
        if clock.should_stop():
            return moves[0]
        return choice(moves)
