"""Bounded buffer for the classic producer–consumer problem.

Producers block when the buffer is full; consumers block when it is empty.
Built on a deque protected by a condition variable. Supports timeouts and
a close() signal that wakes all waiters and rejects further puts.
"""
from __future__ import annotations

import threading
from collections import deque
from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class BufferClosedError(Exception):
    """Raised when putting into a closed buffer."""


class BoundedBuffer(Generic[T]):
    """A fixed-capacity queue coordinating producers and consumers.

    put() blocks while the buffer is full (unless a timeout expires).
    get() blocks while the buffer is empty.
    After close(), further puts fail and remaining items can still be drained.
    """

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._buf: deque[T] = deque()
        self._lock = threading.Lock()
        self._not_full = threading.Condition(self._lock)
        self._not_empty = threading.Condition(self._lock)
        self._closed = False

    def __len__(self) -> int:
        with self._lock:
            return len(self._buf)

    @property
    def closed(self) -> bool:
        with self._lock:
            return self._closed

    def put(self, item: T, timeout: Optional[float] = None) -> bool:
        """Insert item, blocking until space is available.

        Returns True on success. Returns False if the timeout expires.
        Raises BufferClosedError if the buffer has been closed.
        """
        with self._not_full:
            if self._closed:
                raise BufferClosedError("buffer is closed")
            if timeout is None:
                while len(self._buf) >= self.capacity and not self._closed:
                    self._not_full.wait()
            else:
                while len(self._buf) >= self.capacity and not self._closed:
                    if not self._not_full.wait(timeout=timeout):
                        return False
            if self._closed:
                raise BufferClosedError("buffer is closed")
            self._buf.append(item)
            self._not_empty.notify()
            return True

    def get(self, timeout: Optional[float] = None) -> Optional[T]:
        """Remove and return an item, blocking until one is available.

        Returns None if the timeout expires or the buffer is closed and empty.
        """
        with self._not_empty:
            if timeout is None:
                while not self._buf and not self._closed:
                    self._not_empty.wait()
            else:
                while not self._buf and not self._closed:
                    if not self._not_empty.wait(timeout=timeout):
                        return None
            if not self._buf:
                return None  # closed and empty
            item = self._buf.popleft()
            self._not_full.notify()
            return item

    def close(self) -> None:
        """Signal that no more items will be produced.

        Wakes all waiting producers and consumers. Subsequent put() calls raise.
        get() drains remaining items then returns None.
        """
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._not_full.notify_all()
            self._not_empty.notify_all()
