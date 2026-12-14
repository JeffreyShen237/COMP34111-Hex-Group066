import math
import random

from agents.Group066.hex_board import EMPTY, opponent, RED, BLUE

class Node:
    def __init__(self, move = None, parent = None, player = None, remaining_moves=None):
        self.move = move
        self.parent = parent
        self.player = player
        self.children = []
        self.remaining_moves = remaining_moves
        self.wins = 0.0
        self.visits = 0
        self.rave_wins = 0.0
        self.rave_visits = 0

class Search:
    def __init__(self, rollout, c = 0.3, rave_bias = 0.01, min_visits=1000, share=0.7, ratio=2.5, interval=500):
        self.rollout = rollout
        self.c = c

        self.rave_bias = rave_bias
        self.min_visits = min_visits
        self.share = share
        self.ratio = ratio
        self.interval = interval

        self.last_root = None
        self.last_cell = None
        self.last_colour = EMPTY
        self.last_move = None

    def should_swap(self, board, opp_move, clock):
        if opp_move is None:
            return False

        x = opp_move.x
        y = opp_move.y

        if 2 <= x <= board.size - 3 and 2 <= y <= board.size - 3:
            return True

        if (x == 1 and y == board.size - 2) or (x == board.size - 2 and y == 1):
            return True

        return False

    def select_child(self, node):
        best_score = -1.0
        best_child = node.children[0]
        log_parent = math.log(node.visits)

        rave_var = 4.0 * self.rave_bias * self.rave_bias

        for c in node.children:
            win_rate = c.wins / c.visits
            if c.rave_visits > 0:
                rave_rate = c.rave_wins / c.rave_visits
                beta = c.rave_visits / (c.visits + c.rave_visits + rave_var * c.visits * c.rave_visits)
                rave_value = (1.0 - beta) * win_rate + beta * rave_rate
            else:
                rave_value = win_rate

            explore = self.c * math.sqrt(log_parent / c.visits)
            score = rave_value + explore
            if score > best_score:
                best_score = score
                best_child = c

        return best_child

    def choose_move(self, board, colour, clock):
        moves = board.legal_moves()

        if len(moves) == 121:
            self.clear_cache()
            openings = (
                board.xy_to_cell(1, 8),
                board.xy_to_cell(2, 9),
                board.xy_to_cell(8, 1),
                board.xy_to_cell(9, 2),
            )
            return random.choice(openings)
        
        if len(moves) == 1:
            self.clear_cache()
            return moves[0]

        for m in moves:
            temp = board.copy()
            temp.play(m, colour)
            if temp.winner() == colour:
                self.clear_cache()
                return m

        opp = opponent(colour)

        for m in moves:
            temp = board.copy()
            temp.play(m, opp)
            if temp.winner() == opp:
                self.clear_cache()
                return m
        
        root = self.get_root(board, colour, opp, moves)
    
        iteration = 0
        while not clock.should_stop():
            node = root
            sim_board = board.copy()
            current_player = colour
            path = [root]

            while len(node.remaining_moves) == 0 and len(node.children) > 0:
                node = self.select_child(node)
                sim_board.play(node.move, node.player)
                current_player = opponent(node.player)
                path.append(node)

            if sim_board.winner() is None and len(node.remaining_moves) > 0:
                m = node.remaining_moves.pop()
                sim_board.play(m, current_player)
                next_moves = sim_board.legal_moves()
                random.shuffle(next_moves)
                child = Node(
                    move=m,
                    parent=node,
                    player=current_player,
                    remaining_moves=next_moves,
                )
                node.children.append(child)
                node = child
                current_player = opponent(current_player)
                path.append(node)

            cells_before = sim_board.cells[:]
            winner = sim_board.winner()
            if winner is None:
                winner = self.rollout.simulate(sim_board, current_player)

            red_moves = set()
            blue_moves = set()
            for i in range(board.n):
                if cells_before[i] == EMPTY:
                    if sim_board.cells[i] == RED:
                        red_moves.add(i)
                    elif sim_board.cells[i] == BLUE:
                        blue_moves.add(i)

            for i in range(len(path) - 1, -1, -1):
                current = path[i]
                current.visits += 1
                if current.player == winner:
                    current.wins += 1.0

                if len(current.children) > 0:
                    child_player = opponent(current.player)
                    if child_player == RED:
                        played_set = red_moves
                    else:
                        played_set = blue_moves

                    for c in current.children:
                        if c.move in played_set:
                            c.rave_visits += 1
                            if child_player == winner:
                                c.rave_wins += 1.0

                if current.move is not None:
                    if current.player == RED:
                        red_moves.add(current.move)
                    else:
                        blue_moves.add(current.move)

            iteration += 1
            if iteration % self.interval == 0 and root.visits >= self.min_visits and len(root.children) >= 2:
                top1 = 0
                top2 = 0
                for child in root.children:
                    if child.visits > top1:
                        top2 = top1
                        top1 = child.visits
                    elif child.visits > top2:
                        top2 = child.visits

                if top1 >= self.share * root.visits and top1 >= self.ratio * top2:
                    break

        best_child = root.children[0]
        for child in root.children:
            if child.visits > best_child.visits:
                best_child = child

        next_cells = board.cells[:]
        next_cells[best_child.move] = colour
        self.last_root = root
        self.last_cell = next_cells
        self.last_colour = colour
        self.last_move = best_child.move

        return best_child.move

    def clear_cache(self):
        self.last_root = None
        self.last_cell = None
        self.last_colour = EMPTY
        self.last_move = None

    def get_root(self, board, colour, opp, moves):
        if (
            self.last_root is not None
            and self.last_colour == colour
            and self.last_cell is not None
            and self.last_move is not None
        ):
            diff = []
            for i in range(board.n):
                if self.last_cell[i] != board.cells[i]:
                    diff.append(i)

            if len(diff) == 1 and board.cells[diff[0]] == opp:
                opp_cell = diff[0]
                my_node = None
                for child in self.last_root.children:
                    if child.move == self.last_move:
                        my_node = child
                        break

                if my_node is not None:
                    for grand_child in my_node.children:
                        if grand_child.move == opp_cell:
                            grand_child.parent = None
                            return grand_child

        root_moves = moves[:]
        random.shuffle(root_moves)
        return Node(move = None, parent = None, player = opp, remaining_moves = root_moves)