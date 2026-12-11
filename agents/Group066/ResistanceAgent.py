import random
from src.AgentBase import AgentBase
from src.Colour import Colour
from src.Move import Move

EMPTY = 0
RED = 1
BLUE = 2

DIRS = ((-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0))


class ResistanceAgent(AgentBase):
    """Circuit-resistance Hex evaluator inspired by Hexy (Kirchhoff network solver)."""

    def __init__(self, colour: Colour, sweeps: int = 28):
        super().__init__(colour)
        self.sweeps = sweeps
        self._neighbors_cache = {}

    def _get_neighbors(self, size):
        if size in self._neighbors_cache:
            return self._neighbors_cache[size]
        table = []
        for idx in range(size * size):
            x, y = divmod(idx, size)
            adj = []
            for dx, dy in DIRS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < size and 0 <= ny < size:
                    adj.append(nx * size + ny)
            table.append(tuple(adj))
        self._neighbors_cache[size] = tuple(table)
        return self._neighbors_cache[size]

    def _read_board(self, board):
        size = board.size
        n = size * size
        cells = [EMPTY] * n
        for x in range(size):
            row = board.tiles[x]
            base = x * size
            for y in range(size):
                c = row[y].colour
                if c == Colour.RED:
                    cells[base + y] = RED
                elif c == Colour.BLUE:
                    cells[base + y] = BLUE
        return size, cells

    def _should_swap(self, size, opp_move):
        if opp_move is None:
            return False
        x, y = opp_move.x, opp_move.y
        if 2 <= x <= size - 3 and 2 <= y <= size - 3:
            return True
        if (x == 1 and y == size - 2) or (x == size - 2 and y == 1):
            return True
        return False

    def _solve_potentials(self, size, cells, player):
        """Solve node voltages V in [0, 1] between source edge (1.0) and sink edge (0.0)."""
        n = size * size
        opp = BLUE if player == RED else RED
        neighbors = self._get_neighbors(size)

        # Conductance of each cell for `player`
        cond = [0.0] * n
        for i in range(n):
            val = cells[i]
            if val == player:
                cond[i] = 25.0
            elif val == EMPTY:
                cond[i] = 1.0
            else:
                cond[i] = 1e-5

        # Linear initialization along connection axis
        v = [0.5] * n
        for i in range(n):
            x, y = divmod(i, size)
            v[i] = 1.0 - (x / (size - 1)) if player == RED else 1.0 - (y / (size - 1))

        # Gauss-Seidel relaxation
        for _ in range(self.sweeps):
            for i in range(n):
                if cells[i] == opp:
                    continue
                x, y = divmod(i, size)
                ci = cond[i]
                num = 0.0
                den = 0.0

                if player == RED:
                    if x == 0:
                        num += ci * 1.0
                        den += ci
                    elif x == size - 1:
                        den += ci
                else:
                    if y == 0:
                        num += ci * 1.0
                        den += ci
                    elif y == size - 1:
                        den += ci

                for nb in neighbors[i]:
                    if cells[nb] == opp:
                        continue
                    c_edge = (2.0 * ci * cond[nb]) / (ci + cond[nb])
                    num += c_edge * v[nb]
                    den += c_edge

                if den > 0.0:
                    v[i] = num / den

        return v, cond

    def _cell_current_importance(self, size, cells, player):
        """Estimate current flow through every empty cell for `player`."""
        n = size * size
        opp = BLUE if player == RED else RED
        neighbors = self._get_neighbors(size)
        v, cond = self._solve_potentials(size, cells, player)
        importance = [0.0] * n

        for i in range(n):
            if cells[i] != EMPTY:
                continue
            x, y = divmod(i, size)
            ci = cond[i]
            flow = 0.0

            if player == RED:
                if x == 0:
                    flow += ci * abs(1.0 - v[i])
                elif x == size - 1:
                    flow += ci * abs(v[i])
            else:
                if y == 0:
                    flow += ci * abs(1.0 - v[i])
                elif y == size - 1:
                    flow += ci * abs(v[i])

            for nb in neighbors[i]:
                if cells[nb] == opp:
                    continue
                c_edge = (2.0 * ci * cond[nb]) / (ci + cond[nb])
                flow += c_edge * abs(v[i] - v[nb])

            importance[i] = flow

        return importance

    def make_move(self, turn: int, board, opp_move) -> Move:
        size, cells = self._read_board(board)
        n = size * size

        if turn == 2 and self._should_swap(size, opp_move):
            return Move(-1, -1)

        me = RED if self.colour == Colour.RED else BLUE
        opp = BLUE if me == RED else RED

        empties = [i for i in range(n) if cells[i] == EMPTY]
        if not empties:
            return Move(0, 0)
        if len(empties) == 1:
            x, y = divmod(empties[0], size)
            return Move(x, y)

        my_flow = self._cell_current_importance(size, cells, me)
        opp_flow = self._cell_current_importance(size, cells, opp)

        max_my = max(my_flow[i] for i in empties) or 1.0
        max_opp = max(opp_flow[i] for i in empties) or 1.0

        center = (size - 1) / 2.0
        best_score = -1e9
        best_cell = empties[0]

        for i in empties:
            x, y = divmod(i, size)
            center_bias = -0.015 * (abs(x - center) + abs(y - center))
            noise = random.uniform(-0.005, 0.005)
            score = (my_flow[i] / max_my) + 1.05 * (opp_flow[i] / max_opp) + center_bias + noise
            if score > best_score:
                best_score = score
                best_cell = i

        x, y = divmod(best_cell, size)
        return Move(x, y)
