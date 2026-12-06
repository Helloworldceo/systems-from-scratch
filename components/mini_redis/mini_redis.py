"""Mini Redis: GET/SET/DEL/EXPIRE key-value store over TCP.

A simple in-memory store with optional TTLs, speaking a line-oriented protocol
compatible with a subset of Redis RESP. The clock is injectable so expiration
can be tested deterministically. The TCP server is optional; the store and
command executor work standalone.
"""
from __future__ import annotations

import socketserver
import threading
import time
from typing import Callable, Optional, Tuple

Clock = Callable[[], float]


class MiniRedis:
    """In-memory string key-value store with optional absolute expiration."""

    def __init__(self, clock: Clock = time.monotonic):
        self._clock = clock
        self._data: dict[str, Tuple[str, Optional[float]]] = {}
        self._lock = threading.Lock()

    def _is_expired(self, key: str) -> bool:
        """Remove and report if the key has passed its expire_at."""
        item = self._data.get(key)
        if item is None:
            return False
        _, expire_at = item
        if expire_at is not None and self._clock() >= expire_at:
            del self._data[key]
            return True
        return False

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            if self._is_expired(key):
                return None
            item = self._data.get(key)
            return item[0] if item else None

    def set(self, key: str, value: str, ex: Optional[float] = None) -> None:
        with self._lock:
            expire_at = self._clock() + ex if ex is not None else None
            self._data[key] = (value, expire_at)

    def delete(self, key: str) -> int:
        """Delete key. Returns 1 if removed, 0 if missing or already expired."""
        with self._lock:
            if self._is_expired(key) or key not in self._data:
                return 0
            del self._data[key]
            return 1

    def expire(self, key: str, seconds: float) -> int:
        """Set TTL in seconds from now. Returns 1 if key existed, else 0."""
        with self._lock:
            if self._is_expired(key) or key not in self._data:
                return 0
            value, _ = self._data[key]
            self._data[key] = (value, self._clock() + seconds)
            return 1

    def execute(self, command: str) -> str:
        """Parse and run one command line. Returns a RESP-like reply."""
        parts = command.strip().split()
        if not parts:
            return "-ERR empty command\r\n"
        cmd = parts[0].upper()
        try:
            if cmd == "GET":
                if len(parts) != 2:
                    return "-ERR wrong number of arguments\r\n"
                val = self.get(parts[1])
                if val is None:
                    return "$-1\r\n"
                return f"${len(val)}\r\n{val}\r\n"
            if cmd == "SET":
                if len(parts) == 3:
                    key, value = parts[1], parts[2]
                    self.set(key, value)
                    return "+OK\r\n"
                if len(parts) == 5 and parts[3].upper() == "EX":
                    key, value = parts[1], parts[2]
                    ex = float(parts[4])
                    self.set(key, value, ex)
                    return "+OK\r\n"
                return "-ERR wrong number of arguments\r\n"
            if cmd == "DEL":
                if len(parts) != 2:
                    return "-ERR wrong number of arguments\r\n"
                return f":{self.delete(parts[1])}\r\n"
            if cmd == "EXPIRE":
                if len(parts) != 3:
                    return "-ERR wrong number of arguments\r\n"
                return f":{self.expire(parts[1], float(parts[2]))}\r\n"
            return "-ERR unknown command or wrong arity\r\n"
        except ValueError:
            return "-ERR invalid argument\r\n"


class RedisHandler(socketserver.StreamRequestHandler):
    """Stream handler that reads lines and writes execute() replies."""

    def handle(self) -> None:
        store: MiniRedis = self.server.store  # type: ignore[attr-defined]
        while True:
            line = self.rfile.readline()
            if not line:
                break
            try:
                text = line.decode("utf-8").strip()
            except UnicodeDecodeError:
                self.wfile.write(b"-ERR invalid encoding\r\n")
                continue
            self.wfile.write(store.execute(text).encode("utf-8"))


class ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address, handler_class, store: MiniRedis):
        super().__init__(server_address, handler_class)
        self.store = store


def serve(
    host: str = "127.0.0.1",
    port: int = 6379,
    store: Optional[MiniRedis] = None,
) -> ThreadedTCPServer:
    """Start a daemon-threaded TCP server. Call shutdown() + server_close() to stop."""
    if store is None:
        store = MiniRedis()
    server = ThreadedTCPServer((host, port), RedisHandler, store)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
