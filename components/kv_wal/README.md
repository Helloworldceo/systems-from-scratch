# KV Store with Write-Ahead Log

**Category:** Storage · **Added:** 2026-12-04

## Problem
An in-memory dictionary is fast but loses everything on a crash or restart.
A write-ahead log (WAL) records every change on disk before it is applied,
so the store can be rebuilt by replaying the log.

## Design
- Mutations (`put` / `delete`) are appended as JSON lines to a single log file
  and fsynced before the in-memory map is updated.
- On construction the existing log (if any) is read line-by-line and applied,
  skipping corrupt or incomplete records.
- The log is then reopened in append mode so subsequent writes do not re-process
  themselves.
- Values may be any JSON-serialisable object; keys are non-empty strings.

| Operation | Time | Space |
|---|---|---|
| get | O(1) | O(entries) |
| put / delete | O(1) + disk I/O | O(log size) |
| recovery | O(log entries) | O(entries) |

## Trade-offs
- The log grows forever; a production system would periodically compact or
  checkpoint the map and truncate the log.
- No concurrency control: a single writer is assumed. Multiple processes would
  need locking or a proper storage engine.
- `fsync` on every write is durable but slow; batching or group commit improves
  throughput at the cost of a small durability window.
- Only the last complete record is safe; a crash mid-line is ignored on recovery.

## Used in
Databases (PostgreSQL WAL, SQLite, LevelDB/RocksDB), message queues, Redis AOF.
