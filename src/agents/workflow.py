"""LangGraph: route -> retrieve -> generate -> verify، مع محاولة تصحيح واحدة."""
import logging
import re
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from src.agents.routing import route
from src.analysis.bug_investigator import bug_evidence
from src.analysis.impact_analyzer import analyze, find_targets, render
from src.llm.prompts import ANSWER, TASKS
from src.verification.citations import cited_ids, render_sources, verify
from src.verification.judge import review, split_claims

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 2
MAX_EVIDENCE_CHARS = 12_000
DISPATCH = re.compile(r"""getattr\([^)]*?f["'](\w+_)\{""")     # getattr(x, f"charge_{m}")
REFUSAL = re.compile(r"\A.{0,200}?\bINSUFFICIENT\b|^\W*INSUFFICIENT\W*$", re.S | re.M)


class State(TypedDict, total=False):
    query: str
    intent: str
    attempts: int
    evidence: dict          # E# -> Chunk
    report: str
    answer: str
    problems: list
    truncated: bool
    warnings: list
    review_status: str
    status: str             # answered / unverified / insufficient / generation_failed


class CodebaseAgent:
    def __init__(self, retriever, root: Path, llm=None, judge=None):
        self.retriever, self.root, self.llm = retriever, Path(root), llm
        self.judge = judge
        graph = StateGraph(State)
        graph.add_node("route", self._route)
        graph.add_node("retrieve", self._retrieve)
        graph.add_node("generate", self._generate)
        graph.add_node("verify", self._verify)
        graph.add_edge(START, "route")
        graph.add_edge("route", "retrieve")
        graph.add_conditional_edges("retrieve", lambda s: END if s.get("status") else "generate")
        graph.add_conditional_edges("generate", lambda s: END if s.get("status") else "verify")
        graph.add_conditional_edges("verify", lambda s: END if s.get("status") else "retrieve")
        self.app = graph.compile()

    def ask(self, query: str) -> dict:
        if not query or not query.strip():
            raise ValueError("empty question")
        state = self.app.invoke({"query": query.strip(), "attempts": 0})
        if self.judge and state["status"] == "answered":
            try:
                state["warnings"] = review(self.judge, split_claims(state["answer"]), state["evidence"])
                state["review_status"] = "done"
            except Exception as error:                       # المراجع وقع: نقول، ومنوقفش الإجابة
                log.warning("review failed: %s", error)
                state["review_status"] = f"not reviewed: {error}"
        state["sources"] = render_sources(cited_ids(state.get("answer", "")), state.get("evidence", {}))
        return state

    def _route(self, state):
        return {"intent": route(state["query"])}

    def _retrieve(self, state):
        query, intent, attempt = state["query"], state["intent"], state["attempts"]
        k = 8 + 4 * attempt                                  # المحاولة التانية أوسع
        first, report = [], ""
        if intent == "bug":
            first = [self.retriever.chunks[i] for i in bug_evidence(query, self.retriever)]
        elif intent == "impact":
            targets = find_targets(query, self.retriever.graph)
            if targets:
                result = analyze(targets, self.retriever.graph)
                report = render(result)
                nodes = targets + list(result["confirmed"]) + list(result["possible"])
                first = [self.retriever.chunks[i] for n in nodes for i in self.retriever.by_node.get(n, [])]
        for problem in state.get("problems", []):             # corrective: اسم اتذكر ومتجابش
            if problem.startswith("unknown identifier: "):
                first += self.retriever.store.find_symbol(problem.split(": ")[1])
        candidates = []
        for chunk in first + self.retriever.search(query, k):
            candidates.append(chunk)
            candidates += self._dispatch_targets(chunk)
        chosen, size = [], 0
        for chunk in dict.fromkeys(candidates):
            if len(chosen) < k and size + len(chunk.text) <= MAX_EVIDENCE_CHARS:
                chosen.append(chunk)
                size += len(chunk.text)
        update = {"evidence": {f"E{n}": c for n, c in enumerate(chosen, 1)}, "report": report}
        if not chosen:
            update |= {"status": "insufficient", "answer": "No relevant code was found."}
        return update

    def _dispatch_targets(self, chunk):
        """كل الـ methods اللي ممكن getattr يوصلها بنفس الـ prefix."""
        return [c for prefix in DISPATCH.findall(chunk.text) for c in self.retriever.chunks.values()
                if c.symbol and c.symbol.rsplit(".", 1)[-1].startswith(prefix)]

    def _generate(self, state):
        evidence = "\n\n".join(f"[{i}] {c.path} :: {c.symbol or c.kind}\n{c.text}"
                               for i, c in state["evidence"].items())
        feedback = "Silently fix these problems and do not mention them: " + "; ".join(state["problems"]) if state.get("problems") else ""
        prompt = ANSWER.format(task=TASKS[state["intent"]], question=state["query"],
                               report=state["report"], evidence=evidence, feedback=feedback)
        try:
            if self.llm is None:
                raise RuntimeError("no language model loaded")
            answer = self.llm(prompt).strip()
            return {"answer": answer, "truncated": getattr(self.llm, "truncated", False)}
        except Exception as error:                           # منألفش إجابة أبداً
            log.exception("generation failed")
            return {"status": "generation_failed",
                    "answer": f"No answer was generated ({error}). Retrieved evidence is listed below.\n"
                              + render_sources(list(state["evidence"]), state["evidence"])}

    def _verify(self, state):
        attempts = state["attempts"] + 1
        refused = bool(REFUSAL.search(state["answer"]))
        problems = [] if refused else verify(state["answer"], state["evidence"], self.root, state["query"])
        if state.get("truncated") and not refused:
            problems.append("answer was cut off; be shorter")
        update = {"attempts": attempts, "problems": problems}
        if not refused and not problems:
            update["status"] = "answered"
        elif attempts >= MAX_ATTEMPTS:
            update["status"] = "insufficient" if refused else "unverified"
            if refused:
                update["problems"] = []
                update["answer"] = "The repository evidence is not enough to answer this."
        return update
