"""Distributed lock with fencing tokens (simulated).

A central lock service grants exclusive ownership of a named resource for a
lease. Each successful acquire returns a monotonically increasing fencing
token. Holders of a higher token can safely reject work from a lower token,
protecting against a client that continues after its lease expired.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Generic, Optional, TypeVar

Clock = Callable[[], float]
T = TypeVar("T")


@dataclass
class _LockState:
    token: int
    owner: str
    expires_at: float


class DistributedLock:
    """In-memory lock service. Injectable clock for deterministic tests."""

    def __init__(self, clock: Clock = time.monotonic):
        self._clock = clock
        self._locks: dict[str, _LockState] = {}
        self._next_token = 1
        self._mutex = threading.Lock()

    def _is_expired(self, state: _LockState) -> bool:
        return self._clock() >= state.expires_at

    def acquire(self, resource: str, owner: str, lease_seconds: float) -> Optional[int]:
        """Try to take the lock. Returns a new fencing token or None if held."""
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be positive")
        if not resource or not owner:
            raise ValueError("resource and owner must be non-empty")
        with self._mutex:
            now = self._clock()
            current = self._locks.get(resource)
            if current is not None and not self._is_expired(current):
                return None
            token = self._next_token
            self._next_token += 1
            self._locks[resource] = _LockState(
                token=token,
                owner=owner,
                expires_at=now + lease_seconds,
            )
            return token

    def release(self, resource: str, token: int) -> bool:
        """Release only if the supplied token still owns the lock."""
        with self._mutex:
            current = self._locks.get(resource)
            if current is None or current.token != token or self._is_expired(current):
                return False
            del self._locks[resource]
            return True

    def renew(self, resource: str, token: int, lease_seconds: float) -> bool:
        """Extend the lease if the token is still valid."""
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be positive")
        with self._mutex:
            current = self._locks.get(resource)
            if current is None or current.token != token or self._is_expired(current):
                return False
            current.expires_at = self._clock() + lease_seconds
            return True

    def current(self, resource: str) -> Optional[tuple[int, str, float]]:
        """Return (token, owner, expires_at) if the lock is held, else None."""
        with self._mutex:
            current = self._locks.get(resource)
            if current is None or self._is_expired(current):
                return None
            return current.token, current.owner, current.expires_at


class FencedResource(Generic[T]):
    """A resource that only accepts writes carrying a higher fencing token."""

    def __init__(self) -> None:
        self._highest = 0
        self.value: Optional[T] = None

    def write(self, token: int, value: T) -> bool:
        """Accept the write only if token is strictly greater than any previous."""
        if token <= self._highest:
            return False
        self._highest = token
        self.value = value
        return True

    @property
    def highest_token(self) -> int:
        return self._highest
