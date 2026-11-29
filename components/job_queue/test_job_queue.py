import threading
import pytest

from job_queue import JobQueue


def _add(a: int, b: int) -> int:
    return a + b


def _fail() -> None:
    raise ValueError("boom")


class _Flaky:
    """Fails the first `fail_times` calls, then succeeds."""

    def __init__(self, fail_times: int, result: int = 42):
        self.fail_times = fail_times
        self.result = result
        self.calls = 0
        self._lock = threading.Lock()

    def __call__(self) -> int:
        with self._lock:
            self.calls += 1
            if self.calls <= self.fail_times:
                raise RuntimeError(f"transient {self.calls}")
            return self.result


def test_submit_and_result():
    with JobQueue(2) as q:
        fut = q.submit(_add, 2, 3)
        assert fut.result() == 5
        assert fut.done() is True
        assert fut.exception() is None


def test_multiple_workers():
    with JobQueue(4) as q:
        futs = [q.submit(_add, i, i) for i in range(10)]
        results = [f.result() for f in futs]
        assert results == [i * 2 for i in range(10)]


def test_retry_then_succeed():
    flaky = _Flaky(fail_times=2)
    with JobQueue(1, max_retries=3) as q:
        fut = q.submit(flaky)
        assert fut.result() == 42
        assert flaky.calls == 3


def test_exceeds_retries_raises():
    flaky = _Flaky(fail_times=5)
    with JobQueue(1, max_retries=2) as q:
        fut = q.submit(flaky)
        with pytest.raises(RuntimeError, match="transient"):
            fut.result()
        assert flaky.calls == 3  # initial + 2 retries


def test_no_retry_on_immediate_fail():
    with JobQueue(1, max_retries=0) as q:
        fut = q.submit(_fail)
        with pytest.raises(ValueError, match="boom"):
            fut.result()


def test_invalid_args():
    with pytest.raises(ValueError):
        JobQueue(0)
    with pytest.raises(ValueError):
        JobQueue(1, max_retries=-1)


def test_shutdown_rejects_submit():
    q = JobQueue(1)
    q.shutdown(wait=True)
    with pytest.raises(RuntimeError):
        q.submit(_add, 1, 1)
