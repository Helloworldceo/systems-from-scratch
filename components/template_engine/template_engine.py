"""Mini template engine with variable substitution, conditionals and loops.

Supports:
- {{ var }} and {{ obj.attr }} dotted lookups (missing keys become empty string)
- {% if expr %} ... {% else %} ... {% endif %}
- {% for item in collection %} ... {% endfor %}

Expressions are simple Python-like dotted names or comparisons, evaluated safely
against the context (no arbitrary code execution).
"""
from __future__ import annotations

import re
from typing import Any, Mapping


class TemplateError(Exception):
    """Raised for malformed templates."""


class Template:
    """Compile once, render many times."""

    _VAR = re.compile(r"\{\{\s*(.+?)\s*\}\}")
    _BLOCK = re.compile(
        r"\{%\s*(if|for|else|endif|endfor)\b(.*?)%\}", re.DOTALL
    )

    def __init__(self, source: str):
        if not isinstance(source, str):
            raise TypeError("template source must be a string")
        self.source = source
        self._nodes = self._parse(source)

    def render(self, context: Mapping[str, Any] | None = None) -> str:
        ctx = dict(context or {})
        return self._render_nodes(self._nodes, ctx)

    # ------------------------------------------------------------------ parsing
    def _parse(self, source: str) -> list:
        """Turn source into a list of text / var / if / for nodes."""
        tokens = []
        pos = 0
        for m in self._BLOCK.finditer(source):
            if m.start() > pos:
                tokens.append(("text", source[pos:m.start()]))
            tag, rest = m.group(1), m.group(2).strip()
            tokens.append((tag, rest))
            pos = m.end()
        if pos < len(source):
            tokens.append(("text", source[pos:]))

        # Also split text into var interpolations
        nodes: list = []
        for kind, value in tokens:
            if kind != "text":
                nodes.append((kind, value))
                continue
            last = 0
            for vm in self._VAR.finditer(value):
                if vm.start() > last:
                    nodes.append(("text", value[last:vm.start()]))
                nodes.append(("var", vm.group(1).strip()))
                last = vm.end()
            if last < len(value):
                nodes.append(("text", value[last:]))

        return self._build_tree(nodes)

    def _build_tree(self, nodes: list) -> list:
        """Group if/for blocks into nested structures."""
        stack: list[list] = [[]]
        i = 0
        while i < len(nodes):
            kind, value = nodes[i]
            if kind == "if":
                block: list = []
                stack.append(block)
                stack[-2].append(("if", value, block))
            elif kind == "for":
                block = []
                stack.append(block)
                stack[-2].append(("for", value, block))
            elif kind == "else":
                # close current block and start else branch
                if len(stack) < 2:
                    raise TemplateError("else without matching if")
                if_node = stack[-2][-1]
                if if_node[0] != "if":
                    raise TemplateError("else only allowed inside if")
                # replace with (if, cond, then, else)
                stack.pop()
                else_block: list = []
                stack.append(else_block)
                stack[-2][-1] = ("if", if_node[1], if_node[2], else_block)
            elif kind == "endif":
                if len(stack) < 2 or stack[-2][-1][0] != "if":
                    raise TemplateError("endif without matching if")
                stack.pop()
            elif kind == "endfor":
                if len(stack) < 2 or stack[-2][-1][0] != "for":
                    raise TemplateError("endfor without matching for")
                stack.pop()
            else:
                stack[-1].append((kind, value))
            i += 1
        if len(stack) != 1:
            raise TemplateError("unclosed block")
        return stack[0]

    # ---------------------------------------------------------------- rendering
    def _render_nodes(self, nodes: list, ctx: dict) -> str:
        parts: list[str] = []
        for node in nodes:
            kind = node[0]
            if kind == "text":
                parts.append(node[1])
            elif kind == "var":
                parts.append(self._eval_var(node[1], ctx))
            elif kind == "if":
                cond = self._eval_expr(node[1], ctx)
                if cond:
                    parts.append(self._render_nodes(node[2], ctx))
                elif len(node) > 3:
                    parts.append(self._render_nodes(node[3], ctx))
            elif kind == "for":
                parts.append(self._render_for(node[1], node[2], ctx))
            else:
                raise TemplateError(f"unknown node {kind}")
        return "".join(parts)

    def _render_for(self, header: str, body: list, ctx: dict) -> str:
        # header: "item in collection" or "idx, item in collection"
        m = re.match(r"(\w+)(?:\s*,\s*(\w+))?\s+in\s+(.+)", header)
        if not m:
            raise TemplateError(f"bad for header: {header}")
        first, second, coll_expr = m.group(1), m.group(2), m.group(3)
        collection = self._eval_expr(coll_expr, ctx)
        if not hasattr(collection, "__iter__") or isinstance(collection, (str, bytes)):
            raise TemplateError("for loop over non-iterable")
        out: list[str] = []
        for i, item in enumerate(collection):
            local = dict(ctx)
            if second:
                # "idx, item in coll"
                local[first] = i
                local[second] = item
            else:
                local[first] = item
            out.append(self._render_nodes(body, local))
        return "".join(out)

    def _eval_var(self, expr: str, ctx: dict) -> str:
        try:
            val = self._lookup(expr, ctx)
            return "" if val is None else str(val)
        except (KeyError, AttributeError, IndexError):
            return ""

    def _eval_expr(self, expr: str, ctx: dict) -> Any:
        """Evaluate a simple expression: name, name.attr, comparisons, literals."""
        expr = expr.strip()
        # literal numbers / strings / true/false/none
        if expr in ("True", "true"):
            return True
        if expr in ("False", "false"):
            return False
        if expr in ("None", "none", "null"):
            return None
        if (expr.startswith("\"") and expr.endswith("\"")) or (
            expr.startswith("'") and expr.endswith("'")
        ):
            return expr[1:-1]
        try:
            return int(expr)
        except ValueError:
            pass
        try:
            return float(expr)
        except ValueError:
            pass
        # comparisons: a == b, a != b, a > b etc.
        for op in ("==", "!=", ">=", "<=", ">", "<"):
            if op in expr:
                left, right = expr.split(op, 1)
                lv = self._eval_expr(left.strip(), ctx)
                rv = self._eval_expr(right.strip(), ctx)
                if op == "==":
                    return lv == rv
                if op == "!=":
                    return lv != rv
                if op == ">":
                    return lv > rv
                if op == "<":
                    return lv < rv
                if op == ">=":
                    return lv >= rv
                if op == "<=":
                    return lv <= rv
        # dotted lookup; missing keys are falsy (None)
        try:
            return self._lookup(expr, ctx)
        except (KeyError, AttributeError, IndexError):
            return None

    def _lookup(self, path: str, ctx: dict) -> Any:
        parts = path.split(".")
        obj: Any = ctx
        for p in parts:
            if isinstance(obj, Mapping):
                obj = obj[p]
            else:
                obj = getattr(obj, p)
        return obj
