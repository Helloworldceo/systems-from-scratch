"""Lamport logical clocks and total ordering of events.

A Lamport clock is a single integer per node that preserves causality: if event
A happens-before event B, then clock(A) < clock(B). Ties are broken by node ID
to obtain a total order.
"""
from __future__ import annotations

from typing import NamedTuple


class Timestamp(NamedTuple):
    """A Lamport timestamp with node ID for total ordering."""

    time: int
    node_id: str

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Timestamp):
            return NotImplemented
        if self.time != other.time:
            return self.time < other.time
        return self.node_id < other.node_id


class LamportClock:
    """Logical clock owned by a single node."""

    def __init__(self, node_id: str):
        if not node_id:
            raise ValueError("node_id must be non-empty")
        self.node_id = node_id
        self._time = 0

    def __repr__(self) -> str:
        return f"LamportClock({self.node_id}, time={self._time})"

    @property
    def time(self) -> int:
        return self._time

    def local_event(self) -> Timestamp:
        """Record a local event and return its timestamp."""
        self._time += 1
        return Timestamp(self._time, self.node_id)

    def send(self) -> Timestamp:
        """Prepare a message: increment and return the timestamp to attach."""
        self._time += 1
        return Timestamp(self._time, self.node_id)

    def receive(self, timestamp: int | Timestamp) -> Timestamp:
        """Receive a message with the given timestamp and return the new local time."""
        ts = timestamp.time if isinstance(timestamp, Timestamp) else timestamp
        if ts < 0:
            raise ValueError("timestamp must be non-negative")
        self._time = max(self._time, ts) + 1
        return Timestamp(self._time, self.node_id)


def total_order(events: list[tuple[str, Timestamp]]) -> list[tuple[str, Timestamp]]:
    """Sort events by their Lamport timestamp (time, then node_id).

    Each event is (description, timestamp).
    """
    return sorted(events, key=lambda e: e[1])
