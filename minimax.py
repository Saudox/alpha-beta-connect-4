from __future__ import annotations
import time

from board import Board, AI, HUMAN
from heuristic import evaluate_board
from tree_node import TreeNode


class MinimaxAgent:
    """Connect 4 AI agent using depth-limited Minimax with Alpha-Beta pruning."""

    def __init__(self, max_depth: int) -> None:
        if max_depth < 1:
            raise ValueError("Search depth K must be at least 1.")
        self.max_depth = max_depth
        self.nodes_expanded = 0

    def choose_move(self, board: Board) -> tuple[int, TreeNode, dict]:
        """Run Alpha-Beta search from the current board state.

        Returns:
            best_col: Column chosen for the AI's move.
            root: Root TreeNode of the full explored search tree.
            stats: Dict containing best_score, nodes_expanded, and time_sec.
        """
        self.nodes_expanded = 0
        start_time = time.perf_counter()

        root = TreeNode(move_col=None, depth=0, is_max=True)
        best_score, best_col = self._alpha_beta(
            board=board,
            depth=0,
            alpha=float("-inf"),
            beta=float("inf"),
            is_max=True,
            node=root,
        )

        elapsed = time.perf_counter() - start_time
        stats = {
            "best_score": best_score,
            "nodes_expanded": self.nodes_expanded,
            "time_sec": elapsed,
        }
        return best_col, root, stats

    def _alpha_beta(
        self,
        board: Board,
        depth: int,
        alpha: float,
        beta: float,
        is_max: bool,
        node: TreeNode,
    ) -> tuple[float, int | None]:
        self.nodes_expanded += 1

        # base case: depth limit K or board is full
        if depth == self.max_depth or board.is_full():
            score = evaluate_board(board)
            node.heuristic_val = score
            node.value = score
            node.alpha = alpha
            node.beta = beta
            return score, None

        valid_cols = board.get_valid_columns()

        if is_max:
            best_val = float("-inf")
            best_col = valid_cols[0]

            for i, col in enumerate(valid_cols):
                child = TreeNode(move_col=col, depth=depth + 1, is_max=False)
                node.children.append(child)

                board.drop_disc(col, AI)
                child_val, _ = self._alpha_beta(
                    board, depth + 1, alpha, beta, False, child
                )
                board.undo_disc(col)

                if child_val > best_val:
                    best_val = child_val
                    best_col = col

                if best_val > alpha:
                    alpha = best_val

                # beta cutoff: MIN parent already has a better (lower) option
                if alpha >= beta:
                    node.pruned_children = valid_cols[i + 1 :]
                    break

            node.value = best_val
            node.alpha = alpha
            node.beta = beta
            return best_val, best_col

        else:
            best_val = float("inf")
            best_col = valid_cols[0]

            for i, col in enumerate(valid_cols):
                child = TreeNode(move_col=col, depth=depth + 1, is_max=True)
                node.children.append(child)

                board.drop_disc(col, HUMAN)
                child_val, _ = self._alpha_beta(
                    board, depth + 1, alpha, beta, True, child
                )
                board.undo_disc(col)

                if child_val < best_val:
                    best_val = child_val
                    best_col = col

                if best_val < beta:
                    beta = best_val

                # alpha cutoff: MAX parent already has a better (higher) option
                if alpha >= beta:
                    node.pruned_children = valid_cols[i + 1 :]
                    break

            node.value = best_val
            node.alpha = alpha
            node.beta = beta
            return best_val, best_col