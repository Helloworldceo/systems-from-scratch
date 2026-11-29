"""Job queue with worker threads and automatic retries on failure.

Jobs are callables submitted to a shared queue. A fixed pool of workers
pulls and executes them. On exception, a job is re-queued up to max_retries
times. Each submit returns a Future that can be waited on for the result
or the final exception.
"""
from __future__ import annotations

import queue
import threading
from typing import Any, Callable, Generic, Optional, TypeVar

T = TypeVar("T")


class Future(Generic[T]):
    """A simple future that holds the result or exception of a submitted job."""

    def __init__(self) -> None:
        self._event = threading.Event()
        self._result: Optional[T] = None
        self._exception: Optional[BaseException] = None

    def set_result(self, result: T) -> None:
        self._result = result
        self._event.set()

    def set_exception(self, exc: BaseException) -> None:
        self._exception = exc
        self._event.set()

    def done(self) -> bool:
        return self._event.is_set()

    def result(self, timeout: Optional[float] = None) -> T:
        if not self._event.wait(timeout):
            raise TimeoutError("future timed out")
        if self._exception is not None:
            raise self._exception
        return self._result  # type: ignore[return-value]

    def exception(self, timeout: Optional[float] = None) -> Optional[BaseException]:
        if not self._event.wait(timeout):
            raise TimeoutError("future timed out")
        return self._exception


class JobQueue:
    """Fixed worker pool that executes jobs and retries failures."""

    def __init__(self, num_workers: int, max_retries: int = 0) -> None:
        if num_workers <= 0:
            raise ValueError("num_workers must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        self.num_workers = num_workers
        self.max_retries = max_retries
        self._queue: queue.Queue[Optional[tuple[Any, ...]]] = queue.Queue()
        self._workers: list[threading.Thread] = []
        self._shutdown = False
        self._lock = threading.Lock()
        for i in range(num_workers):
            t = threading.Thread(target=self._worker, name=f"job-worker-{i}", daemon=True)
            t.start()
            self._workers.append(t)

    def _worker(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:  # sentinel
                self._queue.task_done()
                break
            fn, args, kwargs, future, attempts = item
            try:
                result = fn(*args, **kwargs)
                future.set_result(result)
            except BaseException as e:  # noqa: BLE001
                if attempts < self.max_retries:
                    self._queue.put((fn, args, kwargs, future, attempts + 1))
                else:
                    future.set_exception(e)
            finally:
                self._queue.task_done()

    def submit(self, fn: Callable[..., T], *args: Any, **kwargs: Any) -> Future[T]:
        """Submit a callable; return a Future for its eventual result."""
        with self._lock:
            if self._shutdown:
                raise RuntimeError("cannot submit to a shut-down queue")
            future: Future[T] = Future()
            self._queue.put((fn, args, kwargs, future, 0))
            return future

    def shutdown(self, wait: bool = True) -> None:
        """Stop accepting new work and optionally wait for in-flight jobs."""
        with self._lock:
            if self._shutdown:
                return
            self._shutdown = True
            for _ in self._workers:
                self._queue.put(None)
        if wait:
            for t in self._workers:
                t.join()
            self._queue.join()

    def __enter__(self) -> JobQueue:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.shutdown(wait=True)
