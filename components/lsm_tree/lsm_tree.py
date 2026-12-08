"""Basic LSM-tree: memtable, immutable SSTables and compaction.

Writes go to an in-memory sorted memtable. When it fills, it is flushed to an
immutable SSTable. Reads check the memtable then the newest SSTables first.
Compaction merges SSTables, keeps the latest value per key and drops tombstones.
"""
from __future__ import annotations

import bisect
from typing import Generic, Hashable, Optional, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")

# None is the tombstone that marks a deleted key.
_TOMBSTONE = object()


class LSMTree(Generic[K, V]):
    def __init__(self, memtable_limit: int = 4):
        if memtable_limit <= 0:
            raise ValueError("memtable_limit must be positive")
        self.memtable_limit = memtable_limit
        # Memtable: list of (key, value) kept sorted by key.
        self._mem: list[tuple[K, object]] = []
        # SSTables: newest last. Each is a sorted list of (key, value).
        self._sstables: list[list[tuple[K, object]]] = []

    def __len__(self) -> int:
        return sum(1 for _ in self.scan())

    def _mem_find(self, key: K) -> int:
        """Index of key in the memtable, or the insertion point (negative)."""
        i = bisect.bisect_left(self._mem, key, key=lambda t: t[0])
        if i < len(self._mem) and self._mem[i][0] == key:
            return i
        return ~i

    def put(self, key: K, value: V) -> None:
        i = self._mem_find(key)
        if i >= 0:
            self._mem[i] = (key, value)
        else:
            self._mem.insert(~i, (key, value))
        if len(self._mem) >= self.memtable_limit:
            self.flush()

    def delete(self, key: K) -> None:
        i = self._mem_find(key)
        if i >= 0:
            self._mem[i] = (key, _TOMBSTONE)
        else:
            self._mem.insert(~i, (key, _TOMBSTONE))
        if len(self._mem) >= self.memtable_limit:
            self.flush()

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        # Memtable first.
        i = self._mem_find(key)
        if i >= 0:
            val = self._mem[i][1]
            return default if val is _TOMBSTONE else val  # type: ignore[return-value]
        # Then newest SSTable first.
        for table in reversed(self._sstables):
            j = bisect.bisect_left(table, key, key=lambda t: t[0])
            if j < len(table) and table[j][0] == key:
                val = table[j][1]
                return default if val is _TOMBSTONE else val  # type: ignore[return-value]
        return default

    def flush(self) -> None:
        if not self._mem:
            return
        self._sstables.append(self._mem)
        self._mem = []

    def compact(self) -> None:
        """Merge every SSTable into one, keeping the newest value per key."""
        if not self._sstables:
            return
        # Newest tables override older ones.
        merged: dict[K, object] = {}
        for table in self._sstables:
            for key, value in table:
                merged[key] = value
        # Drop tombstones and re-sort.
        items = sorted((k, v) for k, v in merged.items() if v is not _TOMBSTONE)
        self._sstables = [items] if items else []

    def scan(self) -> list[tuple[K, V]]:
        """All live key-value pairs in sorted order (after a logical merge)."""
        merged: dict[K, object] = {}
        for table in self._sstables:
            for key, value in table:
                merged[key] = value
        for key, value in self._mem:
            merged[key] = value
        return sorted(
            (k, v) for k, v in merged.items() if v is not _TOMBSTONE
        )  # type: ignore[misc]
