# Inverted Index

**Category:** Storage · **Added:** 2026-12-10

## Problem
Find every document that contains a given word (or combination of words) without scanning every document on each query.

## Design
- Documents are tokenized into lower-cased alphanumeric words.
- An inverted index maps each term to the set of document IDs that contain it (the postings list).
- `search` intersects (AND) or unions (OR) the postings of the query terms and returns the matching IDs sorted.
- Removing a document walks its terms and drops the ID from each postings set.

| Operation | Time | Space |
|---|---|---|
| add / remove | O(tokens in document) | O(total unique terms + postings) |
| search (k terms) | O(k · average postings size) | O(result size) |

## Trade-offs
- Sets give simple, exact AND/OR; sorted postings lists plus skip pointers or bitsets scale better for very large corpora.
- No ranking, positions or phrase search; term frequency and positions can be added to the postings for TF-IDF or proximity.
- Tokenization is deliberately simple (no stemming or stop-word removal) so the mechanics stay visible.
- Not concurrent: protect mutations with a lock if shared across threads.

## Used in
Search engines (Lucene, Elasticsearch, Sphinx), database full-text indexes, desktop search, code search tools.
