import pytest

from vector_clocks import VectorClock, compare


def test_increment_and_snapshot():
    vc = VectorClock("A")
    assert vc.snapshot() == {"A": 0}
    vc.increment()
    assert vc.snapshot() == {"A": 1}
    vc.increment()
    assert vc.snapshot()["A"] == 2


def test_merge_takes_max_and_increments():
    a = VectorClock("A", ["A", "B"])
    b = VectorClock("B", ["A", "B"])
    a.increment()  # A:1
    b.increment()  # B:1
    a.merge(b.snapshot())  # max then increment A -> A:2, B:1
    assert a.snapshot() == {"A": 2, "B": 1}


def test_happens_before():
    a = VectorClock("A", ["A", "B"])
    b = VectorClock("B", ["A", "B"])
    a.increment()
    # a sends to b
    b.merge(a.snapshot())
    assert a.compare(b) == "before"
    assert b.compare(a) == "after"


def test_concurrent():
    a = VectorClock("A", ["A", "B"])
    b = VectorClock("B", ["A", "B"])
    a.increment()
    b.increment()
    assert a.compare(b) == "concurrent"
    assert compare(a.snapshot(), b.snapshot()) == "concurrent"


def test_equal_after_same_events():
    a = VectorClock("A")
    b = VectorClock("A")
    a.increment()
    b.increment()
    assert a.compare(b) == "equal"


def test_invalid_node_id():
    with pytest.raises(ValueError):
        VectorClock("")


def test_negative_on_merge():
    vc = VectorClock("A")
    with pytest.raises(ValueError):
        vc.merge({"B": -1})
