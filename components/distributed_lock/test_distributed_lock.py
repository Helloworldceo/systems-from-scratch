import pytest

from distributed_lock import DistributedLock, FencedResource


class FakeClock:
    def __init__(self, start: float = 0.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_acquire_and_release():
    clock = FakeClock()
    lock = DistributedLock(clock)
    token = lock.acquire("res", "alice", 10.0)
    assert token == 1
    assert lock.current("res") == (1, "alice", 10.0)
    assert lock.release("res", token) is True
    assert lock.current("res") is None


def test_cannot_acquire_while_held():
    clock = FakeClock()
    lock = DistributedLock(clock)
    t1 = lock.acquire("res", "alice", 5.0)
    assert lock.acquire("res", "bob", 5.0) is None
    assert lock.release("res", t1) is True
    t2 = lock.acquire("res", "bob", 5.0)
    assert t2 == 2


def test_lease_expires_and_new_token_issued():
    clock = FakeClock()
    lock = DistributedLock(clock)
    t1 = lock.acquire("res", "alice", 10.0)
    clock.advance(10.0)
    assert lock.current("res") is None
    t2 = lock.acquire("res", "bob", 5.0)
    assert t2 == 2
    assert lock.release("res", t1) is False  # old token no longer valid


def test_renew_extends_lease():
    clock = FakeClock()
    lock = DistributedLock(clock)
    token = lock.acquire("res", "alice", 5.0)
    clock.advance(4.0)
    assert lock.renew("res", token, 10.0) is True
    clock.advance(6.0)
    assert lock.current("res") is not None
    clock.advance(5.0)
    assert lock.current("res") is None


def test_fencing_rejects_stale_token():
    resource = FencedResource()
    assert resource.write(1, "a") is True
    assert resource.value == "a"
    assert resource.write(1, "b") is False
    assert resource.write(2, "c") is True
    assert resource.value == "c"
    assert resource.write(0, "d") is False


def test_invalid_inputs():
    lock = DistributedLock()
    with pytest.raises(ValueError):
        lock.acquire("", "alice", 1.0)
    with pytest.raises(ValueError):
        lock.acquire("res", "alice", 0.0)
    with pytest.raises(ValueError):
        lock.renew("res", 1, -1.0)
