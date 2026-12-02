# Bounded Buffer

**Category:** Concurrency · **Added:** 2026-12-02

## Problem
Coordinate producers and consumers so that producers do not overrun a fixed-size
shared buffer and consumers do not read from an empty one. This is the classic
producer–consumer problem that appears in pipelines, thread pools and message
queues.

## Design
- A `collections.deque` holds up to `capacity` items (FIFO).
- A `threading.Lock` plus two `Condition`s (`_not_full`, `_not_empty`) coordinate
  waiters.
- `put` waits while full; `get` waits while empty. Both accept an optional timeout.
- `close()` marks the buffer finished, wakes everyone, rejects further puts and lets
  consumers drain remaining items (then return `None`).

| Operation | Time | Space |
|---|---|---|
| put / get (uncontended) | O(1) | O(capacity) |

## Trade-offs
- Blocking calls are the natural fit; for non-blocking use a short timeout or check
  `len` under the lock.
- Writer/reader fairness is not enforced; a continuous stream of one side can starve
  the other (acceptable for most simple pipelines).
- The standard-library `queue.Queue` does the same job; this version shows the
  condition-variable mechanics explicitly and adds an explicit `close` signal.
- Not suitable as a lock-free structure; for extreme throughput consider a ring buffer
  with atomics (outside the standard library).

## Used in
Unix pipes, Java `BlockingQueue`, Go channels, thread-pool work queues, Kafka-style
consumer buffers, media pipelines.
