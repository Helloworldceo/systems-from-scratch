# Pub/sub Event Bus

**Category:** Concurrency · **Added:** 2026-11-30

## Problem
Decouple producers from consumers. A component should be able to announce that something
happened without knowing who (if anyone) will react.

## Design
- An in-memory map from topic name to a list of callables.
- `subscribe` / `unsubscribe` manage the lists under a lock.
- `publish` snapshots the current handlers, then invokes them *outside* the lock so a
  handler can itself subscribe, unsubscribe or publish without deadlocking.
- Exact topic match only (no wildcards or hierarchies).
- Synchronous: the publisher waits until every handler has returned.

| Operation | Time | Space |
|---|---|---|
| subscribe / unsubscribe | O(1) amortized / O(n) | O(subscribers) |
| publish | O(subscribers for topic) | O(1) extra |

## Trade-offs
- Synchronous delivery is simple and deterministic but a slow or blocking handler delays
  the publisher and every subsequent subscriber.
- An exception in one handler aborts the rest of the fan-out; production systems usually
  isolate handlers (try/except per callback or a thread pool).
- No persistence, ordering guarantees across processes, or back-pressure. For those, use a
  real message broker.
- Not suitable for high-throughput cross-process communication; fine for in-process
  event wiring, test doubles, or small services.

## Used in
UI frameworks (DOM events), game engines, microservice internal buses, Django signals,
Node EventEmitter, Redis Pub/Sub (the distributed analogue).
