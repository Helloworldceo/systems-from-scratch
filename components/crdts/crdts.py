"""CRDTs: G-counter, PN-counter and LWW-register.

Conflict-free replicated data types that converge under concurrent updates
by merging without coordination. State is replicated per node id.
"""
from __future__ import annotations

from typing import Any, Hashable


class GCounter:
    """Grow-only counter. Each node increments its own slot; merge takes max."""

    def __init__(self, node_id: Hashable):
        self.node_id = node_id
        self._counts: dict[Hashable, int] = {node_id: 0}

    def increment(self, n: int = 1) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self._counts[self.node_id] += n

    def value(self) -> int:
        return sum(self._counts.values())

    def merge(self, other: GCounter) -> None:
        for nid, count in other._counts.items():
            self._counts[nid] = max(self._counts.get(nid, 0), count)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, GCounter) and self._counts == other._counts


class PNCounter:
    """Positive-negative counter: two G-counters for increments and decrements."""

    def __init__(self, node_id: Hashable):
        self.node_id = node_id
        self._pos = GCounter(node_id)
        self._neg = GCounter(node_id)

    def increment(self, n: int = 1) -> None:
        self._pos.increment(n)

    def decrement(self, n: int = 1) -> None:
        self._neg.increment(n)

    def value(self) -> int:
        return self._pos.value() - self._neg.value()

    def merge(self, other: PNCounter) -> None:
        self._pos.merge(other._pos)
        self._neg.merge(other._neg)

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, PNCounter)
            and self._pos == other._pos
            and self._neg == other._neg
        )


class LWWRegister:
    """Last-write-wins register. Higher (timestamp, node_id) wins on merge."""

    def __init__(self, node_id: Hashable, value: Any = None, timestamp: float = 0.0):
        self.node_id = node_id
        self.value = value
        self.timestamp = timestamp
        self._origin = node_id

    def set(self, value: Any, timestamp: float) -> None:
        """Set value if this write is newer (or equal timestamp but higher node_id)."""
        if self._is_newer(timestamp, self.node_id):
            self.value = value
            self.timestamp = timestamp
            self._origin = self.node_id

    def merge(self, other: LWWRegister) -> None:
        if other._is_newer(self.timestamp, self._origin):
            # other is not newer
            return
        if self._is_newer(other.timestamp, other._origin):
            self.value = other.value
            self.timestamp = other.timestamp
            self._origin = other._origin

    def _is_newer(self, ts: float, origin: Hashable) -> bool:
        if ts > self.timestamp:
            return True
        if ts == self.timestamp and origin > self._origin:
            return True
        return False

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, LWWRegister)
            and self.value == other.value
            and self.timestamp == other.timestamp
            and self._origin == other._origin
        )
