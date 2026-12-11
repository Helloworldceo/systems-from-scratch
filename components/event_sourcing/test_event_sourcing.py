import pytest

from event_sourcing import Event, EventStore


def apply_balance(state: int, event: Event) -> int:
    if event.type == "deposit":
        return state + event.data["amount"]
    if event.type == "withdraw":
        amount = event.data["amount"]
        if state < amount:
            raise ValueError("insufficient funds")
        return state - amount
    raise ValueError(f"unknown event type: {event.type}")


def test_append_and_load_from_scratch():
    store = EventStore()
    store.append("acc1", "deposit", {"amount": 100})
    store.append("acc1", "deposit", {"amount": 50})
    store.append("acc1", "withdraw", {"amount": 30})
    state, version = store.load_state("acc1", 0, apply_balance)
    assert state == 120
    assert version == 3
    assert store.current_version("acc1") == 3


def test_snapshot_then_more_events():
    store = EventStore()
    store.append("acc1", "deposit", {"amount": 100})
    store.append("acc1", "deposit", {"amount": 50})
    # snapshot at version 2
    store.save_snapshot("acc1", 150, 2)
    store.append("acc1", "withdraw", {"amount": 20})
    state, version = store.load_state("acc1", 0, apply_balance)
    assert state == 130
    assert version == 3
    snap = store.get_snapshot("acc1")
    assert snap is not None
    assert snap.version == 2
    assert snap.state == 150


def test_version_conflict():
    store = EventStore()
    store.append("acc1", "deposit", {"amount": 10})
    with pytest.raises(ValueError, match="version conflict"):
        store.append("acc1", "deposit", {"amount": 5}, expected_version=0)
    # correct expected works
    ev = store.append("acc1", "deposit", {"amount": 5}, expected_version=1)
    assert ev.version == 2


def test_invalid_inputs():
    store = EventStore()
    with pytest.raises(ValueError):
        store.append("", "deposit", {"amount": 1})
    with pytest.raises(ValueError):
        store.append("acc", "", {"amount": 1})
    with pytest.raises(TypeError):
        store.append("acc", "deposit", "not a dict")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        store.save_snapshot("acc", 0, 1)  # version > current (0)


def test_isolated_aggregates_and_empty():
    store = EventStore()
    store.append("a", "deposit", {"amount": 10})
    store.append("b", "deposit", {"amount": 20})
    sa, va = store.load_state("a", 0, apply_balance)
    sb, vb = store.load_state("b", 0, apply_balance)
    assert (sa, va) == (10, 1)
    assert (sb, vb) == (20, 1)
    # empty
    se, ve = store.load_state("missing", 0, apply_balance)
    assert (se, ve) == (0, 0)
    assert store.get_events("missing") == []


def test_get_events_after_version():
    store = EventStore()
    store.append("acc", "deposit", {"amount": 1})
    store.append("acc", "deposit", {"amount": 2})
    store.append("acc", "deposit", {"amount": 3})
    events = store.get_events("acc", after_version=1)
    assert [e.version for e in events] == [2, 3]
    assert events[0].data["amount"] == 2
