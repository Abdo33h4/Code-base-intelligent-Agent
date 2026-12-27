import json
from pathlib import Path

import pytest

from src.agents.routing import route
from src.agents.workflow import CodebaseAgent
from src.pipeline import index_repository
from src.retrieval.hybrid_search import Retriever
from src.storage.metadata_store import MetadataStore

ROOT = Path(__file__).parents[2]
SHOP = ROOT / "demo_repository/mini_shop"
NONE_ERROR = "AttributeError: 'NoneType' object has no attribute 'password'"


@pytest.fixture(scope="module")
def retriever():
    store = MetadataStore()
    graph, _ = index_repository(SHOP, store)
    return Retriever(store, graph)


def agent(retriever, *replies):
    """LLM وهمي: بيرد بالإجابات بالترتيب ويسجل الـ prompts."""
    prompts, queue = [], list(replies)

    def llm(prompt):
        prompts.append(prompt)
        return queue.pop(0) if len(queue) > 1 else queue[0]

    return CodebaseAgent(retriever, SHOP, llm), prompts


def test_routing_matches_benchmark_types():
    questions = json.loads((ROOT / "benchmark/questions.json").read_text())
    wrong = [q["id"] for q in questions
             if route(q["question"]) != {"unanswerable": "question"}.get(q["type"], q["type"])]
    assert wrong == []


def test_answered_with_system_written_sources(retriever):
    state = agent(retriever, "`register_user` creates the account [E1].")[0].ask("register_user")
    assert state["status"] == "answered" and "auth/register.py lines" in state["sources"]


def test_bug_evidence_finds_login_and_get_user(retriever):
    state = agent(retriever, "A missing user is possible [E1].")[0].ask(NONE_ERROR)
    symbols = [c.symbol for c in state["evidence"].values()]
    assert symbols[0] == "login" and "UserService.get_user" in symbols


def test_traceback_frame_comes_first(retriever):
    query = 'Traceback:\n  File "/x/mini_shop/cart/cart.py", line 16, in add\nOutOfStockError: no'
    state = agent(retriever, "Stock check failed [E1].")[0].ask(query)
    assert state["evidence"]["E1"].symbol == "Cart.add"


def test_impact_report_reaches_prompt(retriever):
    bot, prompts = agent(retriever, "Callers are affected [E1].")
    bot.ask("What could break if I modify get_user()?")
    assert "Possible (not proven) dependants" in prompts[0] and "auth/login.py::login" in prompts[0]


@pytest.mark.parametrize("reply", ["It uses `magic_auth` [E1].", "See [E99].", "No citation.",
                                   "In fake.py [E1].", "On line 12 [E1]."])
def test_bad_answers_are_retried_then_flagged(retriever, reply):
    bot, prompts = agent(retriever, reply)
    state = bot.ask("register_user")
    assert state["status"] == "unverified" and state["problems"] and len(prompts) == 2
    assert "Silently fix" in prompts[1]


def test_correction_and_refusal(retriever):
    fixed = agent(retriever, "No citation.", "Done [E1].")[0].ask("register_user")
    assert fixed["status"] == "answered" and fixed["attempts"] == 2
    refused = agent(retriever, "INSUFFICIENT")[0].ask("How are refund emails sent?")
    assert refused["status"] == "insufficient"


def test_missing_model_and_empty_question(retriever):
    state = CodebaseAgent(retriever, SHOP, None).ask("register_user")
    assert state["status"] == "generation_failed" and "auth/register.py" in state["answer"]
    with pytest.raises(ValueError):
        CodebaseAgent(retriever, SHOP, None).ask("  ")


def test_dynamic_dispatch_targets_are_retrieved(retriever):
    state = agent(retriever, "Unknown method [E1].")[0].ask("PaymentError: unsupported payment method: paypal")
    symbols = {c.symbol for c in state["evidence"].values()}
    assert {"MockGateway.charge_card", "MockGateway.charge_wallet"} <= symbols
    ok = agent(retriever, "There is no `charge_paypal` [E1].")[0].ask("PaymentError: unsupported payment method: paypal")
    assert ok["status"] == "answered"


def test_refusal_inside_a_sentence(retriever):
    reply = "Based on the evidence, it is **INSUFFICIENT** to explain this [E1]."
    state = agent(retriever, reply)[0].ask("How are refund emails sent?")
    assert state["status"] == "insufficient" and state["sources"] == ""


def test_cut_off_answer_is_not_accepted(retriever):
    def llm(prompt):
        return "Half an answer [E1] and then"
    llm.truncated = True
    state = CodebaseAgent(retriever, SHOP, llm).ask("register_user")
    assert state["status"] == "unverified" and "cut off" in state["problems"][0]


def test_refusal_on_the_last_line(retriever):
    reply = "The evidence does not explain it [E1]. " + "More detail here. " * 20 + "\n\nINSUFFICIENT"
    assert agent(retriever, reply)[0].ask("How are refund emails sent?")["status"] == "insufficient"


def test_library_eval_runs_with_fake_llm():
    from src.evaluation.library_eval import REPO, run
    from src.workspace import open_directory

    rows = run(open_directory(REPO, "library_hub", llm=lambda prompt: "INSUFFICIENT").agent)
    assert len(rows) == 7 and {r["status"] for r in rows} == {"insufficient"}


def test_dotted_runtime_name_is_allowed(retriever):
    query = "PaymentError: unsupported payment method: paypal"
    ok = agent(retriever, "`self.gateway.charge_paypal` does not exist [E1].")[0].ask(query)
    assert ok["status"] == "answered"
    bad = agent(retriever, "`self.magic.charge_paypal` does not exist [E1].")[0].ask(query)
    assert bad["status"] == "unverified"


@pytest.mark.parametrize("reply", ["There is no `remove` or `pop` here [E1].",
                                   "Add a `remove_member` method to the class [E1]."])
def test_builtin_and_proposed_names_are_allowed(retriever, reply):
    assert agent(retriever, reply)[0].ask("register_user")["status"] == "answered"


def test_invented_code_is_rejected_but_quoted_code_passes(retriever):
    invented = "Check it [E1].\n```python\nafter = inventory.available(product_id)\n```"
    state = agent(retriever, invented)[0].ask("register_user")
    assert state["status"] == "unverified" and "code that is not in the evidence" in state["problems"][0]
    quoted = "See [E1].\n```python\nreturn user_service.create_user(email, hash_password(password), name)\n```"
    assert agent(retriever, quoted)[0].ask("register_user")["status"] == "answered"
