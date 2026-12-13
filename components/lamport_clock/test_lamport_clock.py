import pytest

from lamport_clock import LamportClock, Timestamp, total_order


def test_local_event_and_send():
    c = LamportClock("A")
    t1 = c.local_event()
    assert t1 == Timestamp(1, "A")
    assert c.time == 1
    t2 = c.send()
    assert t2.time == 2
    assert t2.node_id == "A"


def test_receive_advances_clock():
    a = LamportClock("A")
    b = LamportClock("B")
    sent = a.send()  # time 1
    received = b.receive(sent)
    assert received == Timestamp(2, "B")
    assert b.time == 2


def test_receive_from_higher_timestamp():
    c = LamportClock("A")
    c.local_event()  # time 1
    ts = c.receive(5)
    assert ts.time == 6
    assert c.time == 6


def test_total_order_breaks_ties_by_node_id():
    events = [
        ("e_b", Timestamp(1, "B")),
        ("e_a", Timestamp(1, "A")),
        ("e_later", Timestamp(2, "A")),
    ]
    ordered = total_order(events)
    assert [name for name, _ in ordered] == ["e_a", "e_b", "e_later"]


def test_happens_before_implies_smaller_timestamp():
    a = LamportClock("A")
    b = LamportClock("B")
    # a local then send to b
    a.local_event()
    sent = a.send()
    b.receive(sent)
    assert sent.time < b.time


def test_invalid_node_id():
    with pytest.raises(ValueError):
        LamportClock("")


def test_negative_timestamp():
    c = LamportClock("A")
    with pytest.raises(ValueError):
        c.receive(-1)
    with pytest.raises(ValueError):
        c.receive(Timestamp(-5, "B"))
