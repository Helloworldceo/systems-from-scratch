# Read-write Lock

**Category:** Concurrency · **Added:** 2026-12-01

## Problem
Allow many threads to read shared data at the same time, while ensuring that a
writer has exclusive access and that writers are not starved by continuous readers.

## Design
A single condition variable protects three counters:
- `_readers`: number of threads currently holding a read lock
- `_writers`: 0 or 1 (an active exclusive writer)
- `_waiting_writers`: number of writers that have called `acquire_write` but have not yet entered

New readers wait while either a writer is active or any writer is waiting (writer preference).
A writer waits until both readers and any other writer have released. On release, all waiters are notified.

Context managers `read()` and `write()` acquire and always release, even on exception.

| Operation | Time | Space |
|---|---|---|
| acquire / release (uncontended) | O(1) | O(1) |
| contended wait | O(1) per wake | O(1) |

## Trade-offs
- Writer preference avoids starvation of writers but can delay readers under a heavy write load.
- Reader preference is simpler but can starve writers; a fair queue (FIFO) is more complex.
- This implementation is not re-entrant: a thread that already holds a read lock cannot upgrade to a write lock, and nested write locks deadlock.
- For pure CPython the GIL already serialises bytecode, but the lock is still required for correctness across threads and for explicit intent.

## Used in
Database page caches, in-memory indexes, concurrent maps that allow multiple readers, file-system metadata caches.
