import pytest

from json_parser import JSONDecodeError, loads


def test_primitives():
    assert loads("null") is None
    assert loads("true") is True
    assert loads("false") is False
    assert loads("42") == 42
    assert loads("-3.14") == pytest.approx(-3.14)
    assert loads("1e2") == 100.0
    assert loads('"hello"') == "hello"


def test_object_and_array():
    assert loads("{}") == {}
    assert loads("[]") == []
    assert loads('{"a": 1, "b": [true, null]}') == {"a": 1, "b": [True, None]}
    assert loads('[1, "two", {"three": 3}]') == [1, "two", {"three": 3}]


def test_string_escapes():
    assert loads(r'"\"\\\/\b\f\n\r\t"') == '"\\/\b\f\n\r\t'
    assert loads(r'"\u0041"') == "A"
    assert loads(r'"\u00e9"') == "é"


def test_whitespace_and_nested():
    assert loads("  { \n \"k\" : [ 1 , 2 ] \r }  ") == {"k": [1, 2]}
    deep = loads('{"a": {"b": {"c": [1, 2, 3]}}}')
    assert deep["a"]["b"]["c"] == [1, 2, 3]


def test_invalid_inputs():
    with pytest.raises(JSONDecodeError):
        loads("")
    with pytest.raises(JSONDecodeError):
        loads("{")
    with pytest.raises(JSONDecodeError):
        loads("[1, 2,]")
    with pytest.raises(JSONDecodeError):
        loads('{"a": 1')
    with pytest.raises(JSONDecodeError):
        loads("true false")
    with pytest.raises(JSONDecodeError):
        loads("01")
    with pytest.raises(JSONDecodeError):
        loads('"unterminated')
