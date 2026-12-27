"""Each browser tab owns a single game inside its Python worker."""
import json

from game import GameError, game_tree, move, new_game, serialize

state = None


def request(path, payload):
    global state
    body = json.loads(payload)
    try:
        if path == "/api/games":
            state = new_game(body)
        elif state is None:
            raise GameError("Start a new game to continue.")
        elif path == f"/api/games/{state['id']}/moves":
            move(state, body)
        elif path == f"/api/games/{state['id']}/tree":
            return json.dumps({"result": game_tree(state)})
        else:
            raise GameError("This game has ended. Start a new game.")
        return json.dumps({"result": serialize(state)})
    except GameError as error:
        return json.dumps({"error": str(error)})
