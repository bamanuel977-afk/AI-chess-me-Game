import struct
import unittest
from pathlib import Path

from backend.assets import ALLOWED_MODELS, AssetManager
from backend.chess_engine import ChessGame
from backend.rooms import RoomManager

ROOT = Path(__file__).resolve().parent.parent


class TestWizardChessPythonBackend(unittest.TestCase):
    def test_all_glb_assets_decode_to_valid_gltf2(self):
        mgr = AssetManager(ROOT / "static" / "assets" / "glb")
        for model in ALLOWED_MODELS:
            glb = mgr.get_glb_bytes(model)
            self.assertIsNotNone(glb, f"Failed to decode {model}")
            magic = glb[:4].decode("ascii")
            version, total_len = struct.unpack("<II", glb[4:12])
            self.assertEqual(magic, "glTF")
            self.assertEqual(version, 2)
            self.assertEqual(total_len, len(glb))

    def test_both_sides_human_vs_human_default_and_turns(self):
        game = ChessGame()
        state = game.to_state_dict()
        self.assertEqual(state["playMode"], "both")
        self.assertEqual(state["playerColor"], "both")
        self.assertEqual(state["currentTurn"], "w")

        # Human White plays e2 -> e4
        ok_w, msg_w = game.apply_move(6, 4, 4, 4)
        self.assertTrue(ok_w, msg_w)
        self.assertEqual(game.current_turn, "b")

        # Human Black plays e7 -> e5
        ok_b, msg_b = game.apply_move(1, 4, 3, 4)
        self.assertTrue(ok_b, msg_b)
        self.assertEqual(game.current_turn, "w")

        # Switch mid-game to Human vs AI without losing moves
        game.set_mode("single", "w")
        self.assertEqual(game.play_mode, "single")
        self.assertEqual(game.player_color, "w")
        self.assertEqual(len(game.move_history), 2)

        # Switch back to Human vs Human (Both Sides) mid-game
        game.set_mode("both")
        self.assertEqual(game.play_mode, "both")
        self.assertEqual(game.player_color, "both")
        self.assertEqual(len(game.move_history), 2)

    def test_chess_engine_moves_and_ai_assist(self):
        game = ChessGame()
        ok, msg = game.apply_move(6, 4, 4, 4)
        self.assertTrue(ok, msg)
        self.assertEqual(game.current_turn, "b")

        ai_move = game.choose_smart_ai_move()
        self.assertIsNotNone(ai_move)
        ok2, msg2 = game.apply_move(
            ai_move["fromR"], ai_move["fromC"], ai_move["toR"], ai_move["toC"]
        )
        self.assertTrue(ok2, msg2)
        self.assertEqual(game.current_turn, "w")

    def test_scholars_mate_checkmate_detection(self):
        game = ChessGame()
        moves = [
            (6, 4, 4, 4),
            (1, 4, 3, 4),
            (7, 5, 4, 2),
            (0, 1, 2, 2),
            (7, 3, 3, 7),
            (0, 6, 2, 5),
            (3, 7, 1, 5),
        ]
        for mv in moves:
            ok, msg = game.apply_move(*mv)
            self.assertTrue(ok, msg)
        self.assertTrue(game.game_over)
        self.assertEqual(game.winner, "w")

    def test_multiplayer_rooms(self):
        rm = RoomManager()
        created = rm.create_room("w", "tok_host")
        self.assertTrue(created["ok"])
        code = created["code"]

        joined = rm.join_room(code, "tok_guest")
        self.assertIsNotNone(joined)
        self.assertEqual(joined["color"], "b")
        self.assertTrue(joined["room"]["whiteJoined"])
        self.assertTrue(joined["room"]["blackJoined"])

        moved = rm.add_move(code, {"color": "w", "from": {"r": 6, "c": 4}, "to": {"r": 4, "c": 4}})
        self.assertEqual(len(moved["room"]["moves"]), 1)

        reset = rm.reset_room(code)
        self.assertEqual(len(reset["room"]["moves"]), 0)
        self.assertEqual(reset["room"]["resetCount"], 1)

    def test_html_and_module_boot_preserve_all_sections_and_nav_mode_switcher(self):
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        for required_id in [
            "loading-overlay",
            "loader-bar",
            "loader-text",
            "canvas-container",
            "btn-mobile-show-ui",
            "hud-top",
            "hud-left",
            "status-pill",
            "turn-dot",
            "turn-text",
            "mode-badge",
            "btn-mobile-controls",
            "hud-right",
            "nav-mode-switcher",
            "btn-nav-hvh",
            "btn-nav-ai",
            "btn-both-sides",
            "btn-side-toggle",
            "btn-ai-move",
            "btn-reset",
            "btn-cam-player",
            "btn-cam-top",
            "btn-cam-side",
            "btn-cam-wide",
            "btn-auto-flip-cam",
            "btn-hide-ui",
            "hud-bottom",
            "controls-hint",
            "captured-tray",
            "checkmate-overlay",
            "btn-checkmate-replay",
            "btn-checkmate-newgame",
            "btn-checkmate-dismiss",
        ]:
            self.assertIn(f'id="{required_id}"', html, f"Missing element #{required_id}")

        menu_js = (ROOT / "static" / "js" / "menuBar.js").read_text(encoding="utf-8")
        # Ensure ES module readyState guard is present so startup never stalls after DOMContentLoaded
        self.assertIn("document.readyState === 'loading'", menu_js)
        self.assertIn("bootWizardChessApp()", menu_js)


if __name__ == "__main__":
    unittest.main()
