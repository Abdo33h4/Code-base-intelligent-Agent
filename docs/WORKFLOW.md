# Workflow (step 3.2)

route (rules) -> retrieve -> generate -> verify; one retry with wider retrieval.

- **question:** hybrid search, rerank, graph expansion.
- **bug:** traceback frames and the missing attribute first, then callees two hops
  (including uncertain edges, so these are hypotheses), then search.
- **impact:** targets from the query, reverse graph traversal; the dependency lists are
  written by code.

Example: the `NoneType ... password` error finds `login` (reads `.password`), then
`get_user`, then `find_by_email`.

**Verification** checks that cited IDs were retrieved and still match the file, and rejects
unknown file names, unknown backticked identifiers and model-written line numbers. It does
not prove that a sentence follows from the code. Refusal depends on the model replying
INSUFFICIENT. Routing rules were written with the benchmark in view.
