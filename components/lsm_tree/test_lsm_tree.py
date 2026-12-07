import pytest

from lsm_tree import LSMTree


def test_put_get_and_missing():
    db = LSMTree(memtable_limit=10)
    db.put("a", 1)
    db.put("b", 2)
    assert db.get("a") == 1
    assert db.get("missing") is None
    assert db.get("missing", 0) == 0


def test_update_and_delete():
    db = LSMTree(memtable_limit=10)
    db.put("a", 1)
    db.put("a", 2)
    assert db.get("a") == 2
    db.delete("a")
    assert db.get("a") is None
    assert db.scan() == []


def test_flush_moves_data_to_sstable():
    db = LSMTree(memtable_limit=2)
    db.put("a", 1)
    db.put("b", 2)          # triggers flush
    assert db._mem == []
    assert len(db._sstables) == 1
    assert db.get("a") == 1
    assert db.get("b") == 2


def test_read_sees_newest_value_across_tables():
    db = LSMTree(memtable_limit=2)
    db.put("a", 1)
    db.put("b", 2)          # flush 1
    db.put("a", 10)
    db.put("c", 3)          # flush 2
    assert db.get("a") == 10
    assert db.get("b") == 2
    assert db.get("c") == 3


def test_compaction_drops_tombstones_and_keeps_latest():
    db = LSMTree(memtable_limit=2)
    db.put("a", 1)
    db.put("b", 2)          # flush
    db.delete("a")
    db.put("b", 20)         # flush
    db.compact()
    assert len(db._sstables) == 1
    assert db.scan() == [("b", 20)]
    assert db.get("a") is None


def test_scan_is_sorted_and_includes_memtable():
    db = LSMTree(memtable_limit=10)
    db.put("c", 3)
    db.put("a", 1)
    db.put("b", 2)
    assert db.scan() == [("a", 1), ("b", 2), ("c", 3)]


def test_invalid_limit():
    with pytest.raises(ValueError):
        LSMTree(memtable_limit=0)
