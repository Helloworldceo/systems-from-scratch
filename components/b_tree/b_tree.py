"""B-tree index for ordered key-value storage with O(log n) operations.

A B-tree of minimum degree t keeps all leaves at the same level and nodes
between t-1 and 2t-1 keys, so height stays small even for large datasets.
"""
from __future__ import annotations

from typing import Generic, Iterator, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class _Node(Generic[K, V]):
    __slots__ = ("keys", "values", "children", "leaf")

    def __init__(self, leaf: bool = True):
        self.keys: list[K] = []
        self.values: list[V] = []
        self.children: list[_Node[K, V]] = []
        self.leaf = leaf


class BTree(Generic[K, V]):
    """B-tree of minimum degree `t` (t >= 2)."""

    def __init__(self, t: int = 3):
        if t < 2:
            raise ValueError("minimum degree t must be >= 2")
        self.t = t
        self.root = _Node[K, V](leaf=True)
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def __contains__(self, key: K) -> bool:
        return self.get(key) is not None

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        node = self._search(self.root, key)
        if node is None:
            return default
        i = node.keys.index(key)
        return node.values[i]

    def put(self, key: K, value: V) -> None:
        root = self.root
        if len(root.keys) == 2 * self.t - 1:
            new_root = _Node[K, V](leaf=False)
            new_root.children.append(root)
            self._split_child(new_root, 0)
            self.root = new_root
        self._insert_non_full(self.root, key, value)

    def delete(self, key: K) -> bool:
        existed = self.get(key) is not None
        if not existed:
            return False
        self._delete(self.root, key)
        self._size -= 1
        if not self.root.leaf and not self.root.keys:
            self.root = self.root.children[0]
        return True

    def keys(self) -> list[K]:
        return list(self._iter_keys(self.root))

    def items(self) -> list[tuple[K, V]]:
        return list(self._iter_items(self.root))

    def _search(self, node: _Node[K, V], key: K) -> Optional[_Node[K, V]]:
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if i < len(node.keys) and key == node.keys[i]:
            return node
        if node.leaf:
            return None
        return self._search(node.children[i], key)

    def _insert_non_full(self, node: _Node[K, V], key: K, value: V) -> None:
        i = len(node.keys) - 1
        if node.leaf:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            if i >= 0 and key == node.keys[i]:
                node.values[i] = value
                return
            i += 1
            node.keys.insert(i, key)
            node.values.insert(i, value)
            self._size += 1
        else:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            i += 1
            if i < len(node.keys) and key == node.keys[i]:
                node.values[i] = value
                return
            if len(node.children[i].keys) == 2 * self.t - 1:
                self._split_child(node, i)
                if key > node.keys[i]:
                    i += 1
                elif key == node.keys[i]:
                    node.values[i] = value
                    return
            self._insert_non_full(node.children[i], key, value)

    def _split_child(self, parent: _Node[K, V], i: int) -> None:
        t = self.t
        child = parent.children[i]
        new_node = _Node[K, V](leaf=child.leaf)
        mid = t - 1
        parent.keys.insert(i, child.keys[mid])
        parent.values.insert(i, child.values[mid])
        parent.children.insert(i + 1, new_node)
        new_node.keys = child.keys[mid + 1 :]
        new_node.values = child.values[mid + 1 :]
        child.keys = child.keys[:mid]
        child.values = child.values[:mid]
        if not child.leaf:
            new_node.children = child.children[mid + 1 :]
            child.children = child.children[: mid + 1]

    def _delete(self, node: _Node[K, V], key: K) -> None:
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if i < len(node.keys) and key == node.keys[i]:
            if node.leaf:
                del node.keys[i]
                del node.values[i]
                return
            if len(node.children[i].keys) >= self.t:
                pred_k, pred_v = self._max(node.children[i])
                node.keys[i], node.values[i] = pred_k, pred_v
                self._delete(node.children[i], pred_k)
                return
            if len(node.children[i + 1].keys) >= self.t:
                succ_k, succ_v = self._min(node.children[i + 1])
                node.keys[i], node.values[i] = succ_k, succ_v
                self._delete(node.children[i + 1], succ_k)
                return
            self._merge(node, i)
            self._delete(node.children[i], key)
            return
        if node.leaf:
            return
        if len(node.children[i].keys) == self.t - 1:
            self._fill(node, i)
            # Key may have shifted after fill/merge
            if i < len(node.keys) and key == node.keys[i]:
                self._delete(node, key)
                return
            if i > len(node.keys):
                i -= 1
        self._delete(node.children[i], key)

    def _fill(self, node: _Node[K, V], i: int) -> None:
        if i > 0 and len(node.children[i - 1].keys) >= self.t:
            self._borrow_from_prev(node, i)
        elif i < len(node.children) - 1 and len(node.children[i + 1].keys) >= self.t:
            self._borrow_from_next(node, i)
        else:
            if i < len(node.children) - 1:
                self._merge(node, i)
            else:
                self._merge(node, i - 1)

    def _borrow_from_prev(self, node: _Node[K, V], i: int) -> None:
        child = node.children[i]
        sibling = node.children[i - 1]
        child.keys.insert(0, node.keys[i - 1])
        child.values.insert(0, node.values[i - 1])
        if not child.leaf:
            child.children.insert(0, sibling.children.pop())
        node.keys[i - 1] = sibling.keys.pop()
        node.values[i - 1] = sibling.values.pop()

    def _borrow_from_next(self, node: _Node[K, V], i: int) -> None:
        child = node.children[i]
        sibling = node.children[i + 1]
        child.keys.append(node.keys[i])
        child.values.append(node.values[i])
        if not child.leaf:
            child.children.append(sibling.children.pop(0))
        node.keys[i] = sibling.keys.pop(0)
        node.values[i] = sibling.values.pop(0)

    def _merge(self, node: _Node[K, V], i: int) -> None:
        child = node.children[i]
        sibling = node.children.pop(i + 1)
        child.keys.append(node.keys.pop(i))
        child.values.append(node.values.pop(i))
        child.keys.extend(sibling.keys)
        child.values.extend(sibling.values)
        if not child.leaf:
            child.children.extend(sibling.children)

    def _min(self, node: _Node[K, V]) -> tuple[K, V]:
        while not node.leaf:
            node = node.children[0]
        return node.keys[0], node.values[0]

    def _max(self, node: _Node[K, V]) -> tuple[K, V]:
        while not node.leaf:
            node = node.children[-1]
        return node.keys[-1], node.values[-1]

    def _iter_keys(self, node: _Node[K, V]) -> Iterator[K]:
        if node.leaf:
            yield from node.keys
            return
        for i, k in enumerate(node.keys):
            yield from self._iter_keys(node.children[i])
            yield k
        yield from self._iter_keys(node.children[-1])

    def _iter_items(self, node: _Node[K, V]) -> Iterator[tuple[K, V]]:
        if node.leaf:
            yield from zip(node.keys, node.values)
            return
        for i, (k, v) in enumerate(zip(node.keys, node.values)):
            yield from self._iter_items(node.children[i])
            yield k, v
        yield from self._iter_items(node.children[-1])
