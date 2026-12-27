# TESTING_STATUS

Local tests: Python 3.12.3, CPU. Kaggle: Python 3.13.16, 2 x Tesla T4, torch 2.11.0, transformers 5.27.1.

| Component | Test | Status | Evidence | Remaining Issues |
|---|---|---|---|---|
| Embedder (Qwen3-Embedding-0.6B) | Load + 3-document smoke test | PASSED | top-1 correct, 1.2 GB | Retrieval quality NOT TESTED |
| LLM Qwen3.5-4B fp16 | Load + speed | PASSED | 14.91 tokens/s, 9.15 GB | Answer quality NOT TESTED |
| LLM Qwen3.5-4B 4-bit | Load + speed | PASSED | 0.52 first run, 11.98 second, 3.81 GB | Slow first call, cause unconfirmed |
| LLM Qwen2.5-Coder-7B 4-bit | Load + speed | PASSED | 13.15 / 14.73 tokens/s, 6.01 GB | Answer quality NOT TESTED |
| ZIP extraction | Unit tests, including attacks | PASSED | pytest, local | Not run on Kaggle or Windows |
| Scanner and filter | Unit tests | PASSED | pytest, local | Symlink test needs admin rights on Windows |
| Python parser | Symbols, lines, calls, imports, syntax errors | PASSED | pytest, local | Call resolution not built yet |
| Code chunker | Exact line text, full coverage, large functions | PASSED | pytest, local | Token limits NOT TESTED |
| MiniShop demo repository | Own tests, demo run, planted bugs, parsing | PASSED | 4 MiniShop tests, python -m mini_shop.main, local | 529 lines, below the 1,000-2,500 target |
| Benchmark (18 questions) | Evidence matches the code | PASSED | tests/unit/test_minishop.py, local | Retrieval NOT TESTED; about 40 questions planned |

Windows (Python 3.13) run by user before the test split: 22 passed, 1 failed (WinError 1314 while creating a symlink in the test). Rerun after the fix: NOT TESTED.
Windows rerun of the split symlink test: NOT TESTED. MiniShop tests: cd demo_repository && python -m pytest mini_shop/tests

| Component | Test | Status | Evidence | Remaining Issues |
|---|---|---|---|---|
| Metadata store + BM25 | Exact, identifier, error-message search; re-index | PASSED | pytest, local | recall@5 0.498 alone |
| Vector store (FAISS) | Search with hand-made vectors | PASSED | pytest, local | Real embeddings NOT TESTED; not yet in pipeline |
| Code graph | get_user impact, inheritance, dynamic flag | PASSED | pytest, local | No type inference |
| Pipeline | Reproducible re-index, changed and removed files | PASSED | pytest, local | Not run on Kaggle or Windows |
| RRF, metrics, retriever wiring | Unit tests with fake models | PASSED | pytest, local | Says nothing about quality |
| Real embedders and rerankers | Comparison on MiniShop, Kaggle | PASSED | docs/RETRIEVAL_RESULTS.md | 16 questions only; independent repo NOT TESTED |
| Routing, bug evidence, impact route | Integration tests, fake LLM | PASSED | pytest, local | Routing rules tuned on the same questions |
| Citation verification, retry, failure fallback | Integration tests, fake LLM | PASSED | pytest, local | Does not check meaning |
| Agent with real models | Answers for 18 questions on Kaggle | REQUIRES KAGGLE VALIDATION | None | Not run |

## Kaggle run 1 of the agent (18 questions, run by the user)

Status: PARTLY FAILED. 14 of 16 answerable questions passed automatic checks; mean cited
recall 0.80; 5.7 to 73.5 s per question. Problems found by reading: N1 and N2 marked
answered (should be insufficient; N2 text not seen); Q3 and B3 rejected for names related to
dynamic dispatch; B3 wrongly said the gateway only has `charge_card`; B1, B3 and I1 text cut
off; Q3 said the total is calculated twice (it is once); Q1 cited an imports chunk for a
session check. Fixes for the first four are tested with a fake LLM only:
REQUIRES KAGGLE VALIDATION. Wrong-meaning claims are not caught by verification.

## Latest (integration and Streamlit)

| Component | Test | Status | Evidence | Remaining Issues |
|---|---|---|---|---|
| Agent with real models, run 2 | 18 questions, Kaggle | FAILED for unanswerable (0/2); 16/16 answerable passed checks | docs/AGENT_RESULTS.md | Meaning not verified |
| Refusal detection fix | Fake LLM | PASSED | pytest, local | Real model rerun REQUIRES KAGGLE VALIDATION |
| ZIP to answer integration | open_zip, search-only | PASSED | tests/end_to_end | - |
| Streamlit pages | AppTest + server returns HTTP 200 | PASSED | pytest, local | Upload widget, visual check and real models in UI NOT TESTED |
| Agent on library_hub, real models | 7 questions, Kaggle | FAILED for BUG1 (weak) and BUG3 (wrong) | docs/AGENT_RESULTS.md | 4B reasoning; larger model NOT TESTED |
| Dotted runtime names in verifier | Fake LLM | PASSED | pytest, local | Real model rerun NOT TESTED |
| Streamlit upload, Impact, Bug pages | Manual, user's Windows machine, search-only | PASSED | screenshots | LLM in UI NOT TESTED |
| LLM Qwen3.5-9B 4-bit | library_hub, 7 questions, Kaggle | PASSED (loads and answers) | peak 8.62 GB, mean 29.7 s | MiniShop NOT TESTED |
| Verifier: built-in and proposed names | Fake LLM | PASSED | pytest, local | Real rerun NOT TESTED |
| Remote model API | Real HTTP on localhost, fake model | PASSED | tests/integration/test_remote.py | - |
| Kaggle server + cloudflared tunnel | Laptop to Kaggle | REQUIRES KAGGLE VALIDATION | Cell syntax only | Not run |
| Graph page | AppTest render, DOT checked | PASSED | pytest, local | Visual layout NOT TESTED |
| API client (OpenAI-compatible) | Local imitation server | PASSED | tests/integration/test_api.py | - |
| Groq API with a real key | Answers in the app | NOT TESTED | None | No network access to Groq from the build environment |
| Groq API with a real key | One question in the app, user's machine | PASSED (connects and answers) | screenshot | Answer missed `checkout`; retrieval fixed afterwards, not rechecked with Groq |
| Expansion seed fix | Keyword-only benchmark + unit test | PASSED | docs/RETRIEVAL_RESULTS.md | Reranker numbers NOT rerun |
| Invented code blocks rejected | Fake LLM | PASSED | pytest, local | Not rechecked with Groq; wrong prose claims are still not caught |
| Second-model review | Fake judge | PASSED | tests/integration/test_judge.py | - |
| Review quality with gpt-oss-20b | judge_eval, 12 labelled claims | NOT TESTED | None | Needs the user's API key |
