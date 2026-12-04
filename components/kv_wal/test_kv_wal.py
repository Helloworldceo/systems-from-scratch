import json
import os
import tempfile

import pytest

from kv_wal import KVStore


def test_put_get_delete():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "wal.log")
        store = KVStore(path)
        store.put("a", 1)
        store.put("b", "hello")
        assert store.get("a") == 1
        assert store.get("b") == "hello"
        assert store.get("missing") is None
        assert store.delete("a") is True
        assert "a" not in store
        assert store.delete("a") is False
        store.close()


def test_recovery_after_reopen():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "wal.log")
        store = KVStore(path)
        store.put("x", 10)
        store.put("y", [1, 2, 3])
        store.delete("x")
        store.close()

        # Re-open: should replay the log
        store2 = KVStore(path)
        assert store2.get("x") is None
        assert store2.get("y") == [1, 2, 3]
        assert len(store2) == 1
        store2.close()


def test_overwrite_and_complex_values():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "wal.log")
        store = KVStore(path)
        store.put("k", {"nested": True})
        store.put("k", 42)
        assert store.get("k") == 42
        store.close()

        store2 = KVStore(path)
        assert store2.get("k") == 42
        store2.close()


def test_empty_and_missing_file():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "new.log")
        store = KVStore(path)
        assert len(store) == 0
        assert store.keys() == []
        store.put("only", None)
        assert store.get("only") is None
        store.close()


def test_corrupt_lines_are_skipped():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "wal.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("not json\n")
            f.write(json.dumps({"op": "put", "key": "good", "value": 99}) + "\n")
            f.write("{\n")  # truncated
            f.write(json.dumps({"op": "del", "key": "good"}) + "\n")
        store = KVStore(path)
        assert "good" not in store
        store.close()


def test_invalid_key():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "wal.log")
        store = KVStore(path)
        with pytest.raises(ValueError):
            store.put("", 1)
        with pytest.raises(ValueError):
            store.put(123, 1)  # type: ignore[arg-type]
        store.close()
