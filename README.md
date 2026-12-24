# Systems From Scratch

[![tests](https://github.com/Helloworldceo/systems-from-scratch/actions/workflows/tests.yml/badge.svg)](https://github.com/Helloworldceo/systems-from-scratch/actions/workflows/tests.yml)

Core building blocks of real software, implemented from scratch in Python with tests and
design notes: caches, rate limiters, queues, storage engines and distributed-systems protocols.

Each component lives in `components/<name>/` with:
- a readable implementation using only the standard library
- pytest tests (deterministic, no sleeps or network)
- a design note: the problem, how it works, complexity, trade-offs and where it's used

A new component is added most days, following [`BACKLOG.md`](BACKLOG.md).

## Components

| Component | Category | Added |
|---|---|---|
| [LRU cache](components/lru_cache) | Data structures | 2026-11-09 |
| [Rate limiter](components/rate_limiter) | Reliability | 2026-11-09 |
| [LFU cache](components/lfu_cache) | Data structures | 2026-11-09 |
| [Bloom filter](components/bloom_filter) | Data structures | 2026-11-10 |
| [Trie](components/trie) | Data structures | 2026-11-11 |
| [Skip list](components/skip_list) | Data structures | 2026-11-12 |
| [Consistent hashing](components/consistent_hashing) | Data structures | 2026-11-13 |
| [Priority queue](components/priority_queue) | Data structures | 2026-11-14 |
| [Union-Find](components/union_find) | Data structures | 2026-11-15 |
| [Retry with backoff](components/retry_backoff) | Reliability | 2026-11-16 |
| [Circuit breaker](components/circuit_breaker) | Reliability | 2026-11-17 |
| [Bulkhead](components/bulkhead) | Reliability | 2026-11-18 |
| [Timeout and deadline propagation](components/deadlines) | Reliability | 2026-11-19 |
| [Health checker](components/health_check) | Reliability | 2026-11-20 |
| [HTTP router](components/http_router) | Backend | 2026-11-21 |
| [Middleware chain](components/middleware) | Backend | 2026-11-22 |
| [URL shortener](components/url_shortener) | Backend | 2026-11-23 |
| [Session store](components/session_store) | Backend | 2026-11-24 |
| [Connection pool](components/connection_pool) | Backend | 2026-11-25 |
| [Idempotency-key handler](components/idempotency) | Backend | 2026-11-26 |
| [Pagination](components/pagination) | Backend | 2026-11-27 |
| [JWT lite](components/jwt_lite) | Backend | 2026-11-28 |
| [Thread pool](components/thread_pool) | Concurrency | 2026-11-28 |
| [Job queue](components/job_queue) | Concurrency | 2026-11-29 |
| [Event bus](components/event_bus) | Concurrency | 2026-11-30 |
| [Read-write lock](components/rw_lock) | Concurrency | 2026-12-01 |
| [Bounded buffer](components/bounded_buffer) | Concurrency | 2026-12-02 |
| [Task scheduler](components/scheduler) | Concurrency | 2026-12-03 |
| [KV store with WAL](components/kv_wal) | Storage | 2026-12-04 |
| [Mini Redis](components/mini_redis) | Storage | 2026-12-05 |
| [LSM tree](components/lsm_tree) | Storage | 2026-12-07 |
| [B-tree index](components/b_tree) | Storage | 2026-12-09 |
| [Inverted index](components/inverted_index) | Storage | 2026-12-10 |
| [Event sourcing](components/event_sourcing) | Storage | 2026-12-11 |
| [Vector clocks](components/vector_clocks) | Distributed systems | 2026-12-12 |
| [Lamport clock](components/lamport_clock) | Distributed systems | 2026-12-13 |
| [Gossip](components/gossip) | Distributed systems | 2026-12-14 |
| [Leader election](components/leader_election) | Distributed systems | 2026-12-15 |
| [Raft log replication](components/raft_lite) | Distributed systems | 2026-12-16 |
| [Two-phase commit](components/two_phase_commit) | Distributed systems | 2026-12-17 |
| [Distributed lock](components/distributed_lock) | Distributed systems | 2026-12-18 |
| [CRDTs](components/crdts) | Distributed systems | 2026-12-19 |
| [Diff (Myers)](components/diff) | Tooling | 2026-12-20 |
| [Mini template engine](components/template_engine) | Tooling | 2026-12-22 |
| [JSON parser](components/json_parser) | Tooling | 2026-12-24 |

## Run the tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

---
Maintained by [@Helloworldceo](https://github.com/Helloworldceo)
