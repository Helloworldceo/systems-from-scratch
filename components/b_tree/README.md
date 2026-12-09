# B-tree Index

**Category:** Storage · **Added:** 2026-12-09

## Problem
Store ordered key-value pairs so that lookup, insertion and deletion stay fast
as the data grows, and so that range scans stay efficient.

## Design
A classic B-tree of minimum degree `t` (≥ 2):
- Every node holds between `t-1` and `2t-1` keys (except the root).
- All leaves sit at the same depth, so the tree stays balanced.
- Internal nodes store keys that separate their children; values live with their keys.
- `put` splits a full node on the way down (or when the root is full) so insertion
  never has to climb back up.
- `delete` borrows from a sibling or merges when a node would fall below `t-1` keys.

| Operation | Time | Space |
|---|---|---|
| get / put / delete | O(t log_t n) | O(n) |
| keys / items (full scan) | O(n) | O(n) |

## Trade-offs
- Larger `t` reduces height (better for disk) but increases the work per node.
- This in-memory version is not thread-safe and does not persist; a production
  index would add locking, write-ahead logging and page management.
- Compared with a red-black tree the fan-out is higher, so fewer nodes are visited;
  compared with a hash table range queries are possible.
- Deletion is more complex than insertion; the implementation follows the standard
  cases (leaf, predecessor/successor, merge).

## Used in
Database primary and secondary indexes (MySQL InnoDB, PostgreSQL), file systems
(Btrfs, NTFS), and any ordered on-disk index that must minimise random I/O.
