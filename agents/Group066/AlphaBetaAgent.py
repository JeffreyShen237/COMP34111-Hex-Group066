import heapq
import random
import time
from src.AgentBase import AgentBase
from src.Colour import Colour
from src.Move import Move

EMPTY = 0
RED = 1
BLUE = 2
INF = 10 ** 6

DIRS = ((-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0))


class AlphaBetaAgent(AgentBase):
    """Iterative-deepening Alpha-Beta search agent with Dijkstra shortest-path evaluation."""

    def __init__(self, colour: Colour, time_per_move: float = 0.35, max_depth: int = 3, beam_width: int = 14):
        super().__init__(colour)
        self.time_per_move = time_per_move
        self.max_depth = max_depth
        self.beam_width = beam_width
        self._neighbors_cache = {}
        self._deadline = 0.0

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

    def _dijkstra_side(self, size, cells, player, from_first):
        n = size * size
        opp = BLUE if player == RED else RED
        neighbors = self._get_neighbors(size)
        dist = [INF] * n
        pq = []

        if player == RED:
            row = 0 if from_first else size - 1
            for y in range(size):
                idx = row * size + y
                if cells[idx] != opp:
                    cost = 0 if cells[idx] == player else 1
                    dist[idx] = cost
                    heapq.heappush(pq, (cost, idx))
        else:
            col = 0 if from_first else size - 1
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

    def _shortest_path_len(self, size, cells, player):
        d1 = self._dijkstra_side(size, cells, player, True)
        if player == RED:
            base = (size - 1) * size
            return min(d1[base + y] for y in range(size))
        return min(d1[x * size + (size - 1)] for x in range(size))

    def _evaluate(self, size, cells, me):
        opp = BLUE if me == RED else RED
        my_dist = self._shortest_path_len(size, cells, me)
        if my_dist == 0:
            return 10000.0
        opp_dist = self._shortest_path_len(size, cells, opp)
        if opp_dist == 0:
            return -10000.0
        return (opp_dist - my_dist) * 10.0

    def _rank_candidates(self, size, cells, me):
        n = size * size
        opp = BLUE if me == RED else RED
        empties = [i for i in range(n) if cells[i] == EMPTY]
        if not empties:
            return []

        my_d1 = self._dijkstra_side(size, cells, me, True)
        my_d2 = self._dijkstra_side(size, cells, me, False)
        opp_d1 = self._dijkstra_side(size, cells, opp, True)
        opp_d2 = self._dijkstra_side(size, cells, opp, False)

        center = (size - 1) / 2.0
        scored = []
        for i in empties:
            my_through = my_d1[i] + my_d2[i] - 1
            opp_through = opp_d1[i] + opp_d2[i] - 1
            if my_through == 1:
                return [i]
            x, y = divmod(i, size)
            c_pen = 0.05 * (abs(x - center) + abs(y - center))
            scored.append((my_through + opp_through + c_pen, i))

        scored.sort()
        return [idx for _, idx in scored[: self.beam_width]]

    def _alphabeta(self, size, cells, depth, alpha, beta, maximizing, me, to_play):
        if time.perf_counter() >= self._deadline:
            return self._evaluate(size, cells, me)

        opp = BLUE if me == RED else RED
        my_dist = self._shortest_path_len(size, cells, me)
        if my_dist == 0:
            return 10000.0 + depth
        opp_dist = self._shortest_path_len(size, cells, opp)
        if opp_dist == 0:
            return -10000.0 - depth

        if depth == 0:
            return (opp_dist - my_dist) * 10.0

        candidates = self._rank_candidates(size, cells, to_play)
        if not candidates:
            return (opp_dist - my_dist) * 10.0

        next_player = BLUE if to_play == RED else RED

        if maximizing:
            best = -1e9
            for move in candidates:
                cells[move] = to_play
                val = self._alphabeta(size, cells, depth - 1, alpha, beta, False, me, next_player)
                cells[move] = EMPTY
                if val > best:
                    best = val
                if best > alpha:
                    alpha = best
                if beta <= alpha:
                    break
            return best
        else:
            best = 1e9
            for move in candidates:
                cells[move] = to_play
                val = self._alphabeta(size, cells, depth - 1, alpha, beta, True, me, next_player)
                cells[move] = EMPTY
                if val < best:
                    best = val
                if best < beta:
                    beta = best
                if beta <= alpha:
                    break
            return best

    def make_move(self, turn: int, board, opp_move) -> Move:
        size, cells = self._read_board(board)

        if turn == 2 and self._should_swap(size, opp_move):
            return Move(-1, -1)

        me = RED if self.colour == Colour.RED else BLUE
        opp = BLUE if me == RED else RED

        candidates = self._rank_candidates(size, cells, me)
        if not candidates:
            return Move(0, 0)
        if len(candidates) == 1:
            x, y = divmod(candidates[0], size)
            return Move(x, y)

        self._deadline = time.perf_counter() + self.time_per_move
        best_move = candidates[0]

        for depth in range(1, self.max_depth + 1):
            if time.perf_counter() >= self._deadline:
                break
            cur_best = best_move
            cur_score = -1e9
            alpha = -1e9
            beta = 1e9

            for move in candidates:
                if time.perf_counter() >= self._deadline:
                    break
                cells[move] = me
                score = self._alphabeta(size, cells, depth - 1, alpha, beta, False, me, opp)
                cells[move] = EMPTY
                if score > cur_score:
                    cur_score = score
                    cur_best = move
                if cur_score > alpha:
                    alpha = cur_score

            if time.perf_counter() < self._deadline or depth == 1:
                best_move = cur_best
            if cur_score >= 9000.0:
                break

        x, y = divmod(best_move, size)
        return Move(x, y)
