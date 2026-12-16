"""Simplified simulated Raft log replication.

A single-process simulation of Raft's leader election and log replication.
A candidate requests votes; a majority elects a leader. The leader appends
commands to its log and replicates them to followers. An entry is committed
once a majority of nodes have it.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional


class Role(Enum):
    FOLLOWER = "follower"
    CANDIDATE = "candidate"
    LEADER = "leader"


@dataclass(frozen=True)
class LogEntry:
    term: int
    command: Any


class RaftNode:
    """A single Raft replica."""

    def __init__(self, node_id: int):
        if not isinstance(node_id, int) or node_id <= 0:
            raise ValueError("node_id must be a positive integer")
        self.id = node_id
        self.current_term = 0
        self.voted_for: Optional[int] = None
        self.log: List[LogEntry] = [LogEntry(0, None)]  # dummy entry at index 0
        self.commit_index = 0
        self.role = Role.FOLLOWER
        self.leader_id: Optional[int] = None

    @property
    def last_log_index(self) -> int:
        return len(self.log) - 1

    @property
    def last_log_term(self) -> int:
        return self.log[-1].term


class RaftCluster:
    """In-memory simulation of Raft leader election and log replication."""

    def __init__(self, node_ids: List[int]):
        if not node_ids:
            raise ValueError("at least one node is required")
        if len(set(node_ids)) != len(node_ids):
            raise ValueError("node ids must be unique")
        if any(not isinstance(i, int) or i <= 0 for i in node_ids):
            raise ValueError("all node ids must be positive integers")
        self.nodes: Dict[int, RaftNode] = {nid: RaftNode(nid) for nid in node_ids}
        self.leader_id: Optional[int] = None

    def __len__(self) -> int:
        return len(self.nodes)

    def start_election(self, candidate_id: int) -> Optional[int]:
        """Run a simulated election started by candidate_id.

        Increments the candidate's term and collects votes. Returns the
        elected leader's id if a majority votes for it, otherwise None.
        """
        if candidate_id not in self.nodes:
            raise KeyError(f"node {candidate_id} not found")
        candidate = self.nodes[candidate_id]
        candidate.current_term += 1
        candidate.role = Role.CANDIDATE
        candidate.voted_for = candidate_id
        term = candidate.current_term

        votes = 1  # candidate votes for itself
        for nid, node in self.nodes.items():
            if nid == candidate_id:
                continue
            # Update term if candidate is ahead
            if node.current_term < term:
                node.current_term = term
                node.voted_for = None
                node.role = Role.FOLLOWER
                node.leader_id = None
            # Grant vote if eligible and log is at least as up-to-date
            if (node.voted_for is None or node.voted_for == candidate_id) and self._is_log_up_to_date(candidate, node):
                node.voted_for = candidate_id
                votes += 1

        majority = len(self.nodes) // 2 + 1
        if votes >= majority:
            self._become_leader(candidate)
            return candidate_id
        candidate.role = Role.FOLLOWER
        return None

    def _is_log_up_to_date(self, cand: RaftNode, voter: RaftNode) -> bool:
        if cand.last_log_term > voter.last_log_term:
            return True
        return cand.last_log_term == voter.last_log_term and cand.last_log_index >= voter.last_log_index

    def _become_leader(self, node: RaftNode) -> None:
        node.role = Role.LEADER
        self.leader_id = node.id
        for n in self.nodes.values():
            if n.current_term == node.current_term:
                n.leader_id = node.id
                if n is not node:
                    n.role = Role.FOLLOWER

    def propose(self, command: Any) -> int:
        """Leader appends a command and replicates it to the cluster.

        Returns the log index of the new entry. The entry is committed if a
        majority of nodes store it.
        """
        if self.leader_id is None:
            raise RuntimeError("no leader elected")
        leader = self.nodes[self.leader_id]
        if leader.role != Role.LEADER:
            raise RuntimeError("current leader is not in the leader role")

        entry = LogEntry(leader.current_term, command)
        leader.log.append(entry)
        index = leader.last_log_index

        # Simulate AppendEntries: followers with matching term copy the entry
        # when their log is consistent up to the previous index.
        replicated = 1  # the leader
        for nid, follower in self.nodes.items():
            if nid == leader.id:
                continue
            if follower.current_term == leader.current_term and len(follower.log) == index:
                follower.log.append(entry)
                replicated += 1

        majority = len(self.nodes) // 2 + 1
        if replicated >= majority:
            for n in self.nodes.values():
                if n.current_term == leader.current_term and n.last_log_index >= index:
                    n.commit_index = index

        return index

    def committed_commands(self, node_id: int) -> List[Any]:
        """Return the commands that have been committed on the given node."""
        if node_id not in self.nodes:
            raise KeyError(f"node {node_id} not found")
        node = self.nodes[node_id]
        return [e.command for e in node.log[1 : node.commit_index + 1]]

    def get_log(self, node_id: int) -> List[LogEntry]:
        """Return a copy of the node's log."""
        if node_id not in self.nodes:
            raise KeyError(f"node {node_id} not found")
        return list(self.nodes[node_id].log)
