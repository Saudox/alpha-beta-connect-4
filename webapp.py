"""Flask API and production frontend host for the Angular Connect 4 UI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory

from board import ROWS, COLS
from game import GameError, game_tree, move, new_game, serialize


ROOT = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT / "frontend" / "dist" / "connect4" / "browser"
app = Flask(__name__)
games: dict[str, dict[str, Any]] = {}


def _error(message: str, status: int) -> tuple[Any, int]:
    return jsonify({"error": message}), status


@app.errorhandler(GameError)
def game_error(error: GameError) -> tuple[Any, int]:
    return _error(str(error), error.status)


@app.get("/api/health")
def health() -> Any:
    return jsonify({"ok": True, "rows": ROWS, "cols": COLS})


@app.post("/api/games")
def create_game() -> Any:
    body = request.get_json(silent=True) or {}
    state = new_game(body, verbose=True)
    games[state["id"]] = state
    return jsonify(serialize(state)), 201


@app.get("/api/games/<game_id>")
def get_game(game_id: str) -> Any:
    state = games.get(game_id)
    if state is None:
        return _error("Game not found. Start a new game to continue.", 404)
    return jsonify(serialize(state))


@app.get("/api/games/<game_id>/tree")
def get_game_tree(game_id: str) -> Any:
    state = games.get(game_id)
    if state is None:
        return _error("Game not found. Start a new game to continue.", 404)
    return jsonify(game_tree(state))


@app.post("/api/games/<game_id>/moves")
def play_move(game_id: str) -> Any:
    state = games.get(game_id)
    if state is None:
        return _error("Game not found. Start a new game to continue.", 404)
    move(state, request.get_json(silent=True) or {}, verbose=True)
    return jsonify(serialize(state))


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
    app.run(host="127.0.0.1", port=5000)
