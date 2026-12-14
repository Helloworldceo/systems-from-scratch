# Gossip membership protocol

**Category:** Distributed systems · **Added:** 2026-12-14

## Problem
Maintain a consistent view of which nodes are alive in a cluster without a central
coordinator or hard-coded membership list. Nodes must discover joins and detect
failures through peer-to-peer communication.

## Design
Each `Node` keeps a membership map (`node_id -> last-seen timestamp`).

- `update_self` refreshes the node's own heartbeat.
- `merge` keeps the freshest timestamp for every known peer.
- `gossip_with` performs a bidirectional exchange so both sides receive the union
  of the freshest data.

`GossipCluster` simulates the cluster:

- `step` makes every node contact one random peer (RNG is injectable for tests).
- `alive_members` filters the map by a configurable timeout.
- `has_converged` reports when every surviving node sees the same alive set.

| Operation | Time | Space |
|---|---|---|
| gossip exchange | O(m) | O(m) per node |
| step (n nodes) | O(n · m) | O(n · m) |
| alive check | O(m) | — |

where *m* is the current membership size.

## Trade-offs
- Gossip scales well and is robust to partial failures, but convergence is
  probabilistic and can be slow in large clusters (fanout and interval are tunable).
- Simple timestamp merge is eventually consistent; it does not handle Byzantine
  behaviour or network partitions that heal after long divergence.
- In a real system the transport would be UDP or TCP; here the exchange is
  in-process so tests stay deterministic and network-free.
- Clock is injectable so failure-detection tests never sleep.

## Used in
Cassandra, Consul, Serf, Redis Cluster, Amazon Dynamo-style systems, and most
modern membership and failure-detection layers.
