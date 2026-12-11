"""Engine-facing Hex agent for Group066 (A: Xinhao Shen).

This class is the only file the game engine imports. It:
  1. stores the current colour (updated by the engine after a swap)
  2. converts the engine Board into HexBoard
  3. starts/stops the move clock
  4. asks Search for a cell (or a swap on turn 2)
  5. returns a legal Move

B and C should not change this file unless the shared interface changes.
"""

from random import choice

from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group066.hex_board import EMPTY, HexBoard, from_engine_colour
from agents.Group066.rollout import Rollout
from agents.Group066.search import Search
from agents.Group066.time_manager import TimeManager


class Group066Agent(AgentBase):
    def __init__(self, colour: Colour):
        super().__init__(colour)
        self.clock = TimeManager()
        self.search = Search(Rollout())

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        """Called by the engine on every turn we must play.

        After an opponent swap, `opp_move` is Move(-1, -1) and
        `self.colour` has already been changed to the new colour.
        Always read `self.colour` here; do not cache the constructor
        argument.
        """
        state = HexBoard.from_engine(board)
        self.clock.begin_move(state.empty_count)
        try:
            if turn == 2 and self.search.should_swap(state, opp_move, self.clock):
                return Move(-1, -1)

            colour = from_engine_colour(self.colour)
            cell = self.search.choose_move(state, colour, self.clock)
            return self._safe_move(state, cell)
        finally:
            self.clock.end_move()

    def _safe_move(self, state: HexBoard, cell: int) -> Move:
        """Reject an out-of-range or occupied cell from search."""
        if 0 <= cell < state.n and state.cells[cell] == EMPTY:
            x, y = state.cell_to_xy(cell)
            return Move(x, y)
        fallback = choice(state.legal_moves())
        x, y = state.cell_to_xy(fallback)
        return Move(x, y)
