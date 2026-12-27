# Architecture

## Ingestion (step 2.1)

| Module | Input | Output | Why |
|---|---|---|---|
| `zip_handler.py` | ZIP file | New folder | Uploaded archives are untrusted: traversal, symlinks, zip bombs |
| `file_filter.py` | One path | Skip reason or None | Keeps noise out of the index |
| `repository_scanner.py` | Folder | Sorted files with SHA-256 + skip counts | Reproducible input, skip unchanged files later |

All entries are checked before anything is written. `pathspec` handles `.gitignore`
syntax instead of hand-written matching.

**Limits:** nested negation inside an ignored folder is not re-included (same as Git).
Global and `.git/info/exclude` rules are not read. Python files only.

**Test:** `python -m pytest -q`

## Model decision (step 2.0)

Kaggle default: Qwen3.5-4B in fp16 on GPU 0 (14.9 tokens/s, 9.15 GB); embedder on GPU 1.
Low-memory option: 4-bit (about 12 tokens/s after the first call, 3.81 GB).
The first 4-bit generation ran at 0.52 tokens/s, so the loader should do a warm-up call.
The cause of that one-off delay is not confirmed.

## Parsing and chunking (step 2.2)

`parse_source` turns bytes into symbols, imports and calls using `ast`; code is never run.
`chunk_file` makes one chunk per function or method, plus class and module chunks for the
remaining lines. Chunk text is exactly the file's lines, so citations can be checked.
Long functions are split at blank-line boundaries and repeat the signature in the header.

**Limits:** Python only; dynamic calls are recorded as `<dynamic>`; calls are not yet
resolved to definitions (graph step); chunk size is measured in lines, not model tokens.

## Storage, search and graph (step 2.3)

`index_repository` is the single entry point. SQLite keeps file hashes, chunks and an FTS5
(BM25) index; only changed files are rewritten. Identifiers are indexed whole and split.
`VectorStore` is exact FAISS search over vectors produced elsewhere (step 3.1).
`CodeGraph` is rebuilt on each run. Calls matched through names, imports or `self` are
`resolved`; `obj.method()` on an unknown object links every method of that name as
`uncertain`. Impact results keep confirmed and possible dependants apart.

**Limits:** no type inference; calls through `getattr` are only flagged, not linked;
no stemming in keyword search ("registration" does not match "register").

## Keyword-only baseline

`python -m src.evaluation.keyword_baseline`: recall@5 = 0.498, MRR@5 = 0.585 on 16
answerable MiniShop questions. A small set, so treat it as a rough reference. Not tuned.

## Hybrid retrieval (step 3.1)

`Retriever` offers keyword, dense, hybrid (RRF), rerank and graph expansion as separate
calls, so each can be measured alone. Choose settings on the `tune` split and report `test`.
Rerankers truncate at 512 tokens, so long chunks are only partly scored.
