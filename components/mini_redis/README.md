# Mini Redis

**Category:** Storage · **Added:** 2026-12-05

## Problem
Need a tiny, in-process key-value store that speaks a simple line protocol over TCP and supports
basic get/set/delete plus key expiration — enough to stand in for Redis in local tests or small tools.

## Design
- An in-memory `dict` maps each key to `(value, expire_at | None)`.
- All mutations take a lock so a single store can be shared by many TCP connections.
- Expiration is checked lazily on read/delete; an injectable `clock` (default `time.monotonic`)
  makes TTLs deterministic in tests.
- `execute()` parses space-separated commands and returns RESP-style replies:
  - `GET key` → bulk string or `$-1`
  - `SET key value [EX seconds]` → `+OK`
  - `DEL key` / `EXPIRE key seconds` → integer
  - errors start with `-ERR`
- `serve()` starts a `ThreadingTCPServer` that feeds each line to `execute()`.

| Operation | Time | Space |
|---|---|---|
| get / set / delete / expire | O(1) amortized | O(keys) |

## Trade-offs
- Values are single tokens (no spaces or binary); a full RESP parser would be needed for real Redis clients.
- No persistence, clustering, or pub/sub — only the four commands listed.
- Expiration is passive; a background sweeper would be needed for memory reclamation of idle keys.
- The TCP layer is optional; most tests exercise `MiniRedis` and `execute()` directly with a fake clock.

## Used in
Local integration tests, feature-flag stores, tiny caches, and educational stand-ins for Redis.
