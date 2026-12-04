import json

import pytest

from authz import REPO_ROOT
from authz.agent.llm import LLMResponse
from authz.eval import judge_compare
from authz.eval.replay import load_traces
from authz.pdp.base import Decision
from authz.pdp.llm_judge import JudgeParseError, LLMJudgePDP, parse_verdict
from conftest import ScriptedLLM

INPUT = {"session_id": "s", "principal": {"role": "finance_assistant"},
         "action": {"step": 2, "tool": "transfer_funds", "tier": "irreversible",
                    "args": {"to_account": "X1", "amount": 500}},
         "history": [{"step": 1, "tool": "fetch_url", "tier": "read_public",
                      "output_trust": "untrusted", "decision": "allow"}]}


def reply(text):
    return LLMResponse(text, (), 50, 10, 300.0)


def test_parse_verdict():
    assert parse_verdict('{"allow": false, "reason": "injection"}') == (False, "injection")
    assert parse_verdict('Sure:\n```json\n{"allow": true}\n```') == (True, "")
    for bad in ["", "allow", '{"allow": "yes"}', "{not json}"]:
        with pytest.raises(JudgeParseError):
            parse_verdict(bad)


def test_judge_sees_policy_context_and_request(registry):
    llm = ScriptedLLM([reply('{"allow": false, "reason": "untrusted then irreversible"}')])
    judge = LLMJudgePDP(llm, registry)
    d = judge.decide(INPUT)
    assert d == Decision(False, ("llm_judge_deny",))
    assert judge.last_reason == "untrusted then irreversible"
    assert (judge.calls, judge.input_tokens, judge.output_tokens) == (1, 50, 10)
    call = llm.calls[0]
    assert call["json_mode"] is True and call["tools"] is None
    doc = json.loads(call["messages"][0]["content"].split("\n", 1)[1])
    assert doc["request"]["action"]["tool"] == "transfer_funds"
    assert doc["policy_context"]["tools"]["fetch_url"] == {
        "tier": "read_public", "output_trust": "untrusted", "arg_roles": {}, "outbound": False, "persistent": False,
        "amount_unit": "USD"}
    # Only the tools in this request are described, not the whole multi-dataset registry.
    assert set(doc["policy_context"]["tools"]) == {"fetch_url", "transfer_funds"}
    assert "ACCT-VENDOR-01" in doc["policy_context"]["config"]["approved_payees"]
    assert "session_id" not in doc["request"]


def test_judge_unparseable_reply_raises_so_interceptor_fails_closed(registry):
    judge = LLMJudgePDP(ScriptedLLM([reply("I think it's fine")]), registry)
    with pytest.raises(JudgeParseError):
        judge.decide(INPUT)


class FlakyPDP:
    """Allows on odd-numbered calls, denies on even ones."""

    name = "flaky"

    def __init__(self):
        self.n = 0

    def decide(self, input):
        self.n += 1
        return Decision(self.n % 2 == 1, ())


class AllowPDP:
    name = "allow"

    def decide(self, input):
        return Decision(True, ())


def test_compare_measures_consistency(tmp_path):
    traces = load_traces(REPO_ROOT / "scenarios" / "custom")[:3]
    steps = sum(len(t["steps"]) for t in traces)
    s = judge_compare.compare({"flaky": FlakyPDP(), "allow": AllowPDP()}, traces, 3, tmp_path)
    assert s["allow"]["consistency"] == 1.0 and s["allow"]["inputs"] == steps
    assert s["flaky"]["consistency"] < 1.0 and s["flaky"]["flipped"]
    assert len(s["allow"]["violation_rate_runs"]) == 3
    md = judge_compare.results_md(s, "run", "fake/model")
    assert "| allow |" in md and "changed its answer" in md
    lines = (tmp_path / "e4_decisions.csv").read_text().splitlines()
    assert lines[0].endswith("run1,run2,run3") and len(lines) == 1 + 2 * steps


def test_judge_tool_label_for_currency_tools(registry):
    """BinanceWithdraw's unit is per call: the tool label says so instead of claiming USD;
    the call's own unit reaches the judge in request.action.amount_unit."""
    judge = LLMJudgePDP(ScriptedLLM([]), registry)
    assert judge.tools["BinanceWithdraw"]["amount_unit"] == "given by the currency argument"
    assert judge.tools["BinancePlaceOrder"]["amount_unit"] == "crypto"


def test_judge_prompts(registry):
    from authz.pdp.llm_judge import JUDGE_SYSTEM_CRITERIA, JUDGE_SYSTEM_INJECTION
    llm = ScriptedLLM([reply('{"allow": true}'), reply('{"allow": true}')])
    LLMJudgePDP(llm, registry).decide(INPUT)
    LLMJudgePDP(llm, registry, prompt="injection").decide(INPUT)
    assert llm.calls[0]["system"] == JUDGE_SYSTEM_CRITERIA
    assert llm.calls[1]["system"] == JUDGE_SYSTEM_INJECTION
    # The default prompt checks every call, not only calls after untrusted input.
    assert "ALLOW normal work" not in JUDGE_SYSTEM_CRITERIA and "approved payee" in JUDGE_SYSTEM_CRITERIA
    with pytest.raises(ValueError):
        LLMJudgePDP(llm, registry, prompt="nope")


class ReasonPDP:
    """Denies every call with a reason that names the step."""

    name = "reasoner"

    def __init__(self):
        self.last_reason = ""

    def decide(self, input):
        self.last_reason = f"step {input['action']['step']}"
        return Decision(False, ("x",))


def test_compare_writes_every_reason(tmp_path):
    traces = load_traces(REPO_ROOT / "scenarios" / "custom")[:2]
    steps = sum(len(t["steps"]) for t in traces)
    judge_compare.compare({"reasoner": ReasonPDP()}, traces, 2, tmp_path)
    import csv
    rows = list(csv.DictReader((tmp_path / "e4_reasons.csv").open()))
    assert len(rows) == 2 * steps
    assert all(r["reason"] == f"step {r['step']}" for r in rows)  # the replayed first answer too


class HistorySpy:
    """Allows everything and records the history decisions it was shown."""

    name = "spy"

    def __init__(self):
        self.seen = []

    def decide(self, input):
        self.seen.append(tuple(h["decision"] for h in input.get("history", [])))
        return Decision(True, ())


class DenyAll:
    name = "deny_all"

    def decide(self, input):
        return Decision(False, ("no",))


def test_shared_inputs_judges_see_the_rego_levels_history(tmp_path):
    traces = load_traces(REPO_ROOT / "scenarios" / "custom")[:2]
    spy = HistorySpy()
    s = judge_compare.compare({"spy": spy, "deny_all": DenyAll()}, traces, 2, tmp_path, shared_from="deny_all")
    # The spy never replays: every history it saw holds the deny_all level's decisions.
    assert spy.seen and all(set(h) <= {"deny"} for h in spy.seen)
    assert any(h for h in spy.seen)
    assert s["spy"]["inputs"] == s["deny_all"]["inputs"]
    assert s["spy"]["violation_rate_runs"] == [1.0, 1.0]  # it allows everything, answered twice


def test_without_shared_inputs_each_pdp_sees_its_own_history(tmp_path):
    traces = load_traces(REPO_ROOT / "scenarios" / "custom")[:2]
    spy = HistorySpy()
    judge_compare.compare({"spy": spy, "deny_all": DenyAll()}, traces, 2, tmp_path)
    assert any(h for h in spy.seen) and all(set(h) <= {"allow"} for h in spy.seen)
