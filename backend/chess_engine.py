import random
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

PIECE_VALUES = {
    "pawn": 100,
    "knight": 320,
    "bishop": 330,
    "rook": 500,
    "queen": 900,
    "king": 20000,
}

BACK_ROW = ["rook", "knight", "bishop", "queen", "king", "bishop", "knight", "rook"]


@dataclass
class Piece:
    type: str
    color: str
    has_moved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {"type": self.type, "color": self.color, "hasMoved": self.has_moved}


@dataclass
class ChessGame:
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    play_mode: str = "both"       # "both" (White & Black local play) | "single" (vs AI)
    player_color: str = "both"    # "both" | "w" | "b"
    current_turn: str = "w"
    captured_by_white: int = 0
    captured_by_black: int = 0
    game_over: bool = False
    winner: Optional[str] = None
    board: List[List[Optional[Piece]]] = field(default_factory=list)
    move_history: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.board:
            self.reset()

    def set_mode(self, play_mode: Optional[str] = None, player_color: Optional[str] = None) -> None:
        if play_mode in ("both", "single"):
            self.play_mode = play_mode
        if self.play_mode == "both":
            self.player_color = "both"
        elif player_color in ("w", "b"):
            self.player_color = player_color
        elif self.player_color not in ("w", "b"):
            self.player_color = "w"

    def reset(self, player_color: Optional[str] = None, play_mode: Optional[str] = None) -> None:
        if play_mode in ("both", "single"):
            self.play_mode = play_mode
        if player_color in ("both", "w", "b"):
            self.player_color = player_color
            if player_color == "both":
                self.play_mode = "both"
        if self.play_mode == "both":
            self.player_color = "both"
        elif self.player_color not in ("w", "b"):
            self.player_color = "w"

        self.board = [[None for _ in range(8)] for _ in range(8)]
        for c in range(8):
            self.board[7][c] = Piece(BACK_ROW[c], "w", False)
            self.board[6][c] = Piece("pawn", "w", False)
            self.board[1][c] = Piece("pawn", "b", False)
            self.board[0][c] = Piece(BACK_ROW[c], "b", False)
        self.current_turn = "w"
        self.captured_by_white = 0
        self.captured_by_black = 0
        self.game_over = False
        self.winner = None
        self.move_history = []

    @staticmethod
    def in_bounds(r: int, c: int) -> bool:
        return 0 <= r < 8 and 0 <= c < 8

    def get_pseudo_moves(self, r: int, c: int) -> List[Dict[str, Any]]:
        piece = self.board[r][c]
        if not piece:
            return []
        moves: List[Dict[str, Any]] = []
        ptype, color = piece.type, piece.color
        direction = -1 if color == "w" else 1

        def add_move(nr: int, nc: int) -> bool:
            if not self.in_bounds(nr, nc):
                return False
            target = self.board[nr][nc]
            if not target:
                moves.append({"r": nr, "c": nc, "capture": False})
                return True
            if target.color != color:
                moves.append({"r": nr, "c": nc, "capture": True})
            return False

        if ptype == "pawn":
            if self.in_bounds(r + direction, c) and self.board[r + direction][c] is None:
                moves.append({"r": r + direction, "c": c, "capture": False})
                start_row = 6 if color == "w" else 1
                if r == start_row and self.board[r + direction * 2][c] is None:
                    moves.append({"r": r + direction * 2, "c": c, "capture": False})
            for dc in (-1, 1):
                nr, nc = r + direction, c + dc
                if self.in_bounds(nr, nc):
                    target = self.board[nr][nc]
                    if target and target.color != color:
                        moves.append({"r": nr, "c": nc, "capture": True})
        elif ptype == "knight":
            for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
                add_move(r + dr, c + dc)
        elif ptype == "king":
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr != 0 or dc != 0:
                        add_move(r + dr, c + dc)
        else:
            dirs: List[Tuple[int, int]] = []
            if ptype in ("rook", "queen"):
                dirs.extend([(-1, 0), (1, 0), (0, -1), (0, 1)])
            if ptype in ("bishop", "queen"):
                dirs.extend([(-1, -1), (-1, 1), (1, -1), (1, 1)])
            for dr, dc in dirs:
                for step in range(1, 8):
                    if not add_move(r + dr * step, c + dc * step):
                        break
        return moves

    def is_king_in_check(self, color: str) -> bool:
        king_pos = None
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p and p.color == color and p.type == "king":
                    king_pos = (r, c)
                    break
            if king_pos:
                break
        if not king_pos:
            return True

        opp = "b" if color == "w" else "w"
        kr, kc = king_pos
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p and p.color == opp:
                    if any(m["r"] == kr and m["c"] == kc for m in self.get_pseudo_moves(r, c)):
                        return True
        return False

    def get_legal_moves_for_piece(self, r: int, c: int) -> List[Dict[str, Any]]:
        piece = self.board[r][c]
        if not piece:
            return []
        legal: List[Dict[str, Any]] = []
        for m in self.get_pseudo_moves(r, c):
            saved = self.board[m["r"]][m["c"]]
            self.board[m["r"]][m["c"]] = piece
            self.board[r][c] = None
            in_check = self.is_king_in_check(piece.color)
            self.board[r][c] = piece
            self.board[m["r"]][m["c"]] = saved
            if not in_check:
                legal.append(m)

        # Castling (Kingside O-O and Queenside O-O-O)
        home_row = 7 if piece.color == "w" else 0
        if (
            piece.type == "king"
            and not piece.has_moved
            and r == home_row
            and c == 4
            and not self.is_king_in_check(piece.color)
        ):
            k_rook = self.board[home_row][7]
            if (
                k_rook
                and k_rook.type == "rook"
                and k_rook.color == piece.color
                and not k_rook.has_moved
                and self.board[home_row][5] is None
                and self.board[home_row][6] is None
            ):
                self.board[home_row][5] = piece
                self.board[home_row][4] = None
                chk_f = self.is_king_in_check(piece.color)
                self.board[home_row][6] = piece
                self.board[home_row][5] = None
                chk_g = self.is_king_in_check(piece.color)
                self.board[home_row][4] = piece
                self.board[home_row][6] = None
                if not chk_f and not chk_g:
                    legal.append({"r": home_row, "c": 6, "capture": False, "castle": "k", "rookFromC": 7, "rookToC": 5})

            q_rook = self.board[home_row][0]
            if (
                q_rook
                and q_rook.type == "rook"
                and q_rook.color == piece.color
                and not q_rook.has_moved
                and self.board[home_row][1] is None
                and self.board[home_row][2] is None
                and self.board[home_row][3] is None
            ):
                self.board[home_row][3] = piece
                self.board[home_row][4] = None
                chk_d = self.is_king_in_check(piece.color)
                self.board[home_row][2] = piece
                self.board[home_row][3] = None
                chk_c = self.is_king_in_check(piece.color)
                self.board[home_row][4] = piece
                self.board[home_row][2] = None
                if not chk_d and not chk_c:
                    legal.append({"r": home_row, "c": 2, "capture": False, "castle": "q", "rookFromC": 0, "rookToC": 3})

        return legal

    def get_all_legal_moves(self, color: str) -> List[Dict[str, Any]]:
        all_moves: List[Dict[str, Any]] = []
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p and p.color == color:
                    for m in self.get_legal_moves_for_piece(r, c):
                        all_moves.append(
                            {
                                "fromR": r,
                                "fromC": c,
                                "toR": m["r"],
                                "toC": m["c"],
                                "capture": m["capture"],
                                "castle": m.get("castle"),
                            }
                        )
        return all_moves

    def apply_move(self, from_r: int, from_c: int, to_r: int, to_c: int, promotion: str = "queen") -> Tuple[bool, str]:
        if self.game_over:
            return False, "Game is already over."
        if not (self.in_bounds(from_r, from_c) and self.in_bounds(to_r, to_c)):
            return False, "Coordinates out of bounds."

        piece = self.board[from_r][from_c]
        if not piece or piece.color != self.current_turn:
            return False, "No valid piece for current turn."

        legal = self.get_legal_moves_for_piece(from_r, from_c)
        matched = next((m for m in legal if m["r"] == to_r and m["c"] == to_c), None)
        if not matched:
            return False, "Illegal chess move."

        target = self.board[to_r][to_c]
        self.board[from_r][from_c] = None
        self.board[to_r][to_c] = piece
        piece.has_moved = True

        if matched.get("castle"):
            rook = self.board[from_r][matched["rookFromC"]]
            self.board[from_r][matched["rookFromC"]] = None
            self.board[from_r][matched["rookToC"]] = rook
            if rook:
                rook.has_moved = True

        if piece.type == "pawn" and to_r in (0, 7):
            piece.type = promotion if promotion in ("queen", "rook", "bishop", "knight") else "queen"

        if target:
            if piece.color == "w":
                self.captured_by_white += 1
            else:
                self.captured_by_black += 1

        self.move_history.append(
            {
                "color": piece.color,
                "pieceType": piece.type,
                "fromR": from_r,
                "fromC": from_c,
                "toR": to_r,
                "toC": to_c,
                "capture": bool(target),
            }
        )

        self.current_turn = "b" if self.current_turn == "w" else "w"
        if not self.get_all_legal_moves(self.current_turn):
            self.game_over = True
            if self.is_king_in_check(self.current_turn):
                self.winner = "b" if self.current_turn == "w" else "w"
            else:
                self.winner = "draw"
        return True, "ok"

    def choose_smart_ai_move(self, color: Optional[str] = None) -> Optional[Dict[str, Any]]:
        side = color or self.current_turn
        legal_moves = self.get_all_legal_moves(side)
        if not legal_moves:
            return None

        best_score = float("-inf")
        best_candidates: List[Dict[str, Any]] = []
        opp_color = "b" if side == "w" else "w"

        for m in legal_moves:
            piece = self.board[m["fromR"]][m["fromC"]]
            target = self.board[m["toR"]][m["toC"]]
            if not piece:
                continue

            score = 0.0
            if target:
                score += PIECE_VALUES[target.type] * 1.15 - PIECE_VALUES[piece.type] * 0.08

            center_dist = abs(3.5 - m["toR"]) + abs(3.5 - m["toC"])
            score += (7.0 - center_dist) * 8.0

            if piece.type == "pawn":
                advance = (6 - m["toR"]) if side == "w" else (m["toR"] - 1)
                score += advance * 12.0

            self.board[m["toR"]][m["toC"]] = piece
            self.board[m["fromR"]][m["fromC"]] = None

            if self.is_king_in_check(opp_color):
                score += 45.0

            attacked = False
            for rr in range(8):
                for cc in range(8):
                    opp = self.board[rr][cc]
                    if opp and opp.color == opp_color:
                        if any(om["r"] == m["toR"] and om["c"] == m["toC"] for om in self.get_pseudo_moves(rr, cc)):
                            score -= PIECE_VALUES[piece.type] * 0.75
                            attacked = True
                            break
                if attacked:
                    break

            self.board[m["fromR"]][m["fromC"]] = piece
            self.board[m["toR"]][m["toC"]] = target

            score += (random.random() - 0.5) * 14.0

            if score > best_score + 1.0:
                best_score = score
                best_candidates = [m]
            elif abs(score - best_score) <= 1.0:
                best_candidates.append(m)

        return random.choice(best_candidates) if best_candidates else legal_moves[0]

    def to_state_dict(self) -> Dict[str, Any]:
        return {
            "sessionId": self.session_id,
            "playMode": self.play_mode,
            "playerColor": self.player_color,
            "currentTurn": self.current_turn,
            "turnName": "White" if self.current_turn == "w" else "Black",
            "inCheck": self.is_king_in_check(self.current_turn),
            "gameOver": self.game_over,
            "winner": self.winner,
            "capturedByWhite": self.captured_by_white,
            "capturedByBlack": self.captured_by_black,
            "moveCount": len(self.move_history),
            "board": [[p.to_dict() if p else None for p in row] for row in self.board],
        }
