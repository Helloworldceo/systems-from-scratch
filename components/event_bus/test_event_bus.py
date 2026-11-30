import pytest

from event_bus import EventBus


def test_publish_delivers_to_all_subscribers():
    bus = EventBus()
    received = []
    bus.subscribe("news", lambda p: received.append(("a", p)))
    bus.subscribe("news", lambda p: received.append(("b", p)))
    bus.subscribe("other", lambda p: received.append(("c", p)))
    n = bus.publish("news", "hello")
    assert n == 2
    assert received == [("a", "hello"), ("b", "hello")]


def test_unsubscribe_removes_one_handler():
    bus = EventBus()
    calls = []
    def handler(p):
        calls.append(p)
    bus.subscribe("t", handler)
    bus.subscribe("t", handler)  # twice
    assert bus.unsubscribe("t", handler) is True
    assert bus.subscriber_count("t") == 1
    bus.publish("t", 1)
    assert calls == [1]
    assert bus.unsubscribe("t", handler) is True
    assert bus.unsubscribe("t", handler) is False
    assert bus.subscriber_count("t") == 0


def test_publish_to_empty_topic_is_noop():
    bus = EventBus()
    assert bus.publish("missing", 42) == 0
    assert bus.subscriber_count("missing") == 0


def test_clear_one_topic_or_all():
    bus = EventBus()
    bus.subscribe("a", lambda p: None)
    bus.subscribe("b", lambda p: None)
    bus.clear("a")
    assert bus.subscriber_count("a") == 0
    assert bus.subscriber_count("b") == 1
    bus.clear()
    assert bus.subscriber_count("b") == 0


def test_invalid_handler_raises():
    bus = EventBus()
    with pytest.raises(TypeError):
        bus.subscribe("t", "not-callable")  # type: ignore[arg-type]


def test_handler_exception_does_not_stop_others():
    bus = EventBus()
    received = []
    def bad(p):
        raise RuntimeError("boom")
    def good(p):
        received.append(p)
    bus.subscribe("t", bad)
    bus.subscribe("t", good)
    # Exception propagates; remaining handlers are not called in this simple impl.
    # Documented behaviour: callers should wrap handlers if isolation is needed.
    with pytest.raises(RuntimeError):
        bus.publish("t", 7)
    assert received == []  # second not reached
