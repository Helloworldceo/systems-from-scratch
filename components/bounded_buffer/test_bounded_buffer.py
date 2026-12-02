import threading

import pytest

from bounded_buffer import BoundedBuffer, BufferClosedError


def test_basic_put_get():
    buf = BoundedBuffer(2)
    assert buf.put(1)
    assert buf.put(2)
    assert len(buf) == 2
    assert buf.get() == 1
    assert buf.get() == 2
    assert len(buf) == 0


def test_put_blocks_when_full():
    buf = BoundedBuffer(1)
    buf.put("a")
    started = threading.Event()
    done = threading.Event()

    def producer():
        started.set()
        assert buf.put("b")  # should block until space
        done.set()

    t = threading.Thread(target=producer)
    t.start()
    started.wait()
    assert not done.wait(0.05)  # still blocked
    assert buf.get() == "a"
    t.join()
    assert done.is_set()
    assert buf.get() == "b"


def test_get_blocks_when_empty():
    buf = BoundedBuffer(1)
    started = threading.Event()
    result = []

    def consumer():
        started.set()
        result.append(buf.get())

    t = threading.Thread(target=consumer)
    t.start()
    started.wait()
    assert not result  # still blocked
    assert buf.put("x")
    t.join()
    assert result == ["x"]


def test_timeout_on_full_and_empty():
    buf = BoundedBuffer(1)
    buf.put(1)
    assert buf.put(2, timeout=0.01) is False
    assert buf.get(timeout=0.01) == 1
    assert buf.get(timeout=0.01) is None


def test_close_rejects_put_and_drains():
    buf = BoundedBuffer(2)
    buf.put(1)
    buf.close()
    assert buf.closed
    with pytest.raises(BufferClosedError):
        buf.put(2)
    assert buf.get() == 1
    assert buf.get() is None
    assert buf.get(timeout=0.01) is None


def test_invalid_capacity():
    with pytest.raises(ValueError):
        BoundedBuffer(0)
    with pytest.raises(ValueError):
        BoundedBuffer(-1)
