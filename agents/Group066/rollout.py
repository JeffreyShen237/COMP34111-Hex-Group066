from random import choice, randint, seed

from agents.Group066.hex_board import BLUE, EMPTY, RED, HexBoard, opponent

DX = [-1, -1, 0, 1, 1, 0]
DY = [0, 1, 1, 0, -1, -1]

EDGE = -1
OUT = -2

TABLES = {}


def bridge_table(size, colour, edges=True):
    key = (size, colour, edges)
    if key in TABLES:
        return TABLES[key]
    table = []
    for cell in range(size * size):
        x = cell // size
        y = cell % size
        ring = []
        for d in range(6):
            nx = x + DX[d]
            ny = y + DY[d]
            if 0 <= nx < size and 0 <= ny < size:
                ring.append(nx * size + ny)
            elif colour == RED and (nx < 0 or nx >= size):
                ring.append(EDGE)
            elif colour == BLUE and 0 <= nx < size:
                ring.append(EDGE)
            else:
                ring.append(OUT)
        pats = []
        for i in range(6):
            a = ring[i]
            m = ring[(i + 1) % 6]
            b = ring[(i + 2) % 6]
            if m < 0 or a == OUT or b == OUT:
                continue
            if not edges and (a == EDGE or b == EDGE):
                continue
            pats.append((a, m, b))
        table.append(pats)
    TABLES[key] = table
    return table


def bridge_moves(board, last, colour, edges=True):
    if last is None or last < 0 or last >= board.n:
        return []
    cells = board.cells
    if cells[last] != opponent(colour):
        return []
    moves = []
    for a, m, b in bridge_table(board.size, colour, edges)[last]:
        if cells[m] != EMPTY:
            continue
        if a != EDGE and cells[a] != colour:
            continue
        if b != EDGE and cells[b] != colour:
            continue
        moves.append(m)
    return moves


def save_bridge(board, last, colour, edges=True):
    moves = bridge_moves(board, last, colour, edges)
    if len(moves) == 0:
        return None
    return choice(moves)


class Rollout:
    def simulate(self, board: HexBoard, to_play: int) -> int:
        colour = to_play
        winner = board.winner()
        while winner is None and board.empty_count:
            board.play(choice(board.empties), colour)
            winner = board.winner()
            colour = opponent(colour)
        if winner is None:
            return EMPTY
        return winner


def make_board(size, stones):
    board = HexBoard(size)
    for x, y, colour in stones:
        board.play(board.xy_to_cell(x, y), colour)
    return board


def to_xy(board, cells):
    result = []
    for c in cells:
        result.append(board.cell_to_xy(c))
    result.sort()
    return result


def slow_bridge_moves(board, last, colour):
    size = board.size
    cells = board.cells
    if cells[last] != opponent(colour):
        return []
    ends = []
    for c in range(board.n):
        if cells[c] == colour:
            ends.append((board.neighbours[c], c))
    side1 = []
    side2 = []
    for c in range(board.n):
        if colour == RED:
            line = c // size
        else:
            line = c % size
        if line == 0:
            side1.append(c)
        if line == size - 1:
            side2.append(c)
    ends.append((side1, EDGE))
    ends.append((side2, EDGE))
    found = []
    for i in range(len(ends)):
        for j in range(i + 1, len(ends)):
            near_a, a = ends[i]
            near_b, b = ends[j]
            if a == EDGE and b == EDGE:
                continue
            if a in near_b or b in near_a:
                continue
            common = []
            for c in near_a:
                if c in near_b:
                    common.append(c)
            if len(common) == 2 and last in common:
                if common[0] == last:
                    m = common[1]
                else:
                    m = common[0]
                if cells[m] == EMPTY and m not in found:
                    found.append(m)
    found.sort()
    return found


def check(name, got, expected):
    assert got == expected, name
    print("  ok  " + name + ": " + str(got))


