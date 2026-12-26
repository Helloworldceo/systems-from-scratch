"""A minimal JSON parser implemented with recursive descent.

Supports the full JSON grammar (objects, arrays, strings, numbers, true/false/null)
using only the standard library. Numbers become int or float as appropriate.
"""
from __future__ import annotations

from typing import Any


class JSONDecodeError(ValueError):
    """Raised when the input is not valid JSON."""

    def __init__(self, message: str, pos: int):
        super().__init__(f"{message} at position {pos}")
        self.pos = pos


class JSONParser:
    """Recursive-descent JSON parser."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.length = len(text)

    def parse(self) -> Any:
        self._skip_ws()
        if self.pos >= self.length:
            raise JSONDecodeError("empty input", self.pos)
        value = self._parse_value()
        self._skip_ws()
        if self.pos < self.length:
            raise JSONDecodeError("trailing data", self.pos)
        return value

    def _peek(self) -> str:
        return self.text[self.pos] if self.pos < self.length else ""

    def _advance(self) -> str:
        ch = self._peek()
        self.pos += 1
        return ch

    def _skip_ws(self) -> None:
        while self.pos < self.length and self.text[self.pos] in " \t\n\r":
            self.pos += 1

    def _parse_value(self) -> Any:
        self._skip_ws()
        if self.pos >= self.length:
            raise JSONDecodeError("unexpected end of input", self.pos)
        ch = self._peek()
        if ch == "{":
            return self._parse_object()
        if ch == "[":
            return self._parse_array()
        if ch == '"':
            return self._parse_string()
        if ch == "t":
            return self._parse_literal("true", True)
        if ch == "f":
            return self._parse_literal("false", False)
        if ch == "n":
            return self._parse_literal("null", None)
        if ch == "-" or ch.isdigit():
            return self._parse_number()
        raise JSONDecodeError(f"unexpected character {ch!r}", self.pos)

    def _parse_object(self) -> dict:
        self._advance()  # consume '{'
        obj: dict = {}
        self._skip_ws()
        if self._peek() == "}":
            self._advance()
            return obj
        while True:
            self._skip_ws()
            if self._peek() != '"':
                raise JSONDecodeError("expected string key", self.pos)
            key = self._parse_string()
            self._skip_ws()
            if self._advance() != ":":
                raise JSONDecodeError("expected ':'", self.pos - 1)
            value = self._parse_value()
            obj[key] = value
            self._skip_ws()
            ch = self._peek()
            if ch == "}":
                self._advance()
                return obj
            if ch != ","
                raise JSONDecodeError("expected ',' or '}'", self.pos)
            self._advance()

    def _parse_array(self) -> list:
        self._advance()  # consume '['
        arr: list = []
        self._skip_ws()
        if self._peek() == "]":
            self._advance()
            return arr
        while True:
            arr.append(self._parse_value())
            self._skip_ws()
            ch = self._peek()
            if ch == "]":
                self._advance()
                return arr
            if ch != ","
                raise JSONDecodeError("expected ',' or ']'", self.pos)
            self._advance()

    def _parse_string(self) -> str:
        self._advance()  # consume '"'
        out: list[str] = []
        while self.pos < self.length:
            ch = self._advance()
            if ch == '"':
                return "".join(out)
            if ch == "\\":
                if self.pos >= self.length:
                    raise JSONDecodeError("unterminated escape", self.pos)
                esc = self._advance()
                if esc == '"':
                    out.append('"')
                elif esc == "\\":
                    out.append("\\")
                elif esc == "/":
                    out.append("/")
                elif esc == "b":
                    out.append("\b")
                elif esc == "f":
                    out.append("\f")
                elif esc == "n":
                    out.append("\n")
                elif esc == "r":
                    out.append("\r")
                elif esc == "t":
                    out.append("\t")
                elif esc == "u":
                    hex_digits = self.text[self.pos : self.pos + 4]
                    if len(hex_digits) < 4 or any(c not in "0123456789abcdefABCDEF" for c in hex_digits):
                        raise JSONDecodeError("invalid unicode escape", self.pos)
                    out.append(chr(int(hex_digits, 16)))
                    self.pos += 4
                else:
                    raise JSONDecodeError(f"invalid escape {esc!r}", self.pos - 1)
            elif ord(ch) < 0x20:
                raise JSONDecodeError("unescaped control character", self.pos - 1)
            else:
                out.append(ch)
        raise JSONDecodeError("unterminated string", self.pos)

    def _parse_literal(self, literal: str, value: Any) -> Any:
        end = self.pos + len(literal)
        if self.text[self.pos : end] != literal:
            raise JSONDecodeError(f"expected {literal!r}", self.pos)
        self.pos = end
        return value

    def _parse_number(self) -> int | float:
        start = self.pos
        if self._peek() == "-":
            self._advance()
        if self._peek() == "0":
            self._advance()
        elif self._peek().isdigit():
            while self._peek().isdigit():
                self._advance()
        else:
            raise JSONDecodeError("invalid number", self.pos)
        is_float = False
        if self._peek() == ".":
            is_float = True
            self._advance()
            if not self._peek().isdigit():
                raise JSONDecodeError("invalid number", self.pos)
            while self._peek().isdigit():
                self._advance()
        if self.pos < self.length and self.text[self.pos] in "eE":
            is_float = True
            self._advance()
            if self._peek() in "+-":
                self._advance()
            if not self._peek().isdigit():
                raise JSONDecodeError("invalid number", self.pos)
            while self._peek().isdigit():
                self._advance()
        raw = self.text[start : self.pos]
        return float(raw) if is_float else int(raw)


def loads(text: str) -> Any:
    """Parse a JSON string into a Python object."""
    return JSONParser(text).parse()
