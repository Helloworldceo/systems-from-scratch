import pytest

from two_phase_commit import Coordinator, Decision, Participant, Vote


def test_all_yes_commits():
    participants = [
        Participant(1, Vote.YES),
        Participant(2, Vote.YES),
        Participant(3, Vote.YES),
    ]
    coord = Coordinator(participants)
    assert coord.execute() == Decision.COMMIT
    assert coord.decision == Decision.COMMIT
    for p in participants:
        assert p.decision == Decision.COMMIT
        assert p.prepared is True
        assert "commit" in p.log


def test_one_no_aborts():
    participants = [
        Participant(1, Vote.YES),
        Participant(2, Vote.NO),
        Participant(3, Vote.YES),
    ]
    coord = Coordinator(participants)
    assert coord.execute() == Decision.ABORT
    for p in participants:
        assert p.decision == Decision.ABORT
    # The one that voted no was not prepared
    assert participants[1].prepared is False
    assert participants[0].prepared is True


def test_single_participant_commit():
    p = Participant(1, Vote.YES)
    coord = Coordinator([p])
    assert coord.execute() == Decision.COMMIT
    assert p.decision == Decision.COMMIT
    assert len(coord) == 1


def test_single_participant_abort():
    p = Participant(1, Vote.NO)
    coord = Coordinator([p])
    assert coord.execute() == Decision.ABORT
    assert p.decision == Decision.ABORT
    assert p.prepared is False


def test_logs_contain_phases():
    participants = [Participant(1, Vote.YES), Participant(2, Vote.YES)]
    coord = Coordinator(participants)
    coord.execute()
    assert any(line.startswith("prepare:") for line in coord.log)
    assert any(line.startswith("commit:") for line in coord.log)
    assert coord.log[-1] == "decision:commit"


def test_invalid_inputs():
    with pytest.raises(ValueError):
        Participant(0)
    with pytest.raises(ValueError):
        Participant(-1)
    with pytest.raises(ValueError):
        Participant(1, "yes")  # type: ignore
    with pytest.raises(ValueError):
        Coordinator([])
    with pytest.raises(ValueError):
        Coordinator([Participant(1), Participant(1)])
    coord = Coordinator([Participant(1)])
    with pytest.raises(KeyError):
        coord.get_participant(99)


def test_cannot_commit_without_yes():
    p = Participant(1, Vote.NO)
    p.prepare()
    with pytest.raises(RuntimeError):
        p.commit()
