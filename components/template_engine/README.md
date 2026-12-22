# Mini Template Engine

**Category:** Tooling · **Added:** 2026-12-22

## Problem
Render dynamic text (emails, HTML fragments, config files) by filling a template
with values from a context dictionary, including simple conditionals and loops,
without bringing in a full templating library.

## Design
A lightweight recursive-descent style parser that recognizes two tag families:

- `{{ expression }}` — variable or dotted lookup, converted to string (missing → empty).
- `{% if expr %} ... {% else %} ... {% endif %}` and `{% for item in coll %} ... {% endfor %}`.

Expressions support dotted names, literals (numbers, strings, True/False/None) and the
common comparison operators. Evaluation is deliberately restricted: no function calls,
no arbitrary Python, only lookups and comparisons against the provided context.

| Operation | Time | Space |
|---|---|---|
| parse | O(template size) | O(nodes) |
| render | O(output size) | O(depth of nesting) |

## Trade-offs
- Intentionally minimal: no filters, inheritance, macros or auto-escaping. Add those
  only if a real use-case appears.
- Safe by construction (no `eval` of user code) but still not suitable for untrusted
  templates that need HTML escaping.
- A full Jinja2/Mako engine is far more powerful; this version shows the core mechanics
  of tokenizing, nesting blocks and evaluating a tiny expression language.

## Used in
Django/Jinja2-style templating, email generation, static-site generators, configuration
rendering, simple report builders.
