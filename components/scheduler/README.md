# Task Scheduler

**Category:** Concurrency · **Added:** 2026-12-03

## Problem
Run functions at a future time or on a repeating schedule without busy-waiting or
manual sleep loops in application code.

## Design
A binary min-heap stores `(next_run_time, task_id, Task)`.  
`schedule()` inserts a one-shot or interval task.  
`tick()` pops and executes every task whose time has arrived, then re-inserts
recurring tasks.  
An optional background thread calls `tick()` periodically for true asynchronous
operation. The clock is injectable so tests never sleep.

| Operation | Time | Space |
|---|---|---|
| schedule | O(log n) | O(n) |
| tick (k due) | O(k log n) | O(n) |
| cancel | O(n) | O(n) |

## Trade-offs
- Interval-based recurrence is simpler than full cron expressions but covers the
  common “every N seconds / minutes” case.
- Cancellation is lazy (flagged, not removed from the heap) so cancel is O(n)
  in the worst case; a generation counter or tombstone set would make it O(1).
- Not distributed: a process restart loses the schedule unless it is persisted.
- The background thread uses a short poll interval; for production a timerfd or
  condition variable would be more efficient.

## Used in
Cron daemons, Celery beat, APScheduler, Kubernetes CronJobs, database maintenance
jobs, cache warming, metrics exporters.
