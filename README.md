# Codebase Intelligence Agent

Ask about a Python repository, investigate errors and see what a change may affect.

    pip install -r requirements.txt
    python -m pytest -q
    streamlit run app.py

Without models the app indexes, explores, shows impact analysis and retrieves evidence with
keyword search; answers show `generation_failed` by design. For embeddings and the LLM:
`pip install -r requirements-models.txt`, then tick the boxes in the sidebar. The LLM has
only been run on a Kaggle T4, not on a 4 GB laptop GPU.

See `docs/` for architecture, workflow and measured results, and `TESTING_STATUS.md`.

## Answers through an official API

Create a key at https://console.groq.com/keys and paste it in the sidebar (or set
`GROQ_API_KEY`), then index a repository. Retrieved code snippets are sent to Groq, so do not
use it on private code. This mode is not local-first.
