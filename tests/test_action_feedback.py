"""T20 Phase A contract tests: coded errors, bilingual checks and read-only preflight."""
import copy
import json

import pytest

from chipwar import action_checks, finance, save, webapi as w
from chipwar.engine import SemiconductorEngine


def unpack(raw):
    return json.loads(raw)


def snapshot():
    return copy.deepcopy(save.to_dict(w.G))


@pytest.mark.parametrize("language", ("zh", "en"))
def test_action_error_code_and_legacy_string(language):
    err = finance.ActionError("loan_credit", {"available": "8.3"})
    assert err.code == "loan_credit"
    assert err.params == {"available": "8.3"}
    assert ("8.3" in err.localized(language))
    assert finance.ActionError("legacy message").code is None
    assert str(finance.ActionError("legacy message")) == "legacy message"


@pytest.mark.parametrize("company", ("tsmc", "umc", "samsung", "globalfoundries"))
@pytest.mark.parametrize(
    "action,args,invoke",
    [
        ("loan", {"amount": 0}, lambda: w.loan(0)),
        ("loan", {"amount": 10**9}, lambda: w.loan(10**9)),
        ("bond", {"amount": 0}, lambda: w.bond(0)),
        ("offering", {"pct": 0}, lambda: w.offering(0)),
        ("research", {"amount": 0}, lambda: w.research(0)),
        ("research", {"amount": 10**9}, lambda: w.research(10**9)),
        ("build_fab", {}, lambda: w.build_fab()),
        ("accept", {"index": -1}, lambda: w.accept(-1)),
        ("decline", {"index": -1}, lambda: w.decline_offer(-1)),
        ("resolve", {"choice": 999}, lambda: w.resolve(999)),
        ("play_card", {"card_id": "no-such-card"}, lambda: w.play_card("no-such-card")),
        ("next_quarter", {}, lambda: w.next_quarter()),
    ],
)
def test_readonly_preflight_matches_actual_action(company, action, args, invoke):
    w.new_game(42, "zh", company=company)
    before = snapshot()
    pre = unpack(w.preflight(action, args))
    assert snapshot() == before, (company, action, "preflight mutated the game")
    assert pre["action"] == action
    assert pre["checks"]
    assert pre["ok"] == all(item["ok"] for item in pre["checks"])
    for item in pre["checks"]:
        assert set(("id", "ok", "status", "label", "current", "required",
                    "unit", "hint", "suggestions")) <= item.keys()
    actual = unpack(invoke())
    assert pre["ok"] == actual["ok"], (company, action, args, pre, actual["error"])
    if not actual["ok"]:
        assert actual["error"]
        assert actual.get("error_code") == next(
            item["code"] for item in pre["checks"] if not item["ok"]
        )


@pytest.mark.parametrize("language", ("zh", "en"))
def test_success_feedback_and_preflight_contract(language):
    w.new_game(17, language)
    w.G.pending_event = None  # isolate valid loan from generated opening event
    before = snapshot()
    pre = unpack(w.preflight("loan", {"amount": 1}))
    assert pre["ok"] and snapshot() == before
    result = unpack(w.loan(1))
    assert result["ok"], result.get("error")
    assert result["summary"]
    assert result["changes"]
    labels = [c["label"] for c in result["changes"]]
    assert ("Cash" if language == "en" else "現金") in labels
    assert ("Debt" if language == "en" else "負債") in labels
    assert all(set(("label", "before", "after", "unit")) <= c.keys()
               for c in result["changes"])


def test_all_checklist_not_just_first_failed_item():
    w.new_game(1, "zh", company="umc")
    checks = unpack(w.preflight("loan", {"amount": -1}))["checks"]
    assert len(checks) >= 4
    assert any(not c["ok"] for c in checks)
    assert any(c["ok"] for c in checks)


def test_pending_event_and_meeting_have_the_same_gate():
    w.new_game(8, "zh")
    w.G.pending_event = {"id": "manual", "title": "Manual", "choices": []}
    for action, args, invoke in [
        ("loan", {"amount": 1}, lambda: w.loan(1)),
        ("next_quarter", {}, w.next_quarter),
        ("accept_all", {}, w.accept_all),
    ]:
        pre = unpack(w.preflight(action, args))
        assert not pre["ok"]
        actual = unpack(invoke())
        assert not actual["ok"] and actual["error_code"] == "pending_event"


def test_save_load_contract_and_invalid_version():
    w.new_game(3, "en")
    raw = w.save_json()
    before = snapshot()
    assert unpack(w.preflight("save"))["ok"]
    assert unpack(w.preflight("load", {"text": raw}))["ok"]
    assert snapshot() == before
    assert unpack(w.save_feedback())["summary"]
    assert unpack(w.load_json(raw))["ok"]
    bad = json.loads(raw)
    bad["version"] = 999
    pre = unpack(w.preflight("load", {"text": json.dumps(bad)}))
    actual = unpack(w.load_json(json.dumps(bad)))
    assert not pre["ok"] and not actual["ok"]


def test_linter_rejects_missing_english_and_uncoded_raise(tmp_path):
    from chipwar.action_error_lint import lint_action_errors
    data = tmp_path / "data"
    data.mkdir()
    original = action_checks.catalog()
    bad = copy.deepcopy(original)
    bad["loan_credit"].pop("en")
    (data / "action_errors.json").write_text(json.dumps(bad), encoding="utf-8")
    for fname in ("engine.py", "finance.py", "negotiation.py", "webapi.py", "cli.py"):
        (tmp_path / fname).write_text("", encoding="utf-8")
    (tmp_path / "engine.py").write_text(
        'raise ActionError("not_a_code")\n', encoding="utf-8")
    errors = lint_action_errors(data)
    assert any("missing en" in e for e in errors)
    assert any("unknown action code" in e for e in errors)


def test_normal_engine_uses_shared_validation():
    g = SemiconductorEngine(seed=4)
    g.pending_event = None  # isolate invalid loan amount from opening event
    actual = action_checks.preflight(g, "loan", {"amount": 0})
    assert not actual["ok"]
    with pytest.raises(finance.ActionError) as exc:
        g.take_loan(0)
    assert exc.value.code == "loan_amount"
