import base64
import queue
import re
from pathlib import Path
from typing import Dict

from flask import Flask, Response, jsonify, render_template, request, stream_with_context

from backend.assets import AssetManager
from backend.chess_engine import ChessGame
from backend.rooms import RoomManager

BASE_DIR = Path(__file__).resolve().parent
GLB_DIR = BASE_DIR / "static" / "assets" / "glb"
SCREENSHOT_DIR = BASE_DIR / "screenshots"

app = Flask(__name__, template_folder="templates", static_folder="static")
assets = AssetManager(GLB_DIR)
rooms = RoomManager()
games: Dict[str, ChessGame] = {}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "ok": True,
        "backend": "python-flask",
        "engine": "wizard-chess-3d",
        "defaultMode": "both",
    })


# ---------------------------------------------------------------------------
# 3D Asset Streaming (Serves both Python-decoded .glb and original .glb.gz.b64)
# ---------------------------------------------------------------------------
@app.route("/assets/glb/<model_name>.glb")
def serve_decoded_glb(model_name: str):
    data = assets.get_glb_bytes(model_name)
    if data is None:
        return jsonify({"ok": False, "error": "Model not found"}), 404
    return Response(
        data,
        mimetype="model/gltf-binary",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.route("/assets/glb/<model_name>.glb.gz.b64")
def serve_b64_glb(model_name: str):
    text = assets.get_b64_text(model_name)
    if text is None:
        return jsonify({"ok": False, "error": "Asset not found"}), 404
    return Response(
        text,
        mimetype="text/plain; charset=utf-8",
        headers={"Cache-Control": "public, max-age=86400"},
    )


# ---------------------------------------------------------------------------
# Local Both-Sides & Single-Player AI Chess API
# ---------------------------------------------------------------------------
@app.route("/api/game/new", methods=["POST"])
def create_game():
    payload = request.get_json(silent=True) or {}
    play_mode = "single" if payload.get("playMode") == "single" else "both"
    raw_side = payload.get("playerColor")
    if play_mode == "both":
        side = "both"
    else:
        side = "b" if raw_side == "b" else "w"
    game = ChessGame(play_mode=play_mode, player_color=side)
    games[game.session_id] = game
    return jsonify({"ok": True, "state": game.to_state_dict()})


@app.route("/api/game/<session_id>/state", methods=["GET"])
def get_game_state(session_id: str):
    game = games.get(session_id)
    if not game:
        return jsonify({"ok": False, "error": "Session not found"}), 404
    return jsonify({"ok": True, "state": game.to_state_dict()})


@app.route("/api/game/<session_id>/mode", methods=["POST"])
def update_game_mode(session_id: str):
    game = games.get(session_id)
    if not game:
        return jsonify({"ok": False, "error": "Session not found"}), 404
    data = request.get_json(silent=True) or {}
    game.set_mode(
        play_mode=data.get("playMode"),
        player_color=data.get("playerColor"),
    )
    return jsonify({"ok": True, "state": game.to_state_dict()})


@app.route("/api/game/<session_id>/move", methods=["POST"])
def make_game_move(session_id: str):
    game = games.get(session_id)
    if not game:
        return jsonify({"ok": False, "error": "Session not found"}), 404
    data = request.get_json(silent=True) or {}
    ok, msg = game.apply_move(
        int(data.get("fromR", -1)),
        int(data.get("fromC", -1)),
        int(data.get("toR", -1)),
        int(data.get("toC", -1)),
        str(data.get("promotion", "queen")),
    )
    if not ok:
        return jsonify({"ok": False, "error": msg, "state": game.to_state_dict()}), 400
    return jsonify({"ok": True, "state": game.to_state_dict()})


@app.route("/api/game/<session_id>/ai-move", methods=["POST"])
def compute_ai_move(session_id: str):
    game = games.get(session_id)
    if not game:
        return jsonify({"ok": False, "error": "Session not found"}), 404
    move = game.choose_smart_ai_move()
    if not move:
        return jsonify({"ok": False, "error": "No legal moves available", "state": game.to_state_dict()})
    return jsonify({"ok": True, "move": move, "state": game.to_state_dict()})


@app.route("/api/game/<session_id>/reset", methods=["POST"])
def reset_game(session_id: str):
    game = games.get(session_id)
    if not game:
        return jsonify({"ok": False, "error": "Session not found"}), 404
    data = request.get_json(silent=True) or {}
    game.reset(
        player_color=data.get("playerColor"),
        play_mode=data.get("playMode"),
    )
    return jsonify({"ok": True, "state": game.to_state_dict()})


# ---------------------------------------------------------------------------
# Multiplayer Room & Live Server-Sent Events (SSE) API
# ---------------------------------------------------------------------------
@app.route("/api/rooms/create", methods=["POST"])
def api_create_room():
    data = request.get_json(silent=True) or {}
    res = rooms.create_room(data.get("preferredColor", "w"), data.get("playerToken", "host"))
    return jsonify(res)


@app.route("/api/rooms/join", methods=["POST"])
def api_join_room():
    data = request.get_json(silent=True) or {}
    res = rooms.join_room(data.get("code", ""), data.get("playerToken", "guest"))
    if not res:
        return jsonify({"ok": False, "error": "Room not found"}), 404
    return jsonify(res)


@app.route("/api/rooms/<code>/state", methods=["GET"])
def api_room_state(code: str):
    res = rooms.get_state(code)
    if not res:
        return jsonify({"ok": False, "error": "Room not found"}), 404
    return jsonify(res)


@app.route("/api/rooms/<code>/move", methods=["POST"])
def api_room_move(code: str):
    data = request.get_json(silent=True) or {}
    res = rooms.add_move(code, data)
    if not res:
        return jsonify({"ok": False, "error": "Room not found"}), 404
    return jsonify(res)


@app.route("/api/rooms/<code>/reset", methods=["POST"])
def api_room_reset(code: str):
    res = rooms.reset_room(code)
    if not res:
        return jsonify({"ok": False, "error": "Room not found"}), 404
    return jsonify(res)


@app.route("/api/rooms/<code>/events")
def api_room_events(code: str):
    q = rooms.subscribe(code)

    def event_stream():
        try:
            while True:
                try:
                    payload = q.get(timeout=20)
                    yield f"data: {payload}\n\n"
                except queue.Empty:
                    yield ": keep-alive\n\n"
        finally:
            rooms.unsubscribe(code, q)

    return Response(stream_with_context(event_stream()), mimetype="text/event-stream")


# ---------------------------------------------------------------------------
# Screenshot Capture Endpoint
# ---------------------------------------------------------------------------
@app.route("/api/upload-screenshot", methods=["POST"])
def upload_screenshot():
    data = request.get_json(silent=True) or {}
    image_data = data.get("image", "")
    filename = re.sub(r"[^a-zA-Z0-9_.-]", "_", data.get("filename", "wizard_chess.png"))
    if not filename.endswith(".png"):
        filename += ".png"

    if "," in image_data:
        image_data = image_data.split(",", 1)[1]
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    out_path = SCREENSHOT_DIR / filename
    out_path.write_bytes(base64.b64decode(image_data))
    return jsonify({"ok": True, "path": str(out_path)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)
