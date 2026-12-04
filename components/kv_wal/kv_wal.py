"""In-memory key-value store with a write-ahead log for crash recovery.

Every mutation is appended to a durable log before being applied to the
in-memory map. On startup the log is replayed to rebuild the map.
"""
from __future__ import annotations

import json
import os
from typing import Any, Optional


class KVStore:
    """Simple string-key KV store backed by a JSON-lines WAL."""

    def __init__(self, path: str):
        if not path:
            raise ValueError("path must be non-empty")
        self.path = path
        self._data: dict[str, Any] = {}
        self._log = None  # type: ignore[assignment]
        self._recover()
        # Open for append after recovery so we don't re-read what we write.
        self._log = open(path, "a", encoding="utf-8")

    def _recover(self) -> None:
        if not os.path.exists(self.path):
            return
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue  # skip corrupt lines
                op = record.get("op")
                key = record.get("key")
                if not isinstance(key, str):
                    continue
                if op == "put":
                    self._data[key] = record.get("value")
                elif op == "del":
                    self._data.pop(key, None)

    def put(self, key: str, value: Any) -> None:
        if not isinstance(key, str) or not key:
            raise ValueError("key must be a non-empty string")
        record = {"op": "put", "key": key, "value": value}
        self._append(record)
        self._data[key] = value

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        return self._data.get(key, default)

    def delete(self, key: str) -> bool:
        if key not in self._data:
            return False
        record = {"op": "del", "key": key}
        self._append(record)
        del self._data[key]
        return True

    def __contains__(self, key: str) -> bool:
        return key in self._data

    def __len__(self) -> int:
        return len(self._data)

    def keys(self) -> list[str]:
        return list(self._data.keys())

    def _append(self, record: dict) -> None:
        line = json.dumps(record, ensure_ascii=False) + "\n"
        self._log.write(line)
        self._log.flush()
        os.fsync(self._log.fileno())

    def close(self) -> None:
        if self._log is not None and not self._log.closed:
            self._log.close()

    def __enter__(self) -> "KVStore":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
