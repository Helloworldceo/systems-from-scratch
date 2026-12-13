# Lamport Clock

**Category:** Distributed systems · **Added:** 2026-12-13

## Problem
Assign logical timestamps to events in a distributed system so that causality is preserved, and extend the partial order to a total order for deterministic sequencing.

## Design
Each node maintains a single integer counter.

- On a local event or send: increment the counter and stamp the event with `(time, node_id)`.
- On receive: set counter to `max(own, received) + 1`.

The happens-before relation implies strictly increasing timestamps. Concurrent events may have the same timestamp; ties are broken by lexicographic `node_id` to produce a total order.

| Operation | Time | Space |
|---|---|---|
| local / send / receive | O(1) | O(1) |
| total order of K events | O(K log K) | O(K) |

## Trade-offs
- Constant space, unlike vector clocks which grow with the number of nodes.
- Cannot detect concurrency: if `clock(A) < clock(B)` it does not imply A happened-before B.
- The total order is arbitrary for concurrent events (depends on node IDs).
- Suitable when a total order is needed (e.g., for state machine replication) and precise causality detection is not.

## Used in
Distributed mutual exclusion, totally ordered broadcast, Lamport's bakery algorithm, foundations of vector clocks and Raft log indices.
