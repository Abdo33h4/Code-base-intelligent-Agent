"""streamlit run app.py"""
import os
from pathlib import Path

import streamlit as st

from config import retrieval_config as cfg
from src.analysis.impact_analyzer import analyze, render
from src.graph.visualize import file_graph, neighbourhood
from src.ingestion.zip_handler import UnsafeArchiveError
from src.llm.api import GROQ_MODEL, ApiGenerator
from src.llm.remote import RemoteGenerator
from src.verification.judge import JUDGE_MODEL
from src.workspace import EmptyRepositoryError, open_directory, open_zip

ROOT = Path(__file__).parent


@st.cache_resource(show_spinner="Loading search models...")
def search_models():
    from src.retrieval.embeddings import load_embedder, load_reranker
    return load_embedder(cfg.EMBEDDER_ID, cfg.EMBEDDER_QUERY_PROMPT), load_reranker(cfg.RERANKER_ID)


@st.cache_resource(show_spinner="Loading language model...")
def language_model(large: bool):
    from src.llm.generator import MODEL_ID, SMALL_MODEL_ID, QwenGenerator
    return QwenGenerator(MODEL_ID if large else SMALL_MODEL_ID, four_bit=True)


def models(use_search: bool, use_llm: bool, large: bool, url: str, token: str,
           key: str, model_name: str, second_review: bool) -> dict:
    loaded = {}
    if key.strip():                                  # API رسمي
        try:
            api = ApiGenerator(key, model_name)
            st.sidebar.success(f"Connected: {api.check()}")
            loaded["llm"], use_llm, url = api, False, ""
            if second_review:
                loaded["judge"] = ApiGenerator(key, JUDGE_MODEL)
        except Exception as error:
            st.sidebar.error(f"API unavailable: {error}")
    if url.strip():                                  # الموديل على Kaggle
        try:
            remote = RemoteGenerator(url, token)
            st.sidebar.success(f"Connected: {remote.check()}")
            loaded["llm"], use_llm = remote, False
        except Exception as error:
            st.sidebar.error(f"Remote model unreachable: {error}")
    try:
        if use_search:
            loaded["embedder"], loaded["reranker"] = search_models()
        if use_llm:
            loaded["llm"] = language_model(large)
    except Exception as error:                      # نقول بصراحة إن الموديل مش متاح
        st.sidebar.error(f"Model unavailable, continuing without it: {error}")
    return loaded


def load(opener, *args):
    try:
        with st.spinner("Indexing..."):
            st.session_state.ws = opener(*args, **models(*st.session_state.options))
        st.session_state.pop("results", None)
    except (UnsafeArchiveError, EmptyRepositoryError) as error:
        st.error(str(error))


def show_result(state: dict):
    labels = {"answered": st.success, "unverified": st.warning,
              "insufficient": st.info, "generation_failed": st.error}
    labels[state["status"]](f"Status: {state['status']}")
    if state.get("problems"):
        st.warning("Citation check: " + "; ".join(state["problems"]))
    st.markdown(state["answer"].replace("\n[E", "  \n[E"))
    if state.get("review_status") == "done":
        if state["warnings"]:
            st.warning("The second model doubts these sentences. Check them against the code:")
            for w in state["warnings"]:
                st.markdown(f"- {w['claim']}  \n  _{w['reason']}_")
        else:
            st.caption("The second model raised no doubts. This is not a proof of correctness.")
    elif state.get("review_status"):
        st.caption(state["review_status"])
    st.subheader("Retrieved evidence")
    for key, c in state.get("evidence", {}).items():
        with st.expander(f"[{key}] {c.path} lines {c.start_line}-{c.end_line} {c.symbol or ''}"):
            st.code(c.text, language="python")


def ask_page(ws, page: str, label: str):
    query = st.text_area(label, key=f"query_{page}")
    results = st.session_state.setdefault("results", {})
    if st.button("Run", key=f"run_{page}"):
        if not query.strip():
            st.warning("Write a question first.")
        else:
            try:
                with st.spinner("Searching..."):
                    results[page] = ws.agent.ask(query)
            except Exception as error:
                st.error(f"Request failed: {error}")
    if page in results:
        show_result(results[page])


