"""Flask API and production frontend host for the Angular Connect 4 UI."""

from __future__ import annotations

import uuid
import math
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory

from board import AI, HUMAN, ROWS, COLS, Board
from heuristic import evaluate_board
from minimax import MinimaxAgent
from tree_printer import count_tree_stats, print_tree


ROOT = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT / "frontend" / "dist" / "connect4" / "browser"
app = Flask(__name__)
games: dict[str, dict[str, Any]] = {}


def _serialize(state: dict[str, Any]) -> dict[str, Any]:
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


def _run_ai_turn(state: dict[str, Any]) -> None:
    if state["board"].is_full():
        return

    agent = MinimaxAgent(max_depth=state["depth"])
    best_col, root, stats = agent.choose_move(state["board"])
    tree_stats = count_tree_stats(root)

    # Preserve the assignment's readable per-turn console tree output.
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


def _error(message: str, status: int) -> tuple[Any, int]:
    return jsonify({"error": message}), status


@app.get("/api/health")
def health() -> Any:
    return jsonify({"ok": True, "rows": ROWS, "cols": COLS})


@app.post("/api/games")
def create_game() -> Any:
    body = request.get_json(silent=True) or {}
    try:
        depth = int(body.get("depth", 3))
    except (TypeError, ValueError):
        return _error("Search depth must be an integer from 1 to 6.", 400)
    if not 1 <= depth <= 6:
        return _error("Search depth must be from 1 to 6.", 400)

    human_color = str(body.get("humanColor", "red")).lower()
    if human_color not in ("red", "yellow"):
        return _error("Choose red or yellow for your color.", 400)

    first = str(body.get("firstPlayer", "human")).lower()
    if first not in ("human", "ai"):
        return _error("Choose human or ai to play first.", 400)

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
    games[game_id] = state
    if state["turn"] == AI:
        _run_ai_turn(state)
    return jsonify(_serialize(state)), 201


@app.get("/api/games/<game_id>")
def get_game(game_id: str) -> Any:
    state = games.get(game_id)
    if state is None:
        return _error("Game not found. Start a new game to continue.", 404)
    return jsonify(_serialize(state))


@app.get("/api/games/<game_id>/tree")
def get_game_tree(game_id: str) -> Any:
    state = games.get(game_id)
    if state is None:
        return _error("Game not found. Start a new game to continue.", 404)
    tree_root = state.get("tree_root")
    return jsonify({"tree": _serialize_tree(tree_root) if tree_root is not None else None})


@app.post("/api/games/<game_id>/moves")
def play_move(game_id: str) -> Any:
    state = games.get(game_id)
    if state is None:
        return _error("Game not found. Start a new game to continue.", 404)
    if state["board"].is_full():
        return _error("This game is already over.", 409)
    if state["turn"] != HUMAN:
        return _error("Wait for the AI to finish its turn.", 409)

    body = request.get_json(silent=True) or {}
    try:
        col = int(body["col"])
    except (KeyError, TypeError, ValueError):
        return _error("Choose a valid column.", 400)
    if not state["board"].is_valid_column(col):
        return _error("That column is full or outside the board.", 400)

    row = state["board"].drop_disc(col, HUMAN)
    state["last_move"] = {"row": row, "col": col, "player": "human"}
    if not state["board"].is_full():
        state["decision"] = None
        state["tree_root"] = None
        state["turn"] = AI
        _run_ai_turn(state)
    return jsonify(_serialize(state))


@app.get("/")
def frontend() -> Any:
    if not (FRONTEND_DIST / "index.html").is_file():
        return (
            "Angular frontend is not built yet. In frontend/, run npm install and npm run build.",
            503,
        )
    return send_from_directory(FRONTEND_DIST, "index.html")


@app.get("/<path:asset_path>")
def frontend_assets(asset_path: str) -> Any:
    candidate = FRONTEND_DIST / asset_path
    if candidate.is_file():
        return send_from_directory(FRONTEND_DIST, asset_path)
    if (FRONTEND_DIST / "index.html").is_file():
        return send_from_directory(FRONTEND_DIST, "index.html")
    return _error("Angular frontend is not built. See the frontend setup instructions.", 404)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
