"""Simulated Two-Phase Commit (2PC).

A coordinator coordinates a transaction across multiple participants.
Phase 1 (prepare): ask every participant to vote yes or no.
Phase 2 (decision): if all voted yes, commit; otherwise abort.
Communication is instantaneous and reliable (in-process simulation).
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Callable, Dict, List, Optional


class Vote(Enum):
    YES = "yes"
    NO = "no"


class Decision(Enum):
    COMMIT = "commit"
    ABORT = "abort"


class Participant:
    """A participant in a 2PC transaction."""

    def __init__(
        self,
        participant_id: int,
        vote: Vote = Vote.YES,
    ):
        if not isinstance(participant_id, int) or participant_id <= 0:
            raise ValueError("participant_id must be a positive integer")
        if not isinstance(vote, Vote):
            raise ValueError("vote must be a Vote enum")
        self.id = participant_id
        self._vote = vote
        self.prepared: bool = False
        self.decision: Optional[Decision] = None
        self.log: List[str] = []

    def prepare(self) -> Vote:
        """Vote on the transaction. Called by the coordinator in phase 1."""
        self.prepared = self._vote == Vote.YES
        self.log.append(f"prepare:{self._vote.value}")
        return self._vote

    def commit(self) -> None:
        """Apply the commit decision."""
        if not self.prepared:
            raise RuntimeError("cannot commit a participant that did not vote yes")
        self.decision = Decision.COMMIT
        self.log.append("commit")

    def abort(self) -> None:
        """Apply the abort decision."""
        self.decision = Decision.ABORT
        self.log.append("abort")


class Coordinator:
    """Coordinates a 2PC transaction across participants."""

    def __init__(self, participants: List[Participant]):
        if not participants:
            raise ValueError("at least one participant is required")
        ids = [p.id for p in participants]
        if len(set(ids)) != len(ids):
            raise ValueError("participant ids must be unique")
        self.participants: Dict[int, Participant] = {p.id: p for p in participants}
        self.decision: Optional[Decision] = None
        self.log: List[str] = []

    def __len__(self) -> int:
        return len(self.participants)

    def execute(self) -> Decision:
        """Run the full two-phase commit protocol and return the decision."""
        # Phase 1: prepare
        votes: Dict[int, Vote] = {}
        for pid, participant in self.participants.items():
            vote = participant.prepare()
            votes[pid] = vote
            self.log.append(f"prepare:{pid}:{vote.value}")

        # Phase 2: decide
        all_yes = all(v == Vote.YES for v in votes.values())
        if all_yes:
            decision = Decision.COMMIT
            for pid, participant in self.participants.items():
                participant.commit()
                self.log.append(f"commit:{pid}")
        else:
            decision = Decision.ABORT
            for pid, participant in self.participants.items():
                participant.abort()
                self.log.append(f"abort:{pid}")

        self.decision = decision
        self.log.append(f"decision:{decision.value}")
        return decision

    def get_participant(self, participant_id: int) -> Participant:
        if participant_id not in self.participants:
            raise KeyError(f"participant {participant_id} not found")
        return self.participants[participant_id]
