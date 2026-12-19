# CRDTs

**Category:** Distributed systems · **Added:** 2026-12-19

## Problem
Replicate mutable state across nodes that may update concurrently and later
merge, without coordination or conflict resolution logic.

## Design
Three common CRDTs:

**G-counter** (`GCounter`): a grow-only counter. Each node keeps a vector of
per-node counts and only increments its own entry. Merge takes the element-wise
maximum. The value is the sum.

**PN-counter** (`PNCounter`): a positive-negative counter built from two
G-counters (one for increments, one for decrements). Value is the difference.
Supports both growth and shrinkage while remaining mergeable.

**LWW-register** (`LWWRegister`): last-write-wins register. Stores a value plus
a timestamp and origin node id. On merge (or set) the entry with the higher
(timestamp, node_id) pair wins, giving a total order for concurrent writes.

| Operation | Time | Space |
|---|---|---|
| increment / set | O(1) | O(nodes) |
| merge | O(nodes) | O(nodes) |
| value | O(nodes) | — |

## Trade-offs
- G-counter and PN-counter are state-based (CvRDTs): they converge by merging
  full state. Operation-based (CmRDTs) send only deltas but need reliable
  delivery.
- LWW needs a reliable total order on timestamps (e.g. hybrid logical clocks or
  NTP with node-id tie-break). Equal timestamps are broken by node id.
- Not suitable for operations that are not commutative (e.g. “set if absent”).
- Memory grows with the number of nodes that have ever written; compacting old
  node ids requires care.

## Used in
Riak, Redis CRDTs, Cassandra counters, collaborative editors (Automerge, Yjs),
multi-region databases.
