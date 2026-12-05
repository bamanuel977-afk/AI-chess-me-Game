import json
import queue
import random
import threading
import time
from typing import Any, Dict, List, Optional

ROOM_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class RoomManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rooms: Dict[str, Dict[str, Any]] = {}
        self._subscribers: Dict[str, List[queue.Queue]] = {}

    def _gen_code(self) -> str:
        while True:
            code = "".join(random.choice(ROOM_CHARS) for _ in range(4))
            if code not in self._rooms:
                return code

    def _broadcast(self, code: str, room: Dict[str, Any]) -> None:
        payload = json.dumps({"room": self._public_room(room)})
        dead: List[queue.Queue] = []
        for q in self._subscribers.get(code, []):
            try:
                q.put_nowait(payload)
            except queue.Full:
                dead.append(q)
        for q in dead:
            self._subscribers[code].remove(q)

    @staticmethod
    def _public_room(room: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "code": room["code"],
            "status": room["status"],
            "whiteJoined": bool(room["whiteToken"]),
            "blackJoined": bool(room["blackToken"]),
            "turn": room["turn"],
            "moves": room["moves"],
            "resetCount": room["resetCount"],
            "updatedAt": room["updatedAt"],
        }

    def create_room(self, preferred_color: str, player_token: str) -> Dict[str, Any]:
        side = "b" if preferred_color == "b" else "w"
        with self._lock:
            code = self._gen_code()
            room = {
                "code": code,
                "status": "waiting",
                "whiteToken": player_token if side == "w" else None,
                "blackToken": player_token if side == "b" else None,
                "turn": "w",
                "moves": [],
                "resetCount": 0,
                "updatedAt": int(time.time() * 1000),
            }
            self._rooms[code] = room
            self._subscribers.setdefault(code, [])
            return {
                "ok": True,
                "code": code,
                "color": side,
                "playerToken": player_token,
                "room": self._public_room(room),
            }

    def join_room(self, code: str, player_token: str) -> Optional[Dict[str, Any]]:
        code = code.strip().upper()
        with self._lock:
            room = self._rooms.get(code)
            if not room:
                return None

            if room["whiteToken"] == player_token:
                assigned = "w"
            elif room["blackToken"] == player_token:
                assigned = "b"
            elif room["whiteToken"] is None:
                room["whiteToken"] = player_token
                assigned = "w"
            elif room["blackToken"] is None:
                room["blackToken"] = player_token
                assigned = "b"
            else:
                assigned = "b"

            if room["whiteToken"] and room["blackToken"]:
                room["status"] = "playing"
            room["updatedAt"] = int(time.time() * 1000)
            self._broadcast(code, room)
            return {
                "ok": True,
                "code": code,
                "color": assigned,
                "playerToken": player_token,
                "room": self._public_room(room),
            }

    def get_state(self, code: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            room = self._rooms.get(code.strip().upper())
            if not room:
                return None
            return {"ok": True, "room": self._public_room(room)}

    def add_move(self, code: str, move_payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        code = code.strip().upper()
        with self._lock:
            room = self._rooms.get(code)
            if not room:
                return None
            move_entry = {
                "seq": len(room["moves"]) + 1,
                "color": move_payload.get("color", room["turn"]),
                "from": move_payload.get("from"),
                "to": move_payload.get("to"),
                "promotion": move_payload.get("promotion", "queen"),
                "ts": int(time.time() * 1000),
            }
            room["moves"].append(move_entry)
            room["turn"] = "b" if move_entry["color"] == "w" else "w"
            room["updatedAt"] = int(time.time() * 1000)
            self._broadcast(code, room)
            return {"ok": True, "room": self._public_room(room)}

    def reset_room(self, code: str) -> Optional[Dict[str, Any]]:
        code = code.strip().upper()
        with self._lock:
            room = self._rooms.get(code)
            if not room:
                return None
            room["moves"] = []
            room["turn"] = "w"
            room["resetCount"] += 1
            room["updatedAt"] = int(time.time() * 1000)
            self._broadcast(code, room)
            return {"ok": True, "room": self._public_room(room)}

    def subscribe(self, code: str) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=32)
        with self._lock:
            self._subscribers.setdefault(code.strip().upper(), []).append(q)
        return q

    def unsubscribe(self, code: str, q: queue.Queue) -> None:
        with self._lock:
            subs = self._subscribers.get(code.strip().upper(), [])
            if q in subs:
                subs.remove(q)
