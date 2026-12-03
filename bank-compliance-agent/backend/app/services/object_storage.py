from __future__ import annotations

from pathlib import Path


class LocalObjectStorage:
    def __init__(self, root: Path | None = None) -> None:
        self._root = root or Path(__file__).resolve().parents[2] / "data" / "objects"
        self._root.mkdir(parents=True, exist_ok=True)

    def write_text(self, uri: str, content: str) -> str:
        path = self._resolve(uri)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return str(path)

    def read_text(self, uri: str) -> str:
        return self._resolve(uri).read_text(encoding="utf-8")

    def exists(self, uri: str) -> bool:
        return self._resolve(uri).exists()

    def _resolve(self, uri: str) -> Path:
        safe = uri.replace("://", "/").replace("..", "_")
        return self._root / safe
