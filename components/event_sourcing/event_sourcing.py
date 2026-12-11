"""In-memory event store with snapshots for event sourcing.

The event log is the source of truth. Snapshots capture aggregate state at a
version so replay does not always start from the beginning.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable, Optional, TypeVar

S = TypeVar("S")


@dataclass(frozen=True)
class Event:
    aggregate_id: str
    type: str
    data: dict[str, Any]
    version: int


@dataclass(frozen=True)
class Snapshot:
    aggregate_id: str
    state: Any
    version: int


class EventStore:
    """Append-only event log with optional snapshots per aggregate."""

    def __init__(self) -> None:
        self._events: dict[str, list[Event]] = defaultdict(list)
        self._snapshots: dict[str, Snapshot] = {}
        self._versions: dict[str, int] = defaultdict(int)

    def current_version(self, aggregate_id: str) -> int:
        return self._versions[aggregate_id]

    def append(
        self,
        aggregate_id: str,
        type: str,
        data: dict[str, Any],
        expected_version: Optional[int] = None,
    ) -> Event:
        """Append an event. If expected_version is given, raise on mismatch."""
        if not aggregate_id or not type:
            raise ValueError("aggregate_id and type must be non-empty")
        if not isinstance(data, dict):
            raise TypeError("data must be a dict")
        current = self._versions[aggregate_id]
        if expected_version is not None and expected_version != current:
            raise ValueError(
                f"version conflict: expected {expected_version}, actual {current}"
            )
        version = current + 1
        event = Event(aggregate_id, type, dict(data), version)
        self._events[aggregate_id].append(event)
        self._versions[aggregate_id] = version
        return event

    def get_events(self, aggregate_id: str, after_version: int = 0) -> list[Event]:
        """Events with version > after_version, in chronological order."""
        return [e for e in self._events[aggregate_id] if e.version > after_version]

    def save_snapshot(self, aggregate_id: str, state: Any, version: int) -> None:
        """Store a snapshot. Version must not exceed the current event version."""
        if version < 0:
            raise ValueError("version must be non-negative")
        if version > self._versions[aggregate_id]:
            raise ValueError("snapshot version cannot exceed current version")
        self._snapshots[aggregate_id] = Snapshot(aggregate_id, state, version)

    def get_snapshot(self, aggregate_id: str) -> Optional[Snapshot]:
        return self._snapshots.get(aggregate_id)

    def load_state(
        self,
        aggregate_id: str,
        initial_state: S,
        apply: Callable[[S, Event], S],
    ) -> tuple[S, int]:
        """Rebuild state by applying events after the latest snapshot (or from the start)."""
        snap = self.get_snapshot(aggregate_id)
        if snap is not None:
            state: S = snap.state  # type: ignore[assignment]
            version = snap.version
            events = self.get_events(aggregate_id, after_version=version)
        else:
            state = initial_state
            version = 0
            events = self.get_events(aggregate_id)
        for event in events:
            state = apply(state, event)
            version = event.version
        return state, version
