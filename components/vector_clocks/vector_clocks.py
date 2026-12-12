"""Vector clocks for tracking causality in distributed systems.

A vector clock is a map from node ID to a logical counter. Comparing two clocks
reveals whether one event happened-before the other, or whether they are concurrent.
"""
from __future__ import annotations

from typing import Dict, Iterable, Literal, Mapping

Relation = Literal["equal", "before", "after", "concurrent"]


def compare(a: Mapping[str, int], b: Mapping[str, int]) -> Relation:
    """Return the causal relation of a to b.

    - equal: same values on all nodes
    - before: a happens-before b (a <= b and a != b)
    - after: b happens-before a
    - concurrent: incomparable
    """
    nodes = set(a) | set(b)
    a_le_b = True
    b_le_a = True
    for n in nodes:
        va = a.get(n, 0)
        vb = b.get(n, 0)
        if va > vb:
            a_le_b = False
        if vb > va:
            b_le_a = False
    if a_le_b and b_le_a:
        return "equal"
    if a_le_b:
        return "before"
    if b_le_a:
        return "after"
    return "concurrent"


class VectorClock:
    """Vector clock owned by a single node."""

    def __init__(self, node_id: str, nodes: Iterable[str] | None = None):
        if not node_id:
            raise ValueError("node_id must be non-empty")
        self.node_id = node_id
        initial = set(nodes or [])
        initial.add(node_id)
        self._clock: Dict[str, int] = {n: 0 for n in initial}

    def __repr__(self) -> str:
        return f"VectorClock({self.node_id}, {dict(self._clock)})"

    def snapshot(self) -> Dict[str, int]:
        """Return a copy of the current clock."""
        return dict(self._clock)

    def increment(self) -> None:
        """Record a local event."""
        self._clock[self.node_id] = self._clock.get(self.node_id, 0) + 1

    def merge(self, other: Mapping[str, int], *, increment: bool = True) -> None:
        """Merge another clock (pointwise max) and optionally increment own counter.

        The optional increment models the common pattern of updating on receive
        then recording the local receipt event.
        """
        for node, value in other.items():
            if value < 0:
                raise ValueError("clock values must be non-negative")
            self._clock[node] = max(self._clock.get(node, 0), value)
        # Ensure our own node exists
        self._clock.setdefault(self.node_id, 0)
        if increment:
            self.increment()

    def compare(self, other: "VectorClock | Mapping[str, int]") -> Relation:
        other_map = other.snapshot() if isinstance(other, VectorClock) else other
        return compare(self._clock, other_map)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, VectorClock):
            return NotImplemented
        return self.node_id == other.node_id and self._clock == other._clock
