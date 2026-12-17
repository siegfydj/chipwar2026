"""Bank briefing quiz (owner playtest 2026-12-02): a loan minigame of rock-paper-scissors counters.

Off unless config "loan_quiz".enabled. start() draws `rounds` questions, each from a hidden banker
persona (data/loan_quiz.json); the question text is the hint. The player answers each with one of
three styles: the persona's counter scores +1, its weakness -1, the third 0. submit() takes the bank
loan with the rate moved by score × rate_per_point, clamped to [min_adj, max_adj]. Skipping = the
ordinary loan at the ordinary rate. The quiz lives on eng.loan_quiz only (not saved: one dialog).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List

from . import finance
from .finance import ActionError

if TYPE_CHECKING:
    from .engine import SemiconductorEngine


def cfg(eng: "SemiconductorEngine") -> dict:
    return eng.cfg.get("loan_quiz") or {}


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


def _data(eng: "SemiconductorEngine") -> dict:
    d = getattr(eng, "_loan_quiz_data", None)
    if d is None:
        from .engine import load_json
        d = eng._loan_quiz_data = load_json("loan_quiz.json")
    return d


def start(eng: "SemiconductorEngine", amount: float) -> dict:
    from .action_checks import require_action
    eng._require_no_event()
    require_action(eng, "loan_core", amount=amount)
    d, lang = _data(eng), ("en" if eng.lang == "en" else "zh")
    ids = list(d["personas"])
    qs = []
    for _ in range(int(cfg(eng).get("rounds", 3))):
        pid = eng.rng.choice(ids)
        q = eng.rng.choice(d["personas"][pid]["questions"])
        qs.append({"persona": pid, "text": q[lang]})
    eng.loan_quiz = {"amount": float(amount), "questions": qs}
    return {"amount": amount, "questions": [q["text"] for q in qs],
            "styles": [{"id": k, "label": v[lang]} for k, v in d["styles"].items()],
            "base_rate": finance.loan_rate(eng, "bank")}


def score_answer(eng: "SemiconductorEngine", persona: str, style: str) -> int:
    p = _data(eng)["personas"][persona]
    return 1 if style == p["beats_by"] else -1 if style == p["loses_to_style"] else 0


def submit(eng: "SemiconductorEngine", answers: List[str]) -> dict:
    quiz = getattr(eng, "loan_quiz", None)
    if not quiz:
        raise ActionError("quiz_missing")
    styles = _data(eng)["styles"]
    if len(answers) != len(quiz["questions"]) or any(a not in styles for a in answers):
        raise ActionError("quiz_answers")
    c = cfg(eng)
    marks = [score_answer(eng, q["persona"], a) for q, a in zip(quiz["questions"], answers)]
    score = sum(marks)
    adj = max(c.get("min_adj", -0.015), min(c.get("max_adj", 0.005), -score * c.get("rate_per_point", 0.005)))
    eng.loan_quiz = None
    loan = finance.take_bank_loan(eng, quiz["amount"], rate_adj=adj)
    lang = "en" if eng.lang == "en" else "zh"
    personas = _data(eng)["personas"]
    return {"score": score, "marks": marks, "rate_adj": adj, "rate": loan.rate,
            "personas": [personas[q["persona"]][lang] for q in quiz["questions"]]}
