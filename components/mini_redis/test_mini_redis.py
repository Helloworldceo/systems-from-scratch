import pytest

from mini_redis import MiniRedis


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, s: float):
        self.t += s


def test_set_and_get():
    r = MiniRedis()
    r.set("k", "v")
    assert r.get("k") == "v"
    assert r.get("missing") is None


def test_delete():
    r = MiniRedis()
    r.set("k", "v")
    assert r.delete("k") == 1
    assert r.delete("k") == 0
    assert r.get("k") is None


def test_expire_with_clock():
    clk = FakeClock()
    r = MiniRedis(clock=clk)
    r.set("k", "v", ex=10)
    assert r.get("k") == "v"
    clk.advance(9.9)
    assert r.get("k") == "v"
    clk.advance(0.2)
    assert r.get("k") is None
    assert r.delete("k") == 0


def test_expire_command():
    clk = FakeClock()
    r = MiniRedis(clock=clk)
    r.set("k", "v")
    assert r.expire("k", 5) == 1
    clk.advance(5)
    assert r.get("k") is None
    assert r.expire("missing", 1) == 0


def test_execute_protocol():
    r = MiniRedis()
    assert r.execute("SET foo bar") == "+OK\r\n"
    assert r.execute("GET foo") == "$3\r\nbar\r\n"
    assert r.execute("GET missing") == "$-1\r\n"
    assert r.execute("DEL foo") == ":1\r\n"
    assert r.execute("DEL foo") == ":0\r\n"
    assert r.execute("SET baz qux EX 60") == "+OK\r\n"
    assert r.execute("EXPIRE baz 30") == ":1\r\n"
    assert r.execute("UNKNOWN") == "-ERR unknown command or wrong arity\r\n"
    assert r.execute("") == "-ERR empty command\r\n"
    assert r.execute("SET onlyone") == "-ERR wrong number of arguments\r\n"
    assert r.execute("EXPIRE k notanumber") == "-ERR invalid argument\r\n"


def test_set_overwrites_and_clears_ttl():
    clk = FakeClock()
    r = MiniRedis(clock=clk)
    r.set("k", "old", ex=10)
    r.set("k", "new")  # no ex → permanent
    clk.advance(100)
    assert r.get("k") == "new"
