# CodeScope AI

**An Intelligent Python Codebase Analysis and Investigation Agent**

> Understand. Investigate. Navigate.

CodeScope AI helps developers understand unfamiliar Python repositories. It indexes source code, explores relationships between files and symbols, retrieves relevant code evidence, investigates errors, and analyzes the possible impact of code changes.

---

## 🏆 Tips Hindawi Challenge Submission

This repository is my official submission for the [**Tips Hindawi**](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

### 👤 Participant

| Field | Value |
|---|---|
| Full Name | **[Your Full Name]** |
| Project Name | **CodeScope AI** |
| GitHub Username | **[Your GitHub Username]** |
| Challenge Batch | June–July 2026 |
| Training Program | Large Language Models (LLMs) Program |
| Organization | [**Edrak for AI**](https://edrak4ai.com/en) |

> Before publishing, replace the Full Name and GitHub Username placeholders with your details.

---

## 📖 Project Overview

CodeScope AI is an AI-powered tool designed to make Python codebases easier to understand and investigate.

Instead of relying only on a general-purpose chatbot, the system first analyzes the repository and retrieves relevant source-code evidence. It then uses an LLM to generate an answer grounded in that evidence.

The application supports repository exploration, natural-language code questions, bug investigation, dependency visualization, and impact analysis. It combines static code analysis with Retrieval-Augmented Generation (RAG) to provide explanations linked to actual source files and line ranges.

The project is built as a Streamlit web application and includes two sample repositories, `mini_shop` and `library_hub`, for demonstration and testing.

---

## ✨ Features

- **Repository Ingestion:** Load a local Python repository or upload a repository as a ZIP file. ZIP extraction includes safety checks for unsafe archive contents.
- **Code Understanding:** Parse Python source files with the built-in `ast` module and extract classes, functions, methods, imports, and calls without executing the uploaded code.
- **Code Explorer:** Browse indexed files, symbols, imports, source code, and detected relationships.
- **Dependency Graph:** Visualize relationships such as imports, calls, inheritance, and containment. The graph distinguishes resolved relationships from uncertain ones.
- **RAG-based Code Q&A:** Ask questions in natural language and retrieve relevant code chunks before generating an evidence-based answer.
- **Bug Investigation:** Submit an error message or traceback to identify relevant functions, inspect related code, and investigate possible root causes.
- **Impact Analysis:** Explore confirmed and possible dependants of a function or class to understand what may be affected by a change.
- **Evidence and Citation Checks:** Display retrieved source snippets and check citation identifiers and source consistency.
- **Optional Second-Model Review:** Use a second LLM to review generated claims and flag possible issues. This review is an additional check, not a guarantee of correctness.
- **Flexible Model Options:** Use the Groq API, an optional local language model, or a remote model endpoint. Embeddings and reranking are optional.
- **Demo Repositories:** Try the included `mini_shop` and `library_hub` projects.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| **Python** | Main programming language |
| **Streamlit** | Interactive web interface |
| **Python AST** | Static analysis of Python source code |
| **SQLite + FTS5 / BM25** | Metadata storage and keyword-based code search |
| **FAISS** | Vector similarity search |
| **Sentence Transformers** | Optional code embedding and reranking models |
| **NetworkX** | Dependency graph construction and traversal |
| **LangGraph** | Orchestration of the agent workflow |
| **LangChain Core** | Prompt templates |
| **PyTorch & Transformers** | Optional local language-model support |
| **Groq API** | Optional hosted LLM inference |
| **pytest** | Unit, integration, and application testing |

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/codescope-ai.git
cd codescope-ai
```

Replace `<YOUR_GITHUB_USERNAME>` with your GitHub username.

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Python 3.12 was used for the recorded local CPU test suite. The optional model experiments were run in a Python 3.13 Kaggle environment.

### 3. Install the core dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. (Optional) Install model dependencies

The application can be explored without downloading local language models. To enable the optional embedding, reranking, and local-model components, install:

```bash
pip install -r requirements-models.txt
```

Local model loading requires suitable hardware and memory. The recorded local-model experiments were performed on Kaggle with Tesla T4 GPUs; a GPU with 4 GB VRAM is not sufficient for the tested configurations.

### 5. Configure an LLM provider

You can use the application in search-only mode, or connect an LLM.

**Option A — Groq API**

1. Create an API key from [Groq Console](https://console.groq.com/keys).
2. Start the application and paste the key into the **Groq API key** field in the sidebar.

Alternatively, set the `GROQ_API_KEY` environment variable before launching the app.

**Windows PowerShell:**

```powershell
$env:GROQ_API_KEY="your_api_key"
```

**macOS / Linux:**

```bash
export GROQ_API_KEY="your_api_key"
```

Never commit API keys, `.env` files, or other secrets to GitHub. When using a hosted API, retrieved code snippets are sent to the provider; do not submit private or confidential source code unless you are authorized to do so.

**Option B — Local or remote model**

The sidebar also provides optional controls for a local language model and a remote model endpoint. These options require the corresponding model environment and hardware/server setup.

### 6. Run the application

```bash
streamlit run app.py
```

Streamlit will print a local URL (usually `http://localhost:8501`) that you can open in your browser.

### 7. Run the tests

```bash
python -m pytest -q
```

See [TESTING_STATUS.md](TESTING_STATUS.md) for the recorded test results, validation environments, and known limitations.

---

## 🚀 Usage

1. Launch the application with `streamlit run app.py`.
2. In the sidebar, choose **Use demo repository** to load the included MiniShop project, or upload a ZIP file containing a Python repository.
3. Choose whether to enable embeddings/reranking, a language model, and optional second-model review. These settings are applied when the repository is indexed.
4. Explore the available pages:

| Page | What it does |
|---|---|
| **Dashboard** | Shows repository statistics, indexed symbols, chunks, graph edges, and skipped items. |
| **Explorer** | Displays source files, parsed symbols, imports, and detected relationships. |
| **Graph** | Visualizes file or symbol relationships. Adjust the Depth control to explore additional graph levels. |
| **Ask** | Ask questions about how the code works. The answer is generated using retrieved code evidence. |
| **Bug** | Submit an error message or traceback to investigate its likely source and related code. |
| **Impact** | Select a function or class to inspect confirmed and possible dependants. |
| **Evaluation** | Displays the project's recorded retrieval and agent evaluation results. These are precomputed experiment results, not a live evaluation of every uploaded repository. |

### Example questions

**Understand a function:**

```text
Explain how the login function works.
Trace the calls to get_user, verify_password,
and create_session. Cite the relevant code evidence.
```

**Investigate an error:**

```text
AttributeError: 'NoneType' object has no attribute 'password'

Investigate the root cause using the repository.
Separate confirmed behavior from possible causes,
and provide the relevant evidence.
```

**Understand a payment error:**

```text
PaymentError: unsupported payment method: crypto

Investigate why this error can happen in the payment
processing flow. Identify the relevant functions
and explain the confirmed behavior.
```

---

## 📸 Demo

The application is built with Streamlit and includes the following views:

- Dashboard
- Code Explorer
- Dependency Graph
- Ask
- Bug Investigation
- Impact Analysis
- Evaluation

**Screenshots and demo video:** Add your own screenshots or a short screen recording here before submission.

Suggested screenshot locations:

```text
docs/
└── images/
    ├── dashboard.png
    ├── explorer.png
    ├── dependency-graph.png
    ├── ask-answer.png
    ├── bug-investigation.png
    └── impact-analysis.png
```

When the screenshots are added, embed them in this section using Markdown, for example:

```markdown
![CodeScope AI Dashboard](docs/images/dashboard.png)
```

---

## 📈 Results

The project includes unit tests, integration tests, end-to-end checks, and small retrieval/agent experiments. The recorded results are documented in [TESTING_STATUS.md](TESTING_STATUS.md), [RETRIEVAL_RESULTS.md](docs/RETRIEVAL_RESULTS.md), and [AGENT_RESULTS.md](docs/AGENT_RESULTS.md).

### Retrieval experiment

A MiniShop retrieval experiment compared BM25, vector search, hybrid retrieval, reranking, and graph expansion on **8 tuning questions and 8 test questions**.

The best reported configuration in that experiment was **bge-small + MiniLM reranking + graph expansion**, with:

| Metric | Test result |
|---|---:|
| Recall@5 | 0.815 |
| MRR | 0.861 |
| NDCG@10 | 0.792 |
| Average retrieval time | 26 ms |

A later graph-expansion change was evaluated separately in keyword-only mode and improved test Recall@5 from **0.704 to 0.741**. The full embedding/reranking comparison has not yet been rerun after that change.

### Agent experiment

In one recorded MiniShop run:

- 16 of 16 answerable questions passed the automatic checks.
- Mean cited evidence recall was 0.82.
- The system took 8.8–48.5 seconds per question.

These are small, project-specific experiments, not a guarantee of accuracy on arbitrary repositories. Automatic citation checks do not prove that every generated explanation is semantically correct. The evaluation documents known weaknesses and remaining validation work.

---

## 🔮 Future Improvements

1. **Improve static analysis:** Add type inference and stronger resolution for dynamic method calls, aliases, and runtime-dependent relationships.
2. **Strengthen answer verification:** Improve semantic claim checking so the system evaluates whether each explanation is actually supported by the retrieved code, not only whether citations and identifiers exist.
3. **Expand evaluation and language support:** Test on larger, independently sourced repositories and broader question sets, and explore support for additional programming languages.

---

## 📚 About the Challenge

This project was developed as part of the [**Tips Hindawi**](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

[Tips Hindawi](https://www.tipshindawi.com/) is the internships department of [**Edrak for AI**](https://edrak4ai.com/en), and the challenge encourages participants to build real-world projects, apply practical skills, and showcase their work through GitHub.

For more information about the challenge, training programs, and upcoming batches, visit the official [Tips Hindawi](https://www.tipshindawi.com/) website.

---

## 📄 Additional Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Agent Workflow](docs/WORKFLOW.md)
- [Retrieval Results](docs/RETRIEVAL_RESULTS.md)
- [Agent Results](docs/AGENT_RESULTS.md)
- [Discussion Guide](docs/DISCUSSION_GUIDE.md)
- [Testing Status](TESTING_STATUS.md)

---

## ⚠️ Limitations

- The current parser and indexing workflow focus on Python repositories.
- Static analysis cannot resolve every dynamic call or infer every object's type.
- Citation verification checks source references and consistency, but does not prove semantic correctness.
- Evaluation datasets are small and include demo repositories; results should be treated as preliminary.
- Hosted LLM providers receive retrieved code snippets. Review privacy requirements before using the tool with sensitive repositories.

---

**Built for developers who want to understand code, not just search through it.**
