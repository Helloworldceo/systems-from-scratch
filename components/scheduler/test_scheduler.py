import pytest

from scheduler import Scheduler


class FakeClock:
    def __init__(self, start: float = 0.0) -> None:
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


def test_one_shot_runs_once():
    clk = FakeClock()
    sch = Scheduler(clock=clk)
    calls = []
    sch.schedule(lambda: calls.append(1), delay=5)
    assert sch.tick() == 0
    clk.advance(5)
    assert sch.tick() == 1
    assert calls == [1]
    clk.advance(10)
    assert sch.tick() == 0


def test_recurring_runs_at_interval():
    clk = FakeClock()
    sch = Scheduler(clock=clk)
    calls = []
    sch.schedule(lambda: calls.append(clk()), delay=0, interval=10)
    assert sch.tick() == 1          # t=0
    clk.advance(10)
    assert sch.tick() == 1          # t=10
    clk.advance(5)
    assert sch.tick() == 0
    clk.advance(5)
    assert sch.tick() == 1          # t=20
    assert calls == [0.0, 10.0, 20.0]


def test_cancel_prevents_run():
    clk = FakeClock()
    sch = Scheduler(clock=clk)
    calls = []
    tid = sch.schedule(lambda: calls.append(1), delay=1)
    assert sch.cancel(tid)
    clk.advance(1)
    assert sch.tick() == 0
    assert calls == []
    assert sch.cancel(999) is False


def test_multiple_tasks_order():
    clk = FakeClock()
    sch = Scheduler(clock=clk)
    order = []
    sch.schedule(lambda: order.append("b"), delay=3)
    sch.schedule(lambda: order.append("a"), delay=1)
    sch.schedule(lambda: order.append("c"), delay=5)
    clk.advance(10)
    assert sch.tick() == 3
    assert order == ["a", "b", "c"]


def test_invalid_args():
    sch = Scheduler(clock=FakeClock())
    with pytest.raises(ValueError):
        sch.schedule(lambda: None, delay=-1)
    with pytest.raises(ValueError):
        sch.schedule(lambda: None, interval=0)


def test_len_counts_uncancelled():
    clk = FakeClock()
    sch = Scheduler(clock=clk)
    sch.schedule(lambda: None, delay=1)
    sch.schedule(lambda: None, delay=2)
    assert len(sch) == 2
    sch.cancel(0)
    assert len(sch) == 1
