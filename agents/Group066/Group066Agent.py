# Engine calls this class. Search/rollout live in the other files.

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
        # colour might have changed if the opponent swapped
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
        # just in case search returns something illegal
        if 0 <= cell < state.n and state.cells[cell] == EMPTY:
            x, y = state.cell_to_xy(cell)
            return Move(x, y)
        fallback = choice(state.legal_moves())
        x, y = state.cell_to_xy(fallback)
        return Move(x, y)
