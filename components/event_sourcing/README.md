# Event Sourcing with Snapshots

**Category:** Storage · **Added:** 2026-12-11

## Problem

Store every change as an immutable event instead of overwriting the current
state. The event log is the source of truth; any past state can be rebuilt by
replaying events. Snapshots avoid replaying the entire history on every load.

## Design

`EventStore` keeps an append-only log of `Event`s per aggregate id, each with
an incrementing version. An optional `Snapshot` captures the derived state at a
given version.

- `append` records a new event (optional optimistic concurrency via
  `expected_version`).
- `save_snapshot` / `get_snapshot` manage the latest snapshot.
- `load_state` starts from the snapshot (or the caller-supplied initial state)
  and applies only the events that follow it, using a user-provided `apply`
  function.

| Operation | Time | Space |
|---|---|---|
| append | O(1) | O(1) |
| get_events / load_state | O(events after snapshot) | O(events) |
| save_snapshot | O(1) | O(state size) |

## Trade-offs

- Full audit trail and time-travel come for free; the cost is more storage and
  the need to keep the `apply` function pure and deterministic.
- Snapshots trade a little write amplification and storage for much faster
  reads once the log grows long. How often to snapshot is a workload-specific
  choice.
- This implementation is in-memory and single-process. A production system
  would persist the log (and snapshots) to durable storage and handle
  concurrent writers with proper locking or optimistic concurrency at the
  storage layer.
- Event schema evolution and projections are left to the caller.

## Used in

Banking ledgers, order management, CQRS systems, EventStoreDB, Axon Framework,
and any domain that needs a complete history of changes.
