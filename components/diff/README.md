# Diff (Myers)

**Category:** Tooling · **Added:** 2026-12-20

## Problem
Given two sequences (files, lists of lines, strings, …), produce the shortest
edit script that turns the first into the second: a minimal list of deletions and
insertions, with unchanged runs left implicit.

## Design
Myers' algorithm searches the edit graph whose axes are the two sequences.
A rightward step is a deletion, a downward step is an insertion, and a diagonal
step (when the items match) is free. The shortest path from (0,0) to (N,M)
is exactly a shortest edit script.

The implementation keeps a frontier of the farthest point reached on each
diagonal \(k = x - y\), together with the history that produced it. It prefers
a deletion when both a deletion and an insertion would reach the same diagonal,
which tends to produce the familiar “deletes then inserts” shape. Matching
runs (“snakes”) are consumed greedily.

| Operation | Time | Space |
|---|---|---|
| diff | O((N+M)·D) | O((N+M)·D) worst-case (history copies) |
| apply_diff | O(N+M) | O(N+M) |

D is the length of the shortest edit script (number of inserts + deletes).

## Trade-offs
- Optimal in the number of edits; other algorithms (patience, histogram) can
  produce more human-readable diffs on structured text at the cost of a few
  extra edits.
- The history-copying approach is simple and correct but uses more memory than
  the linear-space divide-and-conquer variant of Myers. For typical source
  files D is small, so the cost is acceptable.
- Equality is the default `==`; for custom objects supply sequences of
  already-normalized tokens.

## Used in
`git diff`, `diff`, `patch`, code-review tools, document versioning, DNA
sequence alignment (the same dynamic-programming idea underlies edit distance).
