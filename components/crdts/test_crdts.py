import pytest

from crdts import GCounter, LWWRegister, PNCounter


def test_gcounter_increment_and_value():
    c = GCounter("a")
    assert c.value() == 0
    c.increment()
    c.increment(2)
    assert c.value() == 3


def test_gcounter_merge_takes_max():
    a = GCounter("a")
    b = GCounter("b")
    a.increment(5)
    b.increment(3)
    a.merge(b)
    b.merge(a)
    assert a.value() == 8
    assert b.value() == 8
    assert a == b


def test_pncounter_inc_dec_and_merge():
    a = PNCounter("a")
    b = PNCounter("b")
    a.increment(10)
    a.decrement(3)
    b.increment(4)
    b.decrement(1)
    assert a.value() == 7
    assert b.value() == 3
    a.merge(b)
    b.merge(a)
    assert a.value() == 10  # 14 inc - 4 dec
    assert a == b


def test_lww_register_last_write_wins():
    a = LWWRegister("a", "old", 1.0)
    b = LWWRegister("b", "newer", 2.0)
    a.merge(b)
    assert a.value == "newer"
    assert a.timestamp == 2.0


def test_lww_register_tie_broken_by_node_id():
    a = LWWRegister("a", "from-a", 5.0)
    b = LWWRegister("b", "from-b", 5.0)
    a.merge(b)
    # "b" > "a" so b wins
    assert a.value == "from-b"
    assert a._origin == "b"


def test_lww_set_ignores_older():
    r = LWWRegister("n", "v1", 10.0)
    r.set("v2", 9.0)
    assert r.value == "v1"
    r.set("v3", 10.0)  # equal ts, same node, no change? wait, own node
    # since origin is self, equal doesn't update unless higher, but same
    assert r.value == "v1"
    r.set("v4", 11.0)
    assert r.value == "v4"


def test_invalid_increment():
    c = GCounter("x")
    with pytest.raises(ValueError):
        c.increment(-1)
    p = PNCounter("y")
    with pytest.raises(ValueError):
        p.increment(-5)
    with pytest.raises(ValueError):
        p.decrement(-1)
