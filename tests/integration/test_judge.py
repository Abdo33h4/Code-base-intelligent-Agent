import pytest

from src.evaluation.judge_eval import CLAIMS, run
from src.verification.judge import review, split_claims
from src.workspace import open_directory
from src.evaluation.judge_eval import SHOP


def test_split_claims_skips_headings_and_code():
    answer = "## Cause\n1. `checkout` reserves stock before paying [E1].\n```\nx = 1\n```\nThank you."
    assert split_claims(answer) == ["`checkout` reserves stock before paying [E1]."]


def test_review_flags_and_refuses_partial_replies():
    assert review(lambda p: "1. OK\n**2.** WRONG: no raise", ["a", "b"], {}) == [{"claim": "b", "reason": "no raise"}]
    with pytest.raises(ValueError):
        review(lambda p: "1. OK", ["a", "b"], {})


def test_eval_scoring_with_a_fake_that_approves_everything():
    result = run(lambda p: "\n".join(f"{n}. OK" for n in range(1, len(CLAIMS) + 1)))
    assert (result["caught"], result["wrong_total"], result["false_alarms"]) == (0, 6, 0)


def test_reviewer_adds_warnings_and_its_failure_keeps_the_answer():
    answer = lambda p: "The function `register_user` creates the account [E1]."
    ws = open_directory(SHOP, "s", llm=answer, judge=lambda p: "1. WRONG: test")
    state = ws.agent.ask("register_user")
    assert state["status"] == "answered" and state["warnings"][0]["reason"] == "test"

    def broken(prompt):
        raise RuntimeError("rate limit")
    state = open_directory(SHOP, "s", llm=answer, judge=broken).agent.ask("register_user")
    assert state["status"] == "answered" and "rate limit" in state["review_status"]
