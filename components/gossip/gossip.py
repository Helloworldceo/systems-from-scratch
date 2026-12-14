"""Simulated gossip membership protocol.

Nodes periodically exchange membership lists (with heartbeat timestamps)
with random peers. The cluster converges on membership without a coordinator.
Failure detection uses a configurable timeout on last-seen timestamps.
"""
from __future__ import annotations

import random
import time
from typing import Callable, Dict, List, Optional, Set

Clock = Callable[[], float]


class Node:
    """A single participant in the gossip cluster."""

    def __init__(self, node_id: str, clock: Clock = time.monotonic, timeout: float = 5.0):
        if not node_id:
            raise ValueError("node_id must be non-empty")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.id = node_id
        self._clock = clock
        self.timeout = timeout
        # node_id -> last-seen timestamp
        self.membership: Dict[str, float] = {node_id: clock()}

    def update_self(self) -> None:
        """Refresh this node's own heartbeat."""
        self.membership[self.id] = self._clock()

    def merge(self, other: Dict[str, float]) -> None:
        """Merge another membership view, keeping the freshest timestamps."""
        for nid, ts in other.items():
            if nid not in self.membership or ts > self.membership[nid]:
                self.membership[nid] = ts

    def gossip_with(self, peer: Node) -> None:
        """Bidirectional exchange of membership lists."""
        self.update_self()
        peer.update_self()
        # Exchange copies so both see the union of freshest data.
        self_view = dict(self.membership)
        peer_view = dict(peer.membership)
        self.merge(peer_view)
        peer.merge(self_view)

    def alive_members(self, now: Optional[float] = None) -> Set[str]:
        """Return the set of members whose last-seen is within the timeout."""
        now = self._clock() if now is None else now
        return {nid for nid, ts in self.membership.items() if now - ts <= self.timeout}


class GossipCluster:
    """In-memory simulation of a gossip-based membership cluster."""

    def __init__(
        self,
        node_ids: List[str],
        clock: Clock = time.monotonic,
        timeout: float = 5.0,
        rng: Optional[random.Random] = None,
    ):
        if not node_ids:
            raise ValueError("at least one node is required")
        if len(set(node_ids)) != len(node_ids):
            raise ValueError("node ids must be unique")
        self._clock = clock
        self.timeout = timeout
        self.nodes: Dict[str, Node] = {
            nid: Node(nid, clock, timeout) for nid in node_ids
        }
        self._rng = rng if rng is not None else random.Random()

    def __len__(self) -> int:
        return len(self.nodes)

    def add_node(self, node_id: str) -> None:
        if node_id in self.nodes:
            raise ValueError(f"node {node_id!r} already exists")
        self.nodes[node_id] = Node(node_id, self._clock, self.timeout)

    def remove_node(self, node_id: str) -> None:
        """Simulate a crash or graceful leave by removing the node."""
        if node_id not in self.nodes:
            raise KeyError(f"node {node_id!r} not found")
        del self.nodes[node_id]

    def step(self) -> None:
        """One gossip round: every node contacts one random peer."""
        ids = list(self.nodes.keys())
        if len(ids) < 2:
            return
        for nid in ids:
            others = [x for x in ids if x != nid]
            peer_id = self._rng.choice(others)
            self.nodes[nid].gossip_with(self.nodes[peer_id])

    def all_views(self) -> Dict[str, Set[str]]:
        """Current alive-member set as seen by each node."""
        return {nid: node.alive_members() for nid, node in self.nodes.items()}

    def has_converged(self) -> bool:
        """True when every node sees the same set of alive members."""
        views = list(self.all_views().values())
        if not views:
            return True
        return all(v == views[0] for v in views)
