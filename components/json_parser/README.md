# JSON Parser

**Category:** Tooling · **Added:** 2026-12-24

## Problem
Parse a JSON document into native Python objects (dict, list, str, int, float, bool, None)
without relying on the standard library's `json` module, so the mechanics of the grammar
are visible.

## Design
A recursive-descent parser that walks the input once. The public entry point is `loads(text)`.

- Whitespace is skipped freely.
- Objects and arrays are built recursively.
- Strings support the standard escapes including `\uXXXX`.
- Numbers are returned as `int` when they have no fractional or exponent part, otherwise `float`.
- `true` / `false` / `null` map to the corresponding Python values.
- Invalid input raises `JSONDecodeError` with the approximate position.

| Operation | Time | Space |
|---|---|---|
| parse | O(n) | O(depth + output size) |

## Trade-offs
- Intentionally simple: no streaming API, no custom object hooks, no strict duplicate-key rejection.
- Recursion depth is limited by the Python stack; extremely deep documents would need an iterative version.
- The stdlib `json` module is faster and battle-tested; this version exists to illustrate the parser.
- Unicode handling is basic (single `\uXXXX` code points); surrogate pairs are not specially merged.

## Used in
Configuration files, REST API payloads, log ingestion, inter-service messaging, the `json` module itself.
