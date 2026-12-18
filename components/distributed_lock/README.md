# Distributed Lock with Fencing Tokens

**Category:** Distributed systems · **Added:** 2026-12-18

## Problem
Multiple processes must mutually exclude access to a shared resource. A simple
lease-based lock can fail if a holder continues work after its lease expires and
another process has already taken over. Fencing tokens solve this by giving each
grant a unique, monotonically increasing number that the resource itself can
check.

## Design
`DistributedLock` is an in-memory lock service with an injectable clock:

- `acquire(resource, owner, lease_seconds)` returns a new integer fencing token
  or `None` if the resource is currently held.
- `release` and `renew` succeed only when the supplied token matches the current
  holder and the lease has not expired.
- On expiry the next acquire receives a strictly larger token.

`FencedResource` stores the highest token it has ever seen. A write is accepted
only when its token is strictly greater, so a delayed client holding an old token
is rejected even if it still believes it owns the lock.

| Operation | Time | Space |
|---|---|---|
| acquire / release / renew | O(1) | O(resources) |

## Trade-offs
- This is a single-process simulation: a real system would use a durable store
  (ZooKeeper, etcd, Redis, DynamoDB) and network RPCs.
- Leases still require a reliable clock and a renewal loop; fencing is the
  safety net when that loop fails.
- Tokens are dense integers here; some systems use wall-clock time or a
  separate fencing service.
- Not suitable for long-running critical sections that cannot be fenced.

## Used in
ZooKeeper ephemeral nodes + sequential znodes, etcd leases, Redis Redlock
(with caveats), DynamoDB lock client, and any storage system that rejects
stale writes with a fencing token.
