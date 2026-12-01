"""Readers-writer lock: many concurrent readers or one exclusive writer.

Writers are preferred over new readers so a waiting writer is not starved by a
continuous stream of readers. The clock is not involved; all synchronisation is
through a condition variable, so tests can coordinate with Events.
"""
from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Generator, Optional


class RWLockError(Exception):
    """Raised for misuse of the lock (unbalanced release, etc.)."""


class RWLock:
    """A readers-writer lock.

    Multiple threads may hold a read lock simultaneously. A write lock is
    exclusive with respect to both readers and other writers. A waiting writer
    blocks new readers (writer preference).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._readers = 0
        self._writers = 0  # 0 or 1
        self._waiting_writers = 0

    @property
    def readers(self) -> int:
        with self._lock:
            return self._readers

    @property
    def writers(self) -> int:
        with self._lock:
            return self._writers

    def acquire_read(self, timeout: Optional[float] = None) -> bool:
        """Acquire a shared read lock. Returns False if the timeout expires."""
        with self._cond:
            if timeout is None:
                while self._writers > 0 or self._waiting_writers > 0:
                    self._cond.wait()
            else:
                end = None if timeout < 0 else timeout
                while self._writers > 0 or self._waiting_writers > 0:
                    if not self._cond.wait(timeout=end):
                        return False
            self._readers += 1
            return True

    def release_read(self) -> None:
        """Release a previously acquired read lock."""
        with self._cond:
            if self._readers <= 0:
                raise RWLockError("release_read called with no readers")
            self._readers -= 1
            if self._readers == 0:
                self._cond.notify_all()

    def acquire_write(self, timeout: Optional[float] = None) -> bool:
        """Acquire an exclusive write lock. Returns False if the timeout expires."""
        with self._cond:
            self._waiting_writers += 1
            try:
                if timeout is None:
                    while self._readers > 0 or self._writers > 0:
                        self._cond.wait()
                else:
                    end = None if timeout < 0 else timeout
                    while self._readers > 0 or self._writers > 0:
                        if not self._cond.wait(timeout=end):
                            return False
                self._writers = 1
                return True
            finally:
                self._waiting_writers -= 1

    def release_write(self) -> None:
        """Release a previously acquired write lock."""
        with self._cond:
            if self._writers != 1:
                raise RWLockError("release_write called with no writer")
            self._writers = 0
            self._cond.notify_all()

    @contextmanager
    def read(self, timeout: Optional[float] = None) -> Generator[None, None, None]:
        """Context manager for a shared read lock."""
        if not self.acquire_read(timeout):
            raise TimeoutError("timed out waiting for read lock")
        try:
            yield
        finally:
            self.release_read()

    @contextmanager
    def write(self, timeout: Optional[float] = None) -> Generator[None, None, None]:
        """Context manager for an exclusive write lock."""
        if not self.acquire_write(timeout):
            raise TimeoutError("timed out waiting for write lock")
        try:
            yield
        finally:
            self.release_write()
