# Two-Phase Commit (simulated)

**Category:** Distributed systems · **Added:** 2026-12-17

## Problem
A transaction that touches multiple independent participants must end in a
single consistent outcome: either every participant commits or every
participant aborts. Two-phase commit (2PC) is the classic protocol that
guarantees this atomicity.

## Design
Each `Participant` has a fixed vote (`YES` or `NO`) that it returns when asked
to prepare. After prepare it remembers whether it voted yes; later it applies
the coordinator's decision.

`Coordinator` runs the protocol in-process:

- Phase 1: call `prepare()` on every participant and collect the votes.
- Phase 2: if every vote was `YES`, call `commit()` on every participant;
  otherwise call `abort()` on every participant.

The final `Decision` (`COMMIT` or `ABORT`) is stored on both the coordinator
and each participant. Every step is also recorded in a simple log for
inspection.

| Operation | Time | Space |
|---|---|---|
| execute | O(n) | O(n) |

where *n* is the number of participants.

## Trade-offs
- This is a deliberately simplified simulation: communication is instantaneous
  and reliable, there are no timeouts, no participant failures after the vote,
  and no recovery protocol.
- Real 2PC must handle coordinator crashes (the participants block until the
  coordinator recovers), participant crashes, and network partitions; that
  usually requires a persistent log and a recovery algorithm.
- 2PC is blocking: a failed coordinator can leave participants waiting forever.
  Three-phase commit and Paxos/Raft-based atomic commit avoid that at the cost
  of more messages.
- The implementation is single-threaded and deterministic, so tests never sleep
  or touch the network.

## Used in
Distributed databases (older XA transactions, PostgreSQL prepared transactions,
MySQL XA), distributed transaction managers, and as the textbook example of
atomic commit.
