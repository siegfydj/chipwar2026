"""R-034 bank briefing (docs/design/BANK_BRIEFING.md): optional three-question quiz when borrowing."""
import copy

import pytest

from chipwar import SemiconductorEngine
from chipwar import bank_briefing as bb
from chipwar import finance
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict


def game(seed=0, enabled=True, quarters=4):
    g = SemiconductorEngine(seed=seed, company="tsmc")
    g.event_defs = []
    g.cfg["bank_briefing"] = dict(g.cfg["bank_briefing"], enabled=enabled)
    for _ in range(quarters):
        g.pending_event = None
        g.player.cash = max(g.player.cash, 5000)
        try:
            g.step_quarter()
        except ActionError:
            g.auto_meeting()
            g.step_quarter()
    g.pending_event = None
    return g


def solve(g, wrong_from=99):
    """Answer every question correctly, except from question index ``wrong_from`` on."""
    b = g.briefing
    for i, q in enumerate(list(b["questions"])):
        bb.answer(g, q["answer"] if i < wrong_from else (q["answer"] + 1) % len(q["options"]))
    return g.briefing


def test_default_off():
    g = SemiconductorEngine(seed=1, company="tsmc")
    assert not bb.enabled(g) and g.briefing is None


def test_start_builds_three_questions_with_one_right_answer_each():
    g = game(1)
    b = bb.start(g, 50)
    assert len(b["questions"]) == 3
    for q in b["questions"]:
        assert len(q["options"]) == 3 and len(set(q["options"])) == 3 and 0 <= q["answer"] < 3


def test_perfect_score_cuts_rate_by_cap_and_books_loan():
    g = game(2)
    std = finance.loan_rate(g, "bank")
    bb.start(g, 50)
    cash0, n0 = g.player.cash, len(g.player.loans)
    b = solve(g)
    assert b["done"] and b["result"]["correct"] == 3
    assert len(g.player.loans) == n0 + 1 and g.player.cash == pytest.approx(cash0 + 50)
    assert g.player.loans[-1].rate == pytest.approx(max(0.005, std - 0.015))


@pytest.mark.parametrize("wrong_from,adj", [(0, 0.005), (1, 0.0), (2, -0.0075)])
def test_rate_by_correct_count(wrong_from, adj):
    g = game(3)
    std = finance.loan_rate(g, "bank")
    bb.start(g, 40)
    b = solve(g, wrong_from)
    assert b["result"]["correct"] == wrong_from
    assert g.player.loans[-1].rate == pytest.approx(max(0.005, std + adj))


def test_timeout_counts_as_wrong():
    g = game(4)
    bb.start(g, 30)
    for _ in range(3):
        bb.answer(g, -1)
    assert g.briefing["result"]["correct"] == 0


def test_standard_one_click_loan_unchanged_and_abandon_books_nothing():
    g = game(5)
    std = finance.loan_rate(g, "bank")
    bb.start(g, 20)
    n0 = len(g.player.loans)
    bb.abandon(g)
    assert g.briefing is None and len(g.player.loans) == n0
    loan = g.take_loan(20)
    assert loan.rate == pytest.approx(std)


def test_random_guessing_is_not_worse_than_standard_on_average():
    ev = sum(p * float(bb.DEFAULTS["rate_adj"][str(k)]) for k, p in
             {0: 8 / 27, 1: 12 / 27, 2: 6 / 27, 3: 1 / 27}.items())
    assert ev <= 0.0


def test_cannot_answer_without_briefing_or_after_done():
    g = game(6)
    with pytest.raises(ValueError):
        bb.answer(g, 0)
    bb.start(g, 20)
    solve(g)
    with pytest.raises(ValueError):
        bb.answer(g, 0)


def test_loan_limits_still_apply():
    g = game(7)
    with pytest.raises(ActionError):
        bb.start(g, 10 ** 9)


def test_save_roundtrip_midquiz_and_cleared_on_new_quarter():
    g = game(8)
    bb.start(g, 25)
    bb.answer(g, 0)
    h = from_dict(copy.deepcopy(to_dict(g)))
    assert h.briefing == g.briefing and bb.enabled(h)
    h.pending_event = None
    h.player.cash = max(h.player.cash, 5000)
    try:
        h.step_quarter()
    except ActionError:
        h.auto_meeting()
        h.step_quarter()
    assert h.briefing is None


def test_every_question_is_answerable_from_state():
    """The right option really is the player's number (numeric) or the idlest node (categorical)."""
    g = game(9, quarters=14)
    co = g.player
    for seed in range(20):
        g.rng.seed(seed)
        b = bb.start(g, 20)
        for q in b["questions"]:
            right = q["options"][q["answer"]]
            if q["text"].startswith("你現在的現金"):
                assert right == bb._fmt(co.cash)
            if q["text"].startswith("你目前的總負債"):
                assert right == bb._fmt(co.debt)
            if q["text"].startswith("你哪個製程"):
                cap, com = g.capacity_by_node(), g.committed_by_node()
                idle = {n: cap[n] - com.get(n, 0.0) for n in cap if cap[n] > 0}
                assert right == max(idle, key=idle.get)
        bb.abandon(g)
