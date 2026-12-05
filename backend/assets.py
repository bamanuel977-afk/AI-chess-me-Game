import base64
import gzip
from pathlib import Path
from typing import Dict, Optional

ALLOWED_MODELS = {
    "option8_cathedral",
    "pawn_white",
    "rook_white",
    "knight_white",
    "bishop_white",
    "queen_white",
    "king_white",
}


class AssetManager:
    def __init__(self, glb_dir: Path):
        self.glb_dir = glb_dir
        self._glb_cache: Dict[str, bytes] = {}

    def get_glb_bytes(self, model_name: str) -> Optional[bytes]:
        if model_name not in ALLOWED_MODELS:
            return None
        if model_name in self._glb_cache:
            return self._glb_cache[model_name]

        raw_glb = self.glb_dir / f"{model_name}.glb"
        if raw_glb.exists():
            data = raw_glb.read_bytes()
            self._glb_cache[model_name] = data
            return data

        b64_path = self.glb_dir / f"{model_name}.glb.gz.b64"
        if not b64_path.exists():
            return None

        b64_text = b64_path.read_text(encoding="utf-8").strip()
        gz_bytes = base64.b64decode(b64_text)
        glb_bytes = gzip.decompress(gz_bytes)
        self._glb_cache[model_name] = glb_bytes
        return glb_bytes

    def get_b64_text(self, model_name: str) -> Optional[str]:
        if model_name not in ALLOWED_MODELS:
            return None
        b64_path = self.glb_dir / f"{model_name}.glb.gz.b64"
        if not b64_path.exists():
            return None
        return b64_path.read_text(encoding="utf-8")
