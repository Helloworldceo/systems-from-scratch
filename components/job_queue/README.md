# Job queue

**Category:** Concurrency · **Added:** 2026-11-29

## Problem
Run background work that may fail transiently, retrying automatically
without blocking the caller or losing the job on the first error.

## Design
- A fixed number of worker threads pull jobs from a shared `queue.Queue`.
- `submit` enqueues a callable together with a `Future` and an attempt count,
  then returns the future immediately.
- A worker runs the callable. On success it sets the result on the future.
- On exception, if attempts remain, the same job is put back on the queue
  with an incremented attempt count; otherwise the exception is set on the future.
- Shutdown inserts sentinel values so workers exit cleanly; `wait=True` joins them.
- A context manager calls `shutdown` on exit.

| Operation | Time | Space |
|---|---|---|
| submit | O(1) amortized | O(queue size) |
| result (wait) | O(job time × retries) | O(1) per future |
| shutdown | O(num_workers) | — |

## Trade-offs
- Retries are immediate (no delay or backoff). This keeps the implementation
  simple and the tests deterministic; real systems usually add exponential
  backoff and jitter to avoid thundering herds.
- Jobs live only in memory: a process crash loses them. Persistence would
  require a durable queue or write-ahead log.
- Fixed worker count; no dynamic scaling or work-stealing.
- Exceptions are captured and re-raised on `result()`; they do not kill the worker.
- Similar in spirit to a minimal Celery/RQ worker, but with an in-process queue
  and no external broker.

## Used in
Background task runners, email/webhook delivery, image processing pipelines,
any workload that needs fire-and-forget execution with automatic retry.
