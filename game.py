"""Game state shared by the Flask routes and the browser worker."""

from __future__ import annotations

import math
import uuid
from typing import Any

from board import AI, HUMAN, Board
from heuristic import evaluate_board
from minimax import MinimaxAgent
from tree_printer import count_tree_stats, print_tree


class GameError(ValueError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def serialize(state: dict[str, Any]) -> dict[str, Any]:
    board: Board = state["board"]
    human_fours, ai_fours = board.get_scores()
    winner = None
    if board.is_full():
        if human_fours > ai_fours:
            winner = "human"
        elif ai_fours > human_fours:
            winner = "ai"
        else:
            winner = "draw"

    last_move = state.get("last_move")
    return {
        "id": state["id"],
        "board": [
            ["human" if cell == HUMAN else "ai" if cell == AI else None for cell in row]
            for row in board.grid
        ],
        "pieces": board.pieces_count,
        "scores": {"human": human_fours, "ai": ai_fours},
        "heuristic": evaluate_board(board),
        "turn": "over" if board.is_full() else ("human" if state["turn"] == HUMAN else "ai"),
        "winner": winner,
        "humanColor": state["human_color"],
        "aiColor": "yellow" if state["human_color"] == "red" else "red",
        "depth": state["depth"],
        "lastMove": last_move,
        "decision": state.get("decision"),
    }


def _tree_number(value: float | None) -> float | str | None:
    if value is None:
        return None
    if math.isinf(value):
        return "+inf" if value > 0 else "-inf"
    return value


def _serialize_tree(node: Any, node_id: str = "root") -> dict[str, Any]:
    """Return an interactive tree model; callers expand it visually in Angular."""
    return {
        "id": node_id,
        "moveCol": node.move_col,
        "depth": node.depth,
        "isMax": node.is_max,
        "value": _tree_number(node.value),
        "heuristic": _tree_number(node.heuristic_val),
        "alpha": _tree_number(node.alpha),
        "beta": _tree_number(node.beta),
        "prunedColumns": node.pruned_children,
        "children": [
            _serialize_tree(child, f"{node_id}.{index}")
            for index, child in enumerate(node.children)
        ],
    }


def _run_ai_turn(state: dict[str, Any], verbose: bool) -> None:
    if state["board"].is_full():
        return

    agent = MinimaxAgent(max_depth=state["depth"])
    best_col, root, stats = agent.choose_move(state["board"])
    tree_stats = count_tree_stats(root)

    if verbose:
        print(
            f"\nAI turn | K={state['depth']} | column={best_col} | "
            f"score={stats['best_score']} | nodes={stats['nodes_expanded']} | "
            f"leaves={tree_stats['leaf_nodes']} | pruned={tree_stats['pruned_branches']} | "
            f"time={stats['time_sec']:.5f}s"
        )
        print_tree(root, best_col=best_col)

    row = state["board"].drop_disc(best_col, AI)
    state["last_move"] = {"row": row, "col": best_col, "player": "ai"}
    state["turn"] = HUMAN
    state["decision"] = {
        "bestCol": best_col,
        "score": stats["best_score"],
        "nodes": stats["nodes_expanded"],
        "leaves": tree_stats["leaf_nodes"],
        "pruned": tree_stats["pruned_branches"],
        "cutoffs": tree_stats["cutoff_events"],
        "seconds": stats["time_sec"],
        "candidates": [
            {
                "col": child.move_col,
                "score": child.value,
                "pruned": len(child.pruned_children),
                "examined": len(child.children),
            }
            for child in root.children
        ],
    }
    state["tree_root"] = root
    if state["board"].is_full():
        state["turn"] = HUMAN


def new_game(body: dict[str, Any], *, verbose: bool = False) -> dict[str, Any]:
    try:
        depth = int(body.get("depth", 3))
    except (TypeError, ValueError):
        raise GameError("Search depth must be an integer from 1 to 6.", 400)
    if not 1 <= depth <= 6:
        raise GameError("Search depth must be from 1 to 6.", 400)

    human_color = str(body.get("humanColor", "red")).lower()
    if human_color not in ("red", "yellow"):
        raise GameError("Choose red or yellow for your color.", 400)

    first = str(body.get("firstPlayer", "human")).lower()
    if first not in ("human", "ai"):
        raise GameError("Choose human or ai to play first.", 400)

    game_id = uuid.uuid4().hex
    state: dict[str, Any] = {
        "id": game_id,
        "board": Board(),
        "depth": depth,
        "human_color": human_color,
        "turn": HUMAN if first == "human" else AI,
        "last_move": None,
        "decision": None,
        "tree_root": None,
    }
    if state["turn"] == AI:
        _run_ai_turn(state, verbose)
    return state


def game_tree(state: dict[str, Any]) -> dict[str, Any]:
    root = state.get("tree_root")
    return {"tree": _serialize_tree(root) if root is not None else None}


def move(state: dict[str, Any], body: dict[str, Any], *, verbose: bool = False) -> None:
    if state["board"].is_full():
        raise GameError("This game is already over.", 409)
    if state["turn"] != HUMAN:
        raise GameError("Wait for the AI to finish its turn.", 409)

    try:
        col = int(body["col"])
    except (KeyError, TypeError, ValueError):
        raise GameError("Choose a valid column.", 400)
    if not state["board"].is_valid_column(col):
        raise GameError("That column is full or outside the board.", 400)

    row = state["board"].drop_disc(col, HUMAN)
    state["last_move"] = {"row": row, "col": col, "player": "human"}
    if not state["board"].is_full():
        state["decision"] = None
        state["tree_root"] = None
        state["turn"] = AI
        _run_ai_turn(state, verbose)
