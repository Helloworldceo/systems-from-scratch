"""Inverted index for full-text search.

A map from each term to the set of document IDs that contain it. Documents are
tokenized into alphanumeric words (lower-cased). Queries support AND and OR.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Literal

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lower-case and extract alphanumeric tokens."""
    return _TOKEN.findall(text.lower())


class InvertedIndex:
    def __init__(self) -> None:
        # term -> set of doc_ids
        self._postings: dict[str, set[str]] = defaultdict(set)
        # doc_id -> original text (needed for removal)
        self._docs: dict[str, str] = {}

    def __len__(self) -> int:
        return len(self._docs)

    def add(self, doc_id: str, text: str) -> None:
        """Index a document. Re-indexing the same id replaces the previous version."""
        if not doc_id:
            raise ValueError("doc_id must be non-empty")
        if doc_id in self._docs:
            self.remove(doc_id)
        self._docs[doc_id] = text
        for term in set(tokenize(text)):
            self._postings[term].add(doc_id)

    def remove(self, doc_id: str) -> bool:
        """Remove a document and its postings. Returns True if it existed."""
        text = self._docs.pop(doc_id, None)
        if text is None:
            return False
        for term in set(tokenize(text)):
            self._postings[term].discard(doc_id)
            if not self._postings[term]:
                del self._postings[term]
        return True

    def search(
        self, query: str, operator: Literal["and", "or"] = "and"
    ) -> list[str]:
        """Return sorted document IDs matching the query.

        Empty query or unknown terms yield an empty list.
        """
        terms = tokenize(query)
        if not terms:
            return []
        sets = [self._postings.get(t, set()) for t in terms]
        if operator == "and":
            result = set.intersection(*sets) if sets else set()
        elif operator == "or":
            result = set.union(*sets) if sets else set()
        else:
            raise ValueError("operator must be 'and' or 'or'")
        return sorted(result)

    def contains_term(self, term: str) -> bool:
        tokens = tokenize(term)
        return bool(tokens) and tokens[0] in self._postings

    def document_count_for(self, term: str) -> int:
        tokens = tokenize(term)
        if not tokens:
            return 0
        return len(self._postings.get(tokens[0], set()))
