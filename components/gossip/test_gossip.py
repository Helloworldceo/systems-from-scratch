import random

import pytest

from gossip import GossipCluster, Node


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, seconds: float):
        self.t += seconds


def test_node_starts_knowing_itself():
    clk = FakeClock()
    n = Node("a", clock=clk, timeout=10)
    assert n.alive_members() == {"a"}


def test_two_nodes_converge_after_gossip():
    clk = FakeClock()
    a = Node("a", clock=clk, timeout=10)
    b = Node("b", clock=clk, timeout=10)
    a.gossip_with(b)
    assert a.alive_members() == {"a", "b"}
    assert b.alive_members() == {"a", "b"}


def test_cluster_converges_with_seeded_rng():
    clk = FakeClock()
    rng = random.Random(42)
    cluster = GossipCluster(["n1", "n2", "n3", "n4"], clock=clk, timeout=30, rng=rng)
    assert not cluster.has_converged()
    for _ in range(10):
        cluster.step()
    assert cluster.has_converged()
    views = cluster.all_views()
    expected = {"n1", "n2", "n3", "n4"}
    assert all(v == expected for v in views.values())


def test_failure_detection_after_timeout():
    clk = FakeClock()
    rng = random.Random(1)
    cluster = GossipCluster(["alive", "crashed"], clock=clk, timeout=5, rng=rng)
    cluster.step()  # exchange
    assert cluster.has_converged()
    # Crash one node and advance past timeout
    cluster.remove_node("crashed")
    clk.advance(6)
    # Remaining node should eventually drop the crashed one once its view ages out
    remaining = cluster.nodes["alive"]
    # Force a self-update and check
    remaining.update_self()
    assert remaining.alive_members() == {"alive"}


def test_add_and_remove_node():
    clk = FakeClock()
    cluster = GossipCluster(["a"], clock=clk, timeout=10)
    cluster.add_node("b")
    assert len(cluster) == 2
    cluster.nodes["a"].gossip_with(cluster.nodes["b"])
    assert cluster.nodes["a"].alive_members() == {"a", "b"}
    cluster.remove_node("b")
    assert "b" not in cluster.nodes


def test_invalid_inputs():
    with pytest.raises(ValueError):
        Node("")
    with pytest.raises(ValueError):
        Node("x", timeout=0)
    with pytest.raises(ValueError):
        GossipCluster([])
    with pytest.raises(ValueError):
        GossipCluster(["a", "a"])
    clk = FakeClock()
    cluster = GossipCluster(["a"], clock=clk)
    with pytest.raises(ValueError):
        cluster.add_node("a")
    with pytest.raises(KeyError):
        cluster.remove_node("missing")
