"""Async-style task scheduler with cron-like recurring jobs.

A min-heap of (next_run_time, task_id, task) drives the schedule. Time is
provided by an injectable clock so tests stay deterministic. Tasks may be
one-shot or recurring at a fixed interval. Callers drive execution by
invoking `tick()`, which runs every due task and reschedules recurring ones.
A background thread can be started for true asynchronous operation.
"""
from __future__ import annotations

import heapq
import threading
import time
from typing import Any, Callable, Optional

Clock = Callable[[], float]


class Task:
    """A scheduled unit of work."""

    def __init__(
        self,
        fn: Callable[..., Any],
        args: tuple,
        kwargs: dict,
        interval: Optional[float],
        task_id: int,
    ) -> None:
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.interval = interval  # None means one-shot
        self.task_id = task_id
        self.cancelled = False

    def run(self) -> None:
        if not self.cancelled:
            self.fn(*self.args, **self.kwargs)


class Scheduler:
    """Min-heap scheduler for one-shot and interval-based tasks.

    Parameters
    ----------
    clock:
        Callable returning the current time as a float (seconds). Defaults to
        `time.monotonic`. Inject a fake clock in tests.
    """

    def __init__(self, clock: Clock = time.monotonic) -> None:
        self._clock = clock
        self._heap: list[tuple[float, int, Task]] = []
        self._lock = threading.Lock()
        self._next_id = 0
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def schedule(
        self,
        fn: Callable[..., Any],
        delay: float = 0.0,
        interval: Optional[float] = None,
        args: tuple = (),
        kwargs: Optional[dict] = None,
    ) -> int:
        """Schedule `fn` to run after `delay` seconds.

        If `interval` is given, the task repeats every `interval` seconds after
        the first run. Returns a task id that can be used with `cancel`.
        """
        if delay < 0 or (interval is not None and interval <= 0):
            raise ValueError("delay must be >= 0 and interval must be > 0")
        kwargs = kwargs or {}
        with self._lock:
            task_id = self._next_id
            self._next_id += 1
            task = Task(fn, args, kwargs, interval, task_id)
            next_time = self._clock() + delay
            heapq.heappush(self._heap, (next_time, task_id, task))
            return task_id

    def cancel(self, task_id: int) -> bool:
        """Mark a task cancelled so it will not run. Returns True if found."""
        with self._lock:
            for _, _, task in self._heap:
                if task.task_id == task_id:
                    task.cancelled = True
                    return True
            return False

    def tick(self) -> int:
        """Run every task whose next_time <= now. Returns number of executions."""
        now = self._clock()
        due: list[Task] = []
        with self._lock:
            while self._heap and self._heap[0][0] <= now:
                _, _, task = heapq.heappop(self._heap)
                if not task.cancelled:
                    due.append(task)

        ran = 0
        for task in due:
            task.run()
            ran += 1
            if task.interval is not None and not task.cancelled:
                with self._lock:
                    next_time = now + task.interval
                    heapq.heappush(self._heap, (next_time, task.task_id, task))
        return ran

    def start(self, poll_interval: float = 0.05) -> None:
        """Start a background thread that calls tick() periodically."""
        if self._running:
            return
        self._running = True

        def _loop() -> None:
            while self._running:
                self.tick()
                time.sleep(poll_interval)

        self._thread = threading.Thread(target=_loop, daemon=True, name="scheduler")
        self._thread.start()

    def stop(self) -> None:
        """Stop the background thread if it is running."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

    def __len__(self) -> int:
        with self._lock:
            return sum(1 for _, _, t in self._heap if not t.cancelled)
