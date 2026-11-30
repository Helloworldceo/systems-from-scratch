"""In-memory publish/subscribe event bus.

Subscribers register callables for named topics. Publishing an event
delivers the payload to every current subscriber of that topic.
Handlers are invoked synchronously and outside the internal lock so a
handler can safely publish or subscribe without deadlocking.
"""
from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any, Callable, Optional

Handler = Callable[[Any], None]


class EventBus:
    """Thread-safe pub/sub bus with exact-match topics."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)
        self._lock = threading.Lock()

    def subscribe(self, topic: str, handler: Handler) -> None:
        """Register a handler for a topic. The same handler may be added twice."""
        if not callable(handler):
            raise TypeError("handler must be callable")
        with self._lock:
            self._subscribers[topic].append(handler)

    def unsubscribe(self, topic: str, handler: Handler) -> bool:
        """Remove one occurrence of the handler. Returns True if it was present."""
        with self._lock:
            handlers = self._subscribers.get(topic)
            if handlers is None:
                return False
            try:
                handlers.remove(handler)
                if not handlers:
                    del self._subscribers[topic]
                return True
            except ValueError:
                return False

    def publish(self, topic: str, payload: Any = None) -> int:
        """Deliver payload to all current subscribers. Returns the number notified."""
        with self._lock:
            handlers = list(self._subscribers.get(topic, ()))
        for handler in handlers:
            handler(payload)
        return len(handlers)

    def subscriber_count(self, topic: str) -> int:
        with self._lock:
            return len(self._subscribers.get(topic, ()))

    def clear(self, topic: Optional[str] = None) -> None:
        """Remove all handlers for one topic, or every topic if topic is None."""
        with self._lock:
            if topic is None:
                self._subscribers.clear()
            else:
                self._subscribers.pop(topic, None)