if __name__ == "__main__":
    seed(66)
    print("Savebridge cases (11x11, (x, y) = (row, column)):")

    b = make_board(11, [(4, 4, RED), (5, 5, RED), (4, 5, BLUE)])
    check("Blue takes (4,5), Red replies", to_xy(b, bridge_moves(b, b.xy_to_cell(4, 5), RED)), [(5, 4)])
    b = make_board(11, [(4, 4, RED), (5, 5, RED), (5, 4, BLUE)])
    check("Blue takes (5,4), Red replies", to_xy(b, bridge_moves(b, b.xy_to_cell(5, 4), RED)), [(4, 5)])

    b = make_board(11, [(4, 4, BLUE), (5, 5, BLUE), (4, 5, RED)])
    check("Red takes (4,5), Blue replies", to_xy(b, bridge_moves(b, b.xy_to_cell(4, 5), BLUE)), [(5, 4)])

    b = make_board(11, [(4, 4, RED), (5, 5, RED), (0, 0, BLUE)])
    check("both carrier cells empty", bridge_moves(b, b.xy_to_cell(0, 0), RED), [])

    b = make_board(11, [(4, 4, RED), (5, 5, RED), (4, 5, BLUE), (5, 4, RED)])
    check("bridge already repaired", bridge_moves(b, b.xy_to_cell(4, 5), RED), [])

    b = make_board(11, [(1, 5, RED), (0, 5, BLUE)])
    check("Red (1,5) to top, Blue takes (0,5)", to_xy(b, bridge_moves(b, b.xy_to_cell(0, 5), RED)), [(0, 6)])
    b = make_board(11, [(9, 5, RED), (10, 4, BLUE)])
    check("Red (9,5) to bottom, Blue takes (10,4)", to_xy(b, bridge_moves(b, b.xy_to_cell(10, 4), RED)), [(10, 5)])
    b = make_board(11, [(5, 1, BLUE), (5, 0, RED)])
    check("Blue (5,1) to left, Red takes (5,0)", to_xy(b, bridge_moves(b, b.xy_to_cell(5, 0), BLUE)), [(6, 0)])

    b = make_board(11, [(5, 1, RED), (5, 0, BLUE)])
    check("Red (5,1) next to Blue's left side", bridge_moves(b, b.xy_to_cell(5, 0), RED), [])

    b = make_board(11, [(1, 0, RED), (0, 0, BLUE)])
    check("corner: Red (1,0) to top", to_xy(b, bridge_moves(b, b.xy_to_cell(0, 0), RED)), [(0, 1)])
    b = make_board(11, [(0, 1, BLUE), (0, 0, RED)])
    check("corner: Blue (0,1) to left", to_xy(b, bridge_moves(b, b.xy_to_cell(0, 0), BLUE)), [(1, 0)])

    b = make_board(11, [(1, 5, RED), (0, 5, BLUE)])
    check("edges=False ignores side bridges", bridge_moves(b, b.xy_to_cell(0, 5), RED, False), [])

    b = make_board(11, [(4, 4, RED), (5, 5, RED), (3, 6, RED), (4, 5, BLUE)])
    p = b.xy_to_cell(4, 5)
    check("three bridges attacked at once", to_xy(b, bridge_moves(b, p, RED)), [(3, 5), (4, 6), (5, 4)])
    picked = []
    for k in range(300):
        xy = b.cell_to_xy(save_bridge(b, p, RED))
        if xy not in picked:
            picked.append(xy)
    picked.sort()
    check("save_bridge picks any of them", picked, [(3, 5), (4, 6), (5, 4)])

    check("no last move", save_bridge(b, None, RED), None)
    check("last move is our own stone", save_bridge(b, b.xy_to_cell(4, 4), RED), None)

    count = 0
    for size in [3, 5, 7, 11]:
        for k in range(300):
            board = HexBoard(size)
            colour = RED
            for t in range(randint(1, size * size - 1)):
                board.play(choice(board.empties), colour)
                colour = opponent(colour)
            stones = []
            for c in range(board.n):
                if board.cells[c] != EMPTY:
                    stones.append(c)
            last = choice(stones)
            for who in [RED, BLUE]:
                fast = bridge_moves(board, last, who)
                fast.sort()
                assert fast == slow_bridge_moves(board, last, who)
                for m in fast:
                    assert board.cells[m] == EMPTY
                count += 1
    print("  ok  " + str(count) + " random positions match the brute-force check")

    print("rollout savebridge self-check ok")
