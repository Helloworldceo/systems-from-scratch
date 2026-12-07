# LSM Tree

**Category:** Storage · **Added:** 2026-12-07

## Problem
Write-heavy workloads need fast inserts without random disk seeks. A log-structured
merge tree absorbs writes in memory and turns them into sequential sorted runs on disk.

## Design
- **Memtable**: an in-memory list of `(key, value)` pairs kept sorted with `bisect`.
  Updates and deletes overwrite in place. `None`-equivalent tombstones mark deletions.
- **Flush**: when the memtable reaches `memtable_limit` entries it becomes an immutable
  SSTable and a fresh memtable is started.
- **Read path**: consult the memtable, then scan SSTables from newest to oldest, returning
  the first hit (or a tombstone → missing).
- **Compaction**: merge every SSTable, keep the newest value per key, drop tombstones and
  emit a single sorted table.

| Operation | Time | Space |
|---|---|---|
| put / delete | O(log n) amortised | O(memtable) |
| get | O(log n × tables) | — |
| compact | O(N log N) | O(N) |

## Trade-offs
- Writes are sequential and fast; reads may touch several tables until compaction catches up.
- Tombstones must be retained until a full compaction, otherwise deleted keys can reappear.
- Real systems add bloom filters, sparse indexes, multi-level compaction and a write-ahead log
  for durability; this version is the in-memory core that shows the merge logic.
- Not thread-safe.

## Used in
LevelDB, RocksDB, Cassandra, Bigtable, Lucene and many modern key-value stores.
