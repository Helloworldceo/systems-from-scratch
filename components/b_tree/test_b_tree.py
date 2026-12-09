import pytest

from b_tree import BTree


def test_put_get_basic():
    bt = BTree(t=2)
    bt.put(1, "a")
    bt.put(2, "b")
    assert bt.get(1) == "a"
    assert bt.get(2) == "b"
    assert bt.get(3) is None
    assert bt.get(3, "missing") == "missing"
    assert len(bt) == 2


def test_update_existing_key():
    bt = BTree()
    bt.put("x", 1)
    bt.put("x", 10)
    assert bt.get("x") == 10
    assert len(bt) == 1


def test_keys_are_sorted_after_inserts_and_splits():
    bt = BTree(t=2)
    for k in [5, 1, 3, 9, 7, 2, 8, 4, 6, 0]:
        bt.put(k, k * 10)
    assert bt.keys() == list(range(10))
    assert [v for _, v in bt.items()] == [k * 10 for k in range(10)]


def test_delete_leaf_and_internal():
    bt = BTree(t=2)
    for k in range(20):
        bt.put(k, k)
    assert bt.delete(5) is True
    assert bt.delete(5) is False
    assert 5 not in bt
    assert bt.delete(15) is True
    assert bt.keys() == [k for k in range(20) if k not in (5, 15)]
    assert len(bt) == 18


def test_delete_all_and_empty():
    bt = BTree(t=3)
    keys = list(range(30))
    for k in keys:
        bt.put(k, str(k))
    for k in keys:
        assert bt.delete(k) is True
    assert len(bt) == 0
    assert bt.keys() == []
    assert bt.get(0) is None


def test_invalid_degree():
    with pytest.raises(ValueError):
        BTree(t=1)
    with pytest.raises(ValueError):
        BTree(t=0)
