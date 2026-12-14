# Board used by search. src.Board is too slow to copy in MCTS.
# cells[x * size + y], 0 empty / 1 red / 2 blue
# red = top-bottom, blue = left-right
# union-find for wins; pick random empties with choice(board.empties)

from src.Board import Board
from src.Colour import Colour

EMPTY = 0
RED = 1
BLUE = 2

# same neighbour offsets as Tile.py
_I = (-1, -1, 0, 1, 1, 0)
_J = (0, 1, 1, 0, -1, -1)

_NEIGHBOUR_CACHE: dict[int, tuple[tuple[int, ...], ...]] = {}


def opponent(colour: int) -> int:
    return RED + BLUE - colour


def from_engine_colour(colour: Colour | None) -> int:
    if colour is Colour.RED:
        return RED
    if colour is Colour.BLUE:
        return BLUE
    return EMPTY


def to_engine_colour(colour: int) -> Colour:
    return Colour.RED if colour == RED else Colour.BLUE


def _neighbours_for(size: int) -> tuple[tuple[int, ...], ...]:
    cached = _NEIGHBOUR_CACHE.get(size)
    if cached is not None:
        return cached
    n = size * size
    table = []
    for cell in range(n):
        x, y = divmod(cell, size)
        adj = []
        for di, dj in zip(_I, _J):
            nx, ny = x + di, y + dj
            if 0 <= nx < size and 0 <= ny < size:
                adj.append(nx * size + ny)
        table.append(tuple(adj))
    cached = tuple(table)
    _NEIGHBOUR_CACHE[size] = cached
    return cached


class HexBoard:

    __slots__ = (
        "size",
        "n",
        "cells",
        "empty_count",
        "empties",
        "empty_at",
        "parent",
        "rank",
        "neighbours",
        "TOP",
        "BOTTOM",
        "LEFT",
        "RIGHT",
    )

    def __init__(self, size: int = 11):
        self.size = size
        self.n = size * size
        self.cells = [EMPTY] * self.n
        self.empty_count = self.n
        self.empties = list(range(self.n))
        self.empty_at = list(range(self.n))
        self.neighbours = _neighbours_for(size)
        self.TOP = self.n
        self.BOTTOM = self.n + 1
        self.LEFT = self.n + 2
        self.RIGHT = self.n + 3
        uf = self.n + 4
        self.parent = list(range(uf))
        self.rank = [0] * uf

    @classmethod
    def from_engine(cls, board: Board) -> "HexBoard":
        state = cls(board.size)
        tiles = board.tiles
        for x in range(board.size):
            row = tiles[x]
            for y in range(board.size):
                colour = from_engine_colour(row[y].colour)
                if colour != EMPTY:
                    state.play(x * board.size + y, colour)
        return state

    def copy(self) -> "HexBoard":
        other = HexBoard.__new__(HexBoard)
        other.size = self.size
        other.n = self.n
        other.cells = self.cells[:]
        other.empty_count = self.empty_count
        other.empties = self.empties[:]
        other.empty_at = self.empty_at[:]
        other.neighbours = self.neighbours
        other.TOP = self.TOP
        other.BOTTOM = self.BOTTOM
        other.LEFT = self.LEFT
        other.RIGHT = self.RIGHT
        other.parent = self.parent[:]
        other.rank = self.rank[:]
        return other

    def cell_to_xy(self, cell: int) -> tuple[int, int]:
        return divmod(cell, self.size)

    def xy_to_cell(self, x: int, y: int) -> int:
        return x * self.size + y

    def legal_moves(self) -> list[int]:
        return self.empties[:]

    def play(self, cell: int, colour: int) -> None:
        if self.cells[cell] != EMPTY:
            raise ValueError(f"cell {cell} is occupied")
        self.cells[cell] = colour
        self.empty_count -= 1
        last = self.empties[-1]
        idx = self.empty_at[cell]
        self.empties[idx] = last
        self.empty_at[last] = idx
        self.empties.pop()
        size = self.size
        x, y = divmod(cell, size)
        if colour == RED:
            if x == 0:
                self._union(cell, self.TOP)
            if x == size - 1:
                self._union(cell, self.BOTTOM)
        else:
            if y == 0:
                self._union(cell, self.LEFT)
            if y == size - 1:
                self._union(cell, self.RIGHT)
        cells = self.cells
        for nb in self.neighbours[cell]:
            if cells[nb] == colour:
                self._union(cell, nb)

    def winner(self) -> int | None:
        if self._find(self.TOP) == self._find(self.BOTTOM):
            return RED
        if self._find(self.LEFT) == self._find(self.RIGHT):
            return BLUE
        return None

    def _find(self, i: int) -> int:
        parent = self.parent
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def _union(self, a: int, b: int) -> None:
        ra, rb = self._find(a), self._find(b)
        if ra == rb:
            return
        rank = self.rank
        parent = self.parent
        if rank[ra] < rank[rb]:
            parent[ra] = rb
        elif rank[ra] > rank[rb]:
            parent[rb] = ra
        else:
            parent[rb] = ra
            rank[ra] += 1


if __name__ == "__main__":
    # sanity check: red column on 3x3
    red = HexBoard(3)
    for x in range(3):
        red.play(red.xy_to_cell(x, 0), RED)
    assert red.winner() == RED

    # blue row on 3x3
    blue = HexBoard(3)
    for y in range(3):
        blue.play(blue.xy_to_cell(1, y), BLUE)
    assert blue.winner() == BLUE

    empty = HexBoard(11)
    assert empty.winner() is None
    assert len(empty.legal_moves()) == 121
    print("hex_board self-check ok")
