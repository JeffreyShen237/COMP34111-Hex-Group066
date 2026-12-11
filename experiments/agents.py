"""Experimental variants; not part of the submitted tournament agent."""
import math
import os
from random import choice
from agents.Group066.Group066Agent import Group066Agent
from agents.Group066.search import Search
from agents.Group066.rollout import Rollout
from agents.Group066.hex_board import EMPTY, opponent
from agents.Group066.time_manager import TimeManager

class RandomRollout:
    def simulate(self, board, to_play):
        winner = board.winner()
        while winner is None and board.empty_count:
            board.play(choice(board.empties), to_play)
            to_play = opponent(to_play)
            winner = board.winner()
        return EMPTY if winner is None else winner

class UCTSearch(Search):
    def select_child(self, node):
        return max(node.children, key=lambda child: child.wins / child.visits + self.c * math.sqrt(math.log(node.visits) / child.visits))

class Variant(Group066Agent):
    search_class = Search
    rollout_class = RandomRollout
    def __init__(self, colour):
        super().__init__(colour)
        self.clock = TimeManager(float(os.environ.get('HEX_EXPERIMENT_BUDGET', '280')))
        self.search = self.search_class(self.rollout_class(), c=float(os.environ.get('HEX_EXPERIMENT_C', '0.5')), rave_bias=float(os.environ.get('HEX_EXPERIMENT_RAVE', '0.02')))

class UCTRandom(Variant):
    search_class = UCTSearch

class RAVERandom(Variant):
    pass

class UCTCurrent(Variant):
    search_class = UCTSearch
    rollout_class = Rollout

class RAVECurrent(Variant):
    rollout_class = Rollout
