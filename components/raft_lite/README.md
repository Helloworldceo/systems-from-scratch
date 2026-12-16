# Raft Log Replication (simplified)

**Category:** Distributed systems · **Added:** 2026-12-16

## Problem
Multiple replicas must agree on a sequence of commands even when some nodes
fail. Raft elects a leader and has that leader replicate a log; an entry is
committed only after a majority of nodes have stored it.

## Design
Each `RaftNode` keeps a current term, a voted-for candidate, a log of
`LogEntry` (term + command), a commit index and a role (follower / candidate /
leader).

`RaftCluster` simulates the protocol in-process:

- `start_election(candidate)` increments the term, collects votes from nodes
  whose logs are at least as up-to-date, and elects the candidate if a majority
  grants its vote.
- `propose(command)` (only valid when a leader exists) appends the entry to the
  leader's log and replicates it to followers that share the same term and have
  a consistent prefix. The entry is committed once a majority holds it.
- `committed_commands(node)` returns the prefix of the log that has been
  committed on that node.

| Operation | Time | Space |
|---|---|---|
| start_election | O(n) | O(n) |
| propose | O(n) | O(1) amortized per entry |
| committed_commands | O(commit_index) | — |

where *n* is the number of nodes.

## Trade-offs
- This is a deliberately simplified simulation: communication is instantaneous
  and reliable, there is no heartbeat/timeout machinery, and log conflict
  resolution is limited to the "consistent prefix" case.
- Real Raft also handles membership changes, log compaction (snapshots), and
  asynchronous networks with arbitrary delays.
- Majority quorums give safety (no two leaders in the same term, committed
  entries never lost) at the cost of availability when fewer than a majority
  of nodes are reachable.
- The implementation is single-threaded and deterministic, so tests never sleep
  or touch the network.

## Used in
etcd, Consul, CockroachDB, TiKV, MongoDB (replica sets inspired by similar
ideas), and as the standard teaching protocol for replicated state machines.
