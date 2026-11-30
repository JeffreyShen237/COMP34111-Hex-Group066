"""Rollout / simulation policy (C: Ruizhe Li).

B's MCTS will call `simulate` once per playout. Replace the body of
`simulate` with heuristic rollouts when they are ready; keep the
signature unchanged.

The placeholder plays uniformly at random to the end so B can wire
MCTS before heuristics exist. It mutates `board` — the caller must
pass a copy.
"""

from random import choice

from agents.Group066.hex_board import BLUE, EMPTY, RED, HexBoard, opponent


class Rollout:
    """Default policy used at MCTS leaves."""

    def simulate(self, board: HexBoard, to_play: int) -> int:
        """Play random legal moves until a win. Return RED or BLUE.

        Mutates `board`. `to_play` is RED or BLUE.
        """
        colour = to_play
        winner = board.winner()
        while winner is None and board.empty_count:
            board.play(choice(board.empties), colour)
            winner = board.winner()
            colour = opponent(colour)
        if winner is None:
            # Full board with no connection should not happen in Hex.
            return EMPTY
        return winner
