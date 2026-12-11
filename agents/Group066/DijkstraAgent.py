import heapq
import random
from src.AgentBase import AgentBase
from src.Colour import Colour
from src.Move import Move

EMPTY = 0
RED = 1
BLUE = 2
INF = 10 ** 6

DIRS = ((-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0))


class DijkstraAgent(AgentBase):
    """Positional Hex agent using Dijkstra shortest-path distances from both sides."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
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

    def _dijkstra_side(self, size, cells, player, from_first_edge):
        """Compute minimum empty cells needed to connect every cell to one target edge."""
        n = size * size
        opp = BLUE if player == RED else RED
        neighbors = self._get_neighbors(size)
        dist = [INF] * n
        pq = []

        if player == RED:
            row = 0 if from_first_edge else size - 1
            for y in range(size):
                idx = row * size + y
                if cells[idx] != opp:
                    cost = 0 if cells[idx] == player else 1
                    dist[idx] = cost
                    heapq.heappush(pq, (cost, idx))
        else:
            col = 0 if from_first_edge else size - 1
            for x in range(size):
                idx = x * size + col
                if cells[idx] != opp:
                    cost = 0 if cells[idx] == player else 1
                    dist[idx] = cost
                    heapq.heappush(pq, (cost, idx))

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v in neighbors[u]:
                val = cells[v]
                if val == opp:
                    continue
                nd = d if val == player else d + 1
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))

        return dist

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

        my_d1 = self._dijkstra_side(size, cells, me, True)
        my_d2 = self._dijkstra_side(size, cells, me, False)
        opp_d1 = self._dijkstra_side(size, cells, opp, True)
        opp_d2 = self._dijkstra_side(size, cells, opp, False)

        # Total shortest path passing through each empty cell i:
        # Since cell i is currently EMPTY, both d1[i] and d2[i] counted +1 for cell i itself.
        my_through = [my_d1[i] + my_d2[i] - 1 for i in range(n)]
        opp_through = [opp_d1[i] + opp_d2[i] - 1 for i in range(n)]

        best_my = min(my_through[i] for i in empties)
        best_opp = min(opp_through[i] for i in empties)

        # Immediate 1-ply win or urgent block
        for i in empties:
            if my_through[i] == 1:
                x, y = divmod(i, size)
                return Move(x, y)
        for i in empties:
            if opp_through[i] == 1:
                x, y = divmod(i, size)
                return Move(x, y)

        center = (size - 1) / 2.0
        best_score = -1e9
        best_cell = empties[0]

        for i in empties:
            # Lower through-distance means more critical bottleneck cell
            my_urg = 1.0 / (my_through[i] - best_my + 1.0)
            opp_urg = 1.0 / (opp_through[i] - best_opp + 1.0)

            x, y = divmod(i, size)
            center_bias = -0.02 * (abs(x - center) + abs(y - center))
            noise = random.uniform(-0.005, 0.005)

            score = 1.15 * my_urg + 1.10 * opp_urg + center_bias + noise
            if score > best_score:
                best_score = score
                best_cell = i

        x, y = divmod(best_cell, size)
        return Move(x, y)