st.set_page_config(page_title="Codebase Intelligence Agent", layout="wide")
with st.sidebar:
    st.title("Codebase Agent")
    use_search = st.checkbox("Embeddings + reranker", value=False)
    use_llm = st.checkbox("Language model (needs a GPU)", value=False)
    large = st.checkbox("Larger model: 9B (16 GB GPU)", value=False)
    key = st.text_input("Groq API key", type="password", value=os.environ.get("GROQ_API_KEY", ""))
    model_name = st.text_input("API model", value=GROQ_MODEL)
    second_review = st.checkbox("Second model reviews the answer", value=True)
    st.caption("With an API key, retrieved code snippets are sent to Groq.")
    with st.expander("Own model on Kaggle (optional)"):
        url = st.text_input("Remote model URL (Kaggle)")
        token = st.text_input("Token", type="password")
    st.session_state.options = (use_search, use_llm, large, url, token, key, model_name, second_review)
    upload = st.file_uploader("Python repository (ZIP)", type="zip")
    if st.button("Index upload", disabled=upload is None):
        load(open_zip, upload.getvalue(), upload.name)
    if st.button("Use demo repository"):
        load(open_directory, ROOT / "demo_repository/mini_shop", "mini_shop")
    st.caption("Model choices apply the next time you index.")
    page = st.radio("Page", ["Dashboard", "Explorer", "Graph", "Ask", "Bug", "Impact", "Evaluation"])

ws = st.session_state.get("ws")
st.header(page)
if page == "Evaluation":
    for name in ("RETRIEVAL_RESULTS.md", "AGENT_RESULTS.md"):
        st.markdown((ROOT / "docs" / name).read_text(encoding="utf-8"))
elif ws is None:
    st.info("Index a repository from the sidebar to start.")
elif page == "Dashboard":
    r = ws.report
    kinds = [s.kind for s in ws.graph.symbols.values()]
    st.subheader(ws.name)
    values = {"Python files": r["files"], "Functions and methods": len(kinds) - kinds.count("class"),
              "Classes": kinds.count("class"), "Chunks": r["chunks"],
              "Graph edges": r["edges"], "Seconds": r["seconds"]}
    for column, (label, value) in zip(st.columns(len(values)), values.items()):
        column.metric(label, value)
    st.write("Skipped:", r["skipped"])
    if r["parse_errors"]:
        st.warning("Could not parse: " + ", ".join(r["parse_errors"]))
elif page == "Explorer":
    path = st.selectbox("File", sorted(ws.graph.files))
    parsed = ws.graph.files[path]
    st.table([{"symbol": s.qualname, "kind": s.kind, "lines": f"{s.start_line}-{s.end_line}"}
              for s in parsed.symbols])
    st.write("Imports:", sorted({i.module or i.name for i in parsed.imports}))
    st.write("Relationships:")
    st.dataframe([{"from": a, "relation": d["kind"], "to": b, "confidence": d["confidence"]}
                  for a, b, d in ws.graph.graph.edges(data=True)
                  if a.split("::")[0] == path and d["kind"] != "contains"])
    st.code("\n".join(parsed.lines), language="python", line_numbers=True)
elif page == "Graph":
    st.caption("Solid line: resolved relationship. Dashed line: possible (uncertain).")
    center = st.selectbox("Function or class (empty = file imports)", sorted(ws.graph.symbols), index=None)
    if center:
        st.graphviz_chart(neighbourhood(ws.graph, center, st.slider("Depth", 1, 3, 1)))
    else:
        st.graphviz_chart(file_graph(ws.graph))
elif page == "Ask":
    ask_page(ws, "Ask", "Question about the code")
elif page == "Bug":
    ask_page(ws, "Bug", "Error message or traceback")
else:
    target = st.selectbox("Function or class", sorted(ws.graph.symbols), index=None)
    if target:
        st.text(render(analyze([target], ws.graph)))
        st.graphviz_chart(neighbourhood(ws.graph, target, 2))
