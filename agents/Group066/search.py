import math
import random

from agents.Group066.hex_board import EMPTY, opponent

class Node:
    def __init__(self, move = None, parent = None, player = None, remaining_moves=None):
        self.move = move
        self.parent = parent
        self.player = player
        self.children = []
        if remaining_moves is None:
            self.remaining_moves = []
        else:
            self.remaining_moves = remaining_moves
        self.wins = 0.0
        self.visits = 0

class Search:
    def __init__(self, rollout, c = 1):
        self.rollout = rollout
        self.c = c

    def should_swap(self, board, opp_move, clock):
        x = -1
        y = -1
        if opp_move is not None and 0 <= opp_move.x < board.size and 0 <= opp_move.y < board.size:
            x = opp_move.x
            y = opp_move.y
        else:
            for i in range(board.n):
                if board.cells[i] != EMPTY:
                    x, y = board.cell_to_xy(i)
                    break

        if x == -1 or y == -1:
            return False

        if 2 <= x <= board.size - 3 and 2 <= y <= board.size - 3:
            return True

        if (x == 1 and y == board.size - 2) or (x == board.size - 2 and y == 1):
            return True

        return False

    def select_child(self, node):
        best_score = -1.0
        best_child = node.children[0]
        log_parent = math.log(node.visits)

        for child in node.children:
            win_rate = child.wins / child.visits
            explore = self.c * math.sqrt(log_parent / child.visits)
            score = win_rate + explore
            if score > best_score:
                best_score = score
                best_child = child

        return best_child

    def choose_move(self, board, colour, clock):
        moves = board.legal_moves()
        if len(moves) == 0:
            raise RuntimeError("No legal moves")
        
        if len(moves) == 1:
            return moves[0]

        if board.empty_count == board.n and board.size >= 7:
            return board.xy_to_cell(4, 6)

        for m in moves:
            temp = board.copy()
            temp.play(m, colour)
            if temp.winner() == colour:
                return m

        opp = opponent(colour)
        for m in moves:
            temp = board.copy()
            temp.play(m, opp)
            if temp.winner() == opp:
                return m
        
        root_moves = moves[:]
        random.shuffle(root_moves)
        root = Node(move = None, parent = None, player = opp, remaining_moves = root_moves)

        iteration = 0
        while not clock.should_stop():
            node = root
            sim_board = board.copy()
            current_player = colour

            while len(node.remaining_moves) == 0 and len(node.children) > 0:
                node = self.select_child(node)
                sim_board.play(node.move, node.player)
                current_player = opponent(node.player)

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

            winner = sim_board.winner()
            if winner is None:
                winner = self.rollout.simulate(sim_board, current_player)

            while node is not None:
                node.visits += 1
                if node.player == winner:
                    node.wins += 1.0
                node = node.parent

            iteration += 1
            if iteration % 250 == 0 and root.visits >= 800 and len(root.children) >= 2:
                top1 = 0
                top2 = 0
                for child in root.children:
                    if child.visits > top1:
                        top2 = top1
                        top1 = child.visits
                    elif child.visits > top2:
                        top2 = child.visits

                if top1 >= 0.7 * root.visits and top1 >= 3 * top2:
                    break

        if len(root.children) == 0:
            return random.choice(moves)

        best_child = root.children[0]
        for child in root.children:
            if child.visits > best_child.visits:
                best_child = child

        return best_child.move