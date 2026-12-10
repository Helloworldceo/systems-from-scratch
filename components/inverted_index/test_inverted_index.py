import pytest

from inverted_index import InvertedIndex, tokenize


def test_tokenize_basic():
    assert tokenize("Hello, World! 123") == ["hello", "world", "123"]
    assert tokenize("") == []
    assert tokenize("!!!") == []


def test_add_and_search_and():
    idx = InvertedIndex()
    idx.add("d1", "the quick brown fox")
    idx.add("d2", "the lazy dog")
    idx.add("d3", "quick brown dogs")
    assert idx.search("quick brown") == ["d1", "d3"]
    assert idx.search("the") == ["d1", "d2"]
    assert idx.search("missing") == []


def test_search_or_and_empty():
    idx = InvertedIndex()
    idx.add("a", "apple banana")
    idx.add("b", "banana cherry")
    assert idx.search("apple cherry", operator="or") == ["a", "b"]
    assert idx.search("") == []
    assert idx.search("   ") == []


def test_remove_and_readd():
    idx = InvertedIndex()
    idx.add("x", "hello world")
    assert idx.search("hello") == ["x"]
    assert idx.remove("x") is True
    assert idx.remove("x") is False
    assert idx.search("hello") == []
    assert len(idx) == 0
    idx.add("x", "hello again")
    assert idx.search("hello") == ["x"]
    assert idx.search("world") == []


def test_document_count_and_contains():
    idx = InvertedIndex()
    idx.add("1", "cat dog")
    idx.add("2", "dog bird")
    assert idx.document_count_for("dog") == 2
    assert idx.document_count_for("cat") == 1
    assert idx.document_count_for("missing") == 0
    assert idx.contains_term("dog")
    assert not idx.contains_term("missing")


def test_invalid_inputs():
    idx = InvertedIndex()
    with pytest.raises(ValueError):
        idx.add("", "text")
    with pytest.raises(ValueError):
        idx.search("foo", operator="xor")  # type: ignore[arg-type]
