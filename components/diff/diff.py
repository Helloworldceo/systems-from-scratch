"""Myers shortest-edit-script diff algorithm.

Finds a minimal sequence of insertions and deletions that turns sequence `a`
into sequence `b`. Equal runs are free (they correspond to diagonal moves in
the edit graph). The implementation follows the classic O((N+M)D) Myers
algorithm, preferring deletions when both a delete and an insert are possible
so that the resulting script tends to group changes cleanly.
"""
from __future__ import annotations

from typing import Any, List, Sequence, Tuple

Op = Tuple[str, Any]
"""One step of the edit script: ('equal'|'delete'|'insert', item)."""


def diff(a: Sequence, b: Sequence) -> List[Op]:
    """Return the shortest edit script that transforms `a` into `b`.

    The result is a list of operations that, when applied in order to `a`,
    produce `b`. Each operation is a pair `(kind, item)` where `kind` is one of
    `'equal'`, `'delete'` or `'insert'`.

    Works for any sequences of comparable items (strings, lists of lines, etc.).
    """
    n, m = len(a), len(b)
    if n == 0:
        return [("insert", item) for item in b]
    if m == 0:
        return [("delete", item) for item in a]

    # frontier[k] holds the farthest x reached on diagonal k = x - y,
    # together with the history that got there.
    frontier: dict[int, tuple[int, list[Op]]] = {1: (0, [])}

    for _d in range(n + m + 1):
        for k in range(-_d, _d + 1, 2):
            go_down = k == -_d or (
                k != _d and frontier[k - 1][0] < frontier[k + 1][0]
            )
            if go_down:
                x, history = frontier[k + 1]
            else:
                x, history = frontier[k - 1]
                x += 1
            y = x - k
            history = list(history)  # do not mutate previous diagonals

            # Record the non-diagonal step that entered this diagonal.
            if go_down and 0 < y <= m:
                history.append(("insert", b[y - 1]))
            elif not go_down and 0 < x <= n:
                history.append(("delete", a[x - 1]))

            # Snake: consume as many matching items as possible (free).
            while x < n and y < m and a[x] == b[y]:
                x += 1
                y += 1
                history.append(("equal", a[x - 1]))

            if x >= n and y >= m:
                return history

            frontier[k] = (x, history)

    raise RuntimeError("could not compute diff")  # unreachable for finite inputs


def apply_diff(a: Sequence, script: List[Op]) -> list:
    """Apply an edit script to `a` and return the resulting sequence.

    Raises ValueError if the script is inconsistent with `a`.
    """
    result: list = []
    i = 0
    for kind, item in script:
        if kind == "equal":
            if i >= len(a) or a[i] != item:
                raise ValueError("equal does not match source")
            result.append(item)
            i += 1
        elif kind == "delete":
            if i >= len(a) or a[i] != item:
                raise ValueError("delete does not match source")
            i += 1
        elif kind == "insert":
            result.append(item)
        else:
            raise ValueError(f"unknown operation {kind!r}")
    if i != len(a):
        raise ValueError("script did not consume the whole source")
    return result
