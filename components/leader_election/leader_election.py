"""Simulated bully algorithm for leader election.

Each node has a unique integer ID; the highest alive ID always becomes the leader.
An election is started by a node that suspects the current leader has failed.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Set


class Node:
    """A process in the distributed system."""

    def __init__(self, node_id: int):
        if not isinstance(node_id, int) or node_id <= 0:
            raise ValueError("node_id must be a positive integer")
        self.id = node_id
        self.alive = True
        self.leader_id: Optional[int] = None
        self.election_count = 0


class BullyCluster:
    """In-memory simulation of the bully leader-election algorithm."""

    def __init__(self, node_ids: List[int]):
        if not node_ids:
            raise ValueError("at least one node is required")
        if len(set(node_ids)) != len(node_ids):
            raise ValueError("node ids must be unique")
        if any(not isinstance(i, int) or i <= 0 for i in node_ids):
            raise ValueError("all node ids must be positive integers")
        self.nodes: Dict[int, Node] = {nid: Node(nid) for nid in node_ids}
        self._elect_highest()

    def __len__(self) -> int:
        return len(self.nodes)

    def crash(self, node_id: int) -> None:
        """Mark a node as crashed (dead)."""
        if node_id not in self.nodes:
            raise KeyError(f"node {node_id} not found")
        node = self.nodes[node_id]
        node.alive = False
        # Clear the leader if it was this node so others notice the failure.
        for n in self.nodes.values():
            if n.leader_id == node_id:
                n.leader_id = None

    def revive(self, node_id: int) -> None:
        """Bring a crashed node back to life."""
        if node_id not in self.nodes:
            raise KeyError(f"node {node_id} not found")
        self.nodes[node_id].alive = True

    def start_election(self, initiator_id: int) -> int:
        """Run the bully algorithm starting from initiator_id.

        Returns the ID of the newly elected leader (always the highest alive ID).
        """
        if initiator_id not in self.nodes:
            raise KeyError(f"node {initiator_id} not found")
        initiator = self.nodes[initiator_id]
        if not initiator.alive:
            raise ValueError("initiator must be alive")

        initiator.election_count += 1

        alive_ids = [nid for nid, node in self.nodes.items() if node.alive]
        if not alive_ids:
            raise RuntimeError("no alive nodes")

        # Outcome of the bully algorithm: the highest alive node wins.
        new_leader = max(alive_ids)

        # Announce to every alive node.
        for nid, node in self.nodes.items():
            if node.alive:
                node.leader_id = new_leader

        return new_leader

    def _elect_highest(self) -> None:
        """Initial election on construction."""
        alive = [nid for nid, n in self.nodes.items() if n.alive]
        if not alive:
            return
        leader = max(alive)
        for n in self.nodes.values():
            if n.alive:
                n.leader_id = leader

    def current_leader(self) -> Optional[int]:
        """Return the leader ID agreed upon by alive nodes, or None."""
        leaders = {
            n.leader_id
            for n in self.nodes.values()
            if n.alive and n.leader_id is not None
        }
        if not leaders:
            return None
        if len(leaders) > 1:
            return None  # inconsistent state
        return leaders.pop()

    def alive_nodes(self) -> Set[int]:
        return {nid for nid, n in self.nodes.items() if n.alive}
