import pytest

from leader_election import BullyCluster, Node


def test_initial_leader_is_highest():
    c = BullyCluster([1, 3, 2])
    assert c.current_leader() == 3
    assert all(n.leader_id == 3 for n in c.nodes.values())
    assert c.alive_nodes() == {1, 2, 3}


def test_election_after_leader_crash():
    c = BullyCluster([1, 2, 3, 4])
    assert c.current_leader() == 4
    c.crash(4)
    assert c.current_leader() is None
    assert 4 not in c.alive_nodes()
    new = c.start_election(2)
    assert new == 3
    assert c.current_leader() == 3
    assert c.nodes[1].leader_id == 3
    assert c.nodes[2].leader_id == 3
    assert c.nodes[3].leader_id == 3
    assert c.nodes[4].leader_id is None


def test_lower_node_starts_election_higher_wins():
    c = BullyCluster([5, 10, 15])
    c.crash(15)
    leader = c.start_election(5)
    assert leader == 10
    assert c.nodes[5].election_count == 1
    assert c.current_leader() == 10


def test_no_higher_nodes_initiator_wins():
    c = BullyCluster([1, 2, 3])
    c.crash(3)
    c.crash(2)
    leader = c.start_election(1)
    assert leader == 1
    assert c.current_leader() == 1
    assert c.nodes[1].election_count == 1


def test_revive_and_re_election():
    c = BullyCluster([1, 2])
    c.crash(2)
    c.start_election(1)
    assert c.current_leader() == 1
    c.revive(2)
    assert c.alive_nodes() == {1, 2}
    # Higher node is alive again; new election elects it.
    leader = c.start_election(1)
    assert leader == 2
    assert c.current_leader() == 2


def test_single_node():
    c = BullyCluster([42])
    assert c.current_leader() == 42
    assert len(c) == 1
    # Crashing the only node clears the leader.
    c.crash(42)
    assert c.current_leader() is None
    with pytest.raises(ValueError):
        c.start_election(42)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        BullyCluster([])
    with pytest.raises(ValueError):
        BullyCluster([1, 1])
    with pytest.raises(ValueError):
        BullyCluster([0, 1])
    with pytest.raises(ValueError):
        BullyCluster([-5])
    with pytest.raises(ValueError):
        Node(-1)
    with pytest.raises(ValueError):
        Node(0)
    c = BullyCluster([1, 2])
    with pytest.raises(KeyError):
        c.crash(99)
    with pytest.raises(KeyError):
        c.start_election(99)
    with pytest.raises(KeyError):
        c.revive(99)
