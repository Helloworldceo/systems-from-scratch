# Leader Election (Bully Algorithm)

**Category:** Distributed systems · **Added:** 2026-12-15

## Problem
When the current coordinator fails, the remaining processes must elect a new one
without a central authority. The bully algorithm elects the process with the
highest ID.

## Design
Each `Node` has a unique positive integer ID, an alive flag, and the ID of the
current leader.

`BullyCluster` manages the set:

- On construction the highest ID is elected.
- `crash` / `revive` change liveness and clear the leader when the crashed node
  was the coordinator.
- `start_election(initiator)` runs the bully protocol. The outcome is that the
  highest currently alive node becomes the new leader and is announced to all
  alive nodes.
- `current_leader` reports the agreed leader (or `None` if none).

| Operation | Time | Space |
|---|---|---|
| start_election | O(n) | O(n) |
| crash / revive | O(1) | — |

where *n* is the number of nodes.

## Trade-offs
- Simple and guarantees the highest ID wins when the network is reliable and
  failure detection is synchronous.
- Message complexity is O(n²) in the worst case (every node may start an election).
- Assumes reliable message delivery; not suitable for asynchronous networks or
  Byzantine faults.
- In this simulation all communication is in-process and instantaneous, so tests
  stay deterministic and never touch the network.

## Used in
Early distributed systems (Garcia-Molina’s original Bully paper), some cluster
managers, and as a teaching example for election algorithms (alongside ring and Raft).
