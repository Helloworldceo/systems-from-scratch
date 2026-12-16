import pytest

from raft_lite import RaftCluster, RaftNode, Role


def test_initial_state():
    c = RaftCluster([1, 2, 3])
    assert len(c) == 3
    assert c.leader_id is None
    for n in c.nodes.values():
        assert n.role == Role.FOLLOWER
        assert n.current_term == 0
        assert n.commit_index == 0
        assert len(n.log) == 1


def test_election_elects_leader():
    c = RaftCluster([1, 2, 3])
    leader = c.start_election(2)
    assert leader == 2
    assert c.leader_id == 2
    assert c.nodes[2].role == Role.LEADER
    assert c.nodes[1].role == Role.FOLLOWER
    assert c.nodes[3].role == Role.FOLLOWER
    assert all(n.current_term == 1 for n in c.nodes.values())
    assert all(n.leader_id == 2 for n in c.nodes.values())


def test_propose_replicates_and_commits():
    c = RaftCluster([1, 2, 3])
    c.start_election(1)
    idx = c.propose("set x=1")
    assert idx == 1
    for nid in (1, 2, 3):
        assert c.committed_commands(nid) == ["set x=1"]
        assert c.nodes[nid].commit_index == 1
        assert c.nodes[nid].log[1].command == "set x=1"
        assert c.nodes[nid].log[1].term == 1


def test_multiple_commands():
    c = RaftCluster([1, 2, 3, 4, 5])
    c.start_election(3)
    c.propose("a")
    c.propose("b")
    c.propose("c")
    expected = ["a", "b", "c"]
    for nid in c.nodes:
        assert c.committed_commands(nid) == expected
        assert c.nodes[nid].commit_index == 3


def test_no_leader_cannot_propose():
    c = RaftCluster([1, 2])
    with pytest.raises(RuntimeError):
        c.propose("x")


def test_reelection_after_new_term():
    c = RaftCluster([1, 2, 3])
    c.start_election(1)
    c.propose("first")
    # New election with higher term
    leader2 = c.start_election(2)
    assert leader2 == 2
    assert c.nodes[2].current_term == 2
    assert c.leader_id == 2
    idx = c.propose("second")
    assert idx == 2
    assert c.committed_commands(2) == ["first", "second"]


def test_invalid_inputs():
    with pytest.raises(ValueError):
        RaftCluster([])
    with pytest.raises(ValueError):
        RaftCluster([1, 1])
    with pytest.raises(ValueError):
        RaftCluster([0, 1])
    with pytest.raises(ValueError):
        RaftCluster([-1])
    with pytest.raises(ValueError):
        RaftNode(0)
    c = RaftCluster([1, 2])
    with pytest.raises(KeyError):
        c.start_election(99)
    with pytest.raises(KeyError):
        c.committed_commands(99)
    with pytest.raises(KeyError):
        c.get_log(99)


def test_single_node():
    c = RaftCluster([7])
    assert c.start_election(7) == 7
    assert c.leader_id == 7
    idx = c.propose("solo")
    assert idx == 1
    assert c.committed_commands(7) == ["solo"]
