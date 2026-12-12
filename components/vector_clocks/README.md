# Vector Clocks

**Category:** Distributed systems · **Added:** 2026-12-12

## Problem
In a distributed system, wall-clock time is unreliable. Vector clocks provide a way to determine the causal order of events without a global clock.

## Design
Each node maintains a map from node ID to an integer counter.

- On a local event, the node increments its own counter.
- On receiving a message, the node takes the pointwise maximum with the sender's clock and then increments its own counter (recording the receipt).

Comparison of two clocks:
- equal if identical
- before if every component is ≤ and at least one <
- concurrent otherwise

| Operation | Time | Space |
|---|---|---|
| increment / merge | O(N) | O(N) |
| compare | O(N) | O(1) |

where N is the number of nodes.

## Trade-offs
- Detects concurrency precisely, unlike Lamport clocks which only give a total order that may not respect causality.
- Space grows with the number of nodes; pruning or version vectors with bounded size are used in practice (e.g., Dynamo).
- Not a total order; concurrent events need application-level resolution (CRDTs, last-write-wins, etc.).

## Used in
Dynamo-style databases, Riak, Voldemort, causal consistency protocols, collaborative editing (OT/CRDT foundations).
