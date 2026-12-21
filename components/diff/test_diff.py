import pytest

from diff import apply_diff, diff


def test_identical_sequences():
    a = ["a", "b", "c"]
    script = diff(a, a)
    assert script == [("equal", "a"), ("equal", "b"), ("equal", "c")]
    assert apply_diff(a, script) == a


def test_classic_myers_example():
    # From Myers' paper: ABCABBA -> CBABAC, edit distance 5
    a = list("ABCABBA")
    b = list("CBABAC")
    script = diff(a, b)
    assert apply_diff(a, script) == b
    edits = [op for op, _ in script if op != "equal"]
    assert len(edits) == 5
    # Preferred form has the two leading deletes
    assert script[0] == ("delete", "A")
    assert script[1] == ("delete", "B")


def test_empty_and_single_sided():
    assert diff([], []) == []
    assert diff([], [1, 2]) == [("insert", 1), ("insert", 2)]
    assert diff([1, 2], []) == [("delete", 1), ("delete", 2)]
    assert apply_diff([1, 2], diff([1, 2], [])) == []
    assert apply_diff([], diff([], [1, 2])) == [1, 2]


def test_simple_replace_and_insert():
    a = ["a", "b", "c"]
    b = ["a", "x", "c"]
    script = diff(a, b)
    assert apply_diff(a, script) == b
    assert ("delete", "b") in script
    assert ("insert", "x") in script

    a2 = ["hello", "world"]
    b2 = ["hello", "there", "world"]
    script2 = diff(a2, b2)
    assert apply_diff(a2, script2) == b2
    assert script2.count(("equal", "hello")) == 1
    assert ("insert", "there") in script2


def test_strings_as_character_sequences():
    script = diff("kitten", "sitting")
    assert apply_diff("kitten", script) == list("sitting")
    # SES length (inserts + deletes only; no substitution op) is 5
    # (2 substitutions + 1 insert, each sub = delete+insert)
    assert sum(1 for op, _ in script if op != "equal") == 5


def test_apply_diff_rejects_bad_script():
    with pytest.raises(ValueError):
        apply_diff(["a"], [("equal", "b")])
    with pytest.raises(ValueError):
        apply_diff(["a"], [("delete", "b")])
    with pytest.raises(ValueError):
        apply_diff(["a"], [("equal", "a"), ("equal", "a")])  # over-consumes
