import threading

import pytest

from rw_lock import RWLock, RWLockError


def test_multiple_readers_concurrent():
    lock = RWLock()
    acquired = threading.Barrier(3)
    checked = threading.Barrier(3)
    results = []

    def reader():
        with lock.read():
            acquired.wait()          # all three have acquired
            results.append(lock.readers)
            checked.wait()           # all have observed the count before any release

    threads = [threading.Thread(target=reader) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(results) == [3, 3, 3]
    assert lock.readers == 0
    assert lock.writers == 0


def test_writer_blocks_until_readers_done():
    lock = RWLock()
    started = threading.Event()
    release = threading.Event()
    writer_done = threading.Event()

    def reader():
        with lock.read():
            started.set()
            release.wait()

    def writer():
        with lock.write():
            writer_done.set()

    r = threading.Thread(target=reader)
    w = threading.Thread(target=writer)
    r.start()
    started.wait()
    w.start()
    # writer should still be blocked
    assert not writer_done.wait(0.05)
    release.set()
    r.join()
    w.join()
    assert writer_done.is_set()


def test_readers_blocked_by_writer():
    lock = RWLock()
    writer_held = threading.Event()
    release_writer = threading.Event()
    reader_entered = threading.Event()

    def writer():
        with lock.write():
            writer_held.set()
            release_writer.wait()

    def reader():
        with lock.read():
            reader_entered.set()

    w = threading.Thread(target=writer)
    r = threading.Thread(target=reader)
    w.start()
    writer_held.wait()
    r.start()
    assert not reader_entered.wait(0.05)
    release_writer.set()
    w.join()
    r.join()
    assert reader_entered.is_set()


def test_context_managers_and_balance():
    lock = RWLock()
    with lock.read():
        assert lock.readers == 1
        with lock.read():
            assert lock.readers == 2
        assert lock.readers == 1
    assert lock.readers == 0

    with lock.write():
        assert lock.writers == 1
    assert lock.writers == 0


def test_unbalanced_release_raises():
    lock = RWLock()
    with pytest.raises(RWLockError):
        lock.release_read()
    with pytest.raises(RWLockError):
        lock.release_write()


def test_writer_preference_blocks_new_readers():
    """A waiting writer should prevent new readers from entering."""
    lock = RWLock()
    first_reader_in = threading.Event()
    writer_waiting = threading.Event()
    release_all = threading.Event()
    second_reader_entered = threading.Event()

    def first_reader():
        with lock.read():
            first_reader_in.set()
            writer_waiting.wait()
            release_all.wait()

    def writer():
        writer_waiting.set()
        with lock.write():
            pass

    def second_reader():
        with lock.read():
            second_reader_entered.set()

    r1 = threading.Thread(target=first_reader)
    w = threading.Thread(target=writer)
    r2 = threading.Thread(target=second_reader)

    r1.start()
    first_reader_in.wait()
    w.start()
    writer_waiting.wait()
    # writer has begun its acquire; new readers must wait for it
    r2.start()
    assert not second_reader_entered.wait(0.05)
    release_all.set()
    for t in (r1, w, r2):
        t.join()
    assert second_reader_entered.is_set()
