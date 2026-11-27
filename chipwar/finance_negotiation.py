"""T19 F1: bank-loan negotiation (card battle with a fictional credit committee).

Spec: docs/design/FINANCE_NEGOTIATION.md §3, rulings PR-008. Pure logic; state lives in
``eng.finance_negotiation`` (plain JSON, saved with the game). Every number is in
``config.json -> finance_negotiation``; cards and committees in ``data/finance_cards.json``.

Design rules (lessons from Phase B, PR-006):
* No game time passes: the money arrives in the same quarter. Only the *number of tries* is limited.
* ``delegate`` = market-standard terms = today's rule (loan_rate, requested amount) + a small fee.
* Manual play shifts the terms relative to the delegate baseline: ``diff = final_support - baseline``;
  rate moves ``-rate_per_10 * diff / 10`` (capped), the granted amount moves ``+limit_per_10 * diff / 10``
  (capped, never above the request), so a bad negotiation is worse than delegating.
* Disabled (default) => nothing here runs and results are bit-identical to before.
* Support below ``refuse_below`` refuses the loan: cooldown quarters and a trust penalty.
* Randomness: one deck shuffle per negotiation with ``eng.rng`` (only when a manual negotiation starts).
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .finance import ActionError, Loan, loan_rate

DEFAULTS = {
    "enabled": False, "kinds": ["bank_loan"], "delegate_fee_pct": 0.2, "manual_fee_pct": 0.3,
    "rounds": 3, "ap_per_round": 3, "hand_size": 4,
    "committee_size": {"easy": 1, "normal": 2, "hard": 3},
    "rival_ap_per_round": {"easy": 2, "normal": 3, "hard": 4},
    "support_k": 12, "bar": 5.0, "refuse_below": 30, "clamp": [5, 95],
    "rate_per_10": 0.0025, "rate_cap": 0.01, "limit_per_10": 0.10, "limit_cap": 0.30,
    "attempts_per_quarter": 1, "refuse_cooldown": 2, "refuse_trust_loss": 3,
}


def cfg(eng) -> dict:
    c = dict(DEFAULTS)
    c.update(eng.cfg.get("finance_negotiation", {}))
    return c


def enabled(eng) -> bool:
    return bool(eng.cfg.get("finance_negotiation", {}).get("enabled", False))


def _data(eng) -> dict:
    d = getattr(eng, "_fin_data", None)
    if d is None:
        from .engine import load_json
        raw = load_json("finance_cards.json")
        d = {"criteria": tuple(raw["criteria"]), "cards": {c["id"]: c for c in raw["cards"]},
             "committees": raw["committees"]}
        eng._fin_data = d
    return d


def cards(eng) -> Dict[str, dict]:
    from . import card_rules as cr
    base = _data(eng)["cards"]
    return {**base, **cr.specials(eng)} if cr.enabled(eng) else base      # T21 C2 specials only when enabled


def criteria(eng) -> tuple:
    return _data(eng)["criteria"]


def _by_difficulty(eng, key: str) -> int:
    table = cfg(eng)[key]
    return int(table.get(eng.difficulty, table["normal"]))


# ------------------------------------------------------------------ kinds and per-kind tries
EQUITY = ("ipo", "secondary")
KINDS = ("bank_loan", "ipo", "bond", "secondary")
CARD_KIND = {"secondary": "offering"}            # finance_cards.json calls secondary offerings "offering"


def card_kind(kind: str) -> str:
    return CARD_KIND.get(kind, kind)


def kind_cfg(eng, kind: str) -> dict:
    return dict(cfg(eng).get(kind, {}))


def attempt_t(eng, kind: str) -> int:
    return eng.fin_attempt_t if kind == "bank_loan" else eng.fin_kind_state.get(kind, {}).get("attempt_t", -1)


def set_attempt(eng, kind: str) -> None:
    if kind == "bank_loan":
        eng.fin_attempt_t = eng.t
    else:
        eng.fin_kind_state.setdefault(kind, {})["attempt_t"] = eng.t


def closed_until(eng, kind: str) -> int:
    return eng.fin_cooldown_until if kind == "bank_loan" else eng.fin_kind_state.get(kind, {}).get("closed_until", -1)


def set_closed(eng, kind: str, until_t: int) -> None:
    if kind == "bank_loan":
        eng.fin_cooldown_until = until_t
    else:
        eng.fin_kind_state.setdefault(kind, {})["closed_until"] = until_t


# ------------------------------------------------------------------ scoring
def _clamp(x: float, lo: float = 0.0, hi: float = 10.0) -> float:
    return max(lo, min(hi, x))


def base_scores(eng, amount: float, kind: str = "bank_loan") -> Dict[str, float]:
    """The player's 0..10 standing on each criterion (the committee's bar is ``bar`` on each).

    Bank loan / bond use the credit view; IPO / secondary use the equity view where the ``collateral``
    slot means "market window" (pledged collateral is not applicable to equity)."""
    if kind in EQUITY:
        return _scores_equity(eng, kind)
    if kind == "bond":
        scores = _scores_bank(eng, amount)
        scores["collateral"] = 5.0                      # term structure: neutral
        scores["transparency"] = round(_clamp(5.0 + (2.0 if eng.player.listed else 0.0)), 6)
        return scores
    return _scores_bank(eng, amount)


def _scores_equity(eng, kind: str) -> Dict[str, float]:
    co = eng.player
    last4 = [h["net_income"] for h in eng.history[-4:]]
    profitable = sum(1 for x in last4 if x > 0)
    repayment = _clamp(2.0 + 2.0 * profitable)                     # profit stability
    pi = eng.node_order.index(co.best_node)
    leading = max((eng.node_order.index(r.node) for r in eng.rivals if r.node), default=pi)
    com = sum(eng.committed_by_node().values())
    cap = sum(eng.capacity_by_node().values())
    backlog = (com / cap) if cap > 0 else 0.0
    outlook = _clamp(5.0 + 1.5 * (pi - leading) + 2.0 * (backlog - 0.5))      # growth story
    trust = _clamp(co.trust / 10)                                  # ecosystem and reputation
    transparency = _clamp(5.0 + (2.0 if co.listed else 0.0))       # governance
    s = eng.market.sentiment
    price = _clamp(5.0 + 4.0 * (s - 1.0))                          # pricing climate
    window = _clamp(5.0 + 6.0 * (s - 1.0) - 40.0 * (eng.market.base_rate - 0.05))   # market window
    return {"repayment": round(repayment, 6), "collateral": round(window, 6), "outlook": round(outlook, 6),
            "trust": round(trust, 6), "transparency": round(transparency, 6), "price": round(price, 6)}


def _scores_bank(eng, amount: float) -> Dict[str, float]:
    from . import finance
    co = eng.player
    last = eng.history[-1] if eng.history else None
    interest = max(1e-6, sum(l.principal * l.rate / 4 for l in co.loans) + amount * 0.05 / 4)
    income = (last["net_income"] + interest) if last else 0.0
    coverage = income / interest
    repayment = _clamp(2.5 + coverage * 1.0)

    book = sum(f.book_value for f in co.fabs)
    collateral = _clamp(book / max(1.0, amount) * 2.5)

    pi = eng.node_order.index(co.best_node)
    leading = max((eng.node_order.index(r.node) for r in eng.rivals if r.node), default=pi)
    com = sum(eng.committed_by_node().values())
    cap = sum(eng.capacity_by_node().values())
    backlog = (com / cap) if cap > 0 else 0.0
    outlook = _clamp(5.0 + 1.5 * (pi - leading) + 2.0 * (backlog - 0.5))

    trust = _clamp(co.trust / 10)
    transparency = _clamp(5.0 + (2.0 if co.listed else 0.0))
    price = _clamp(5.0 - 3.0 * (finance.leverage(eng) - 0.5))
    return {"repayment": round(repayment, 6), "collateral": round(collateral, 6),
            "outlook": round(outlook, 6), "trust": round(trust, 6),
            "transparency": round(transparency, 6), "price": round(price, 6)}


def member_support(eng, member: dict) -> float:
    c = cfg(eng)
    lo, hi = c["clamp"]
    w = member["weights"]
    mods = member["mods"]
    p = sum(w[k] * (member["score"][k] + mods.get(k, 0.0)) for k in criteria(eng)) / 100.0
    b = c["bar"]
    return round(max(lo, min(hi, 50 + c["support_k"] * (p - b))), 6)


def overall_support(members: List[dict]) -> float:
    return round(sum(m["support"] for m in members) / len(members), 6)


# ------------------------------------------------------------------ terms
def standard_terms(eng, amount: float, kind: str = "bank_loan") -> dict:
    """Market-standard terms = the current rules (what delegating gets) plus the small service/underwriting fee.

    ``amount`` is the loan amount (bank, bond) or the share of post-offering shares sold (ipo, secondary)."""
    c = cfg(eng)
    if kind in EQUITY:
        k = kind_cfg(eng, kind)
        q = _quote(eng, amount, None)
        return {"kind": kind, "fraction": amount, "discount": q["discount"], "price": round(q["price"], 4),
                "proceeds": round(q["proceeds"], 4), "fee": round(q["proceeds"] * k["fee_pct"] / 100, 4), "refused": False}
    if kind == "bond":
        k = kind_cfg(eng, kind)
        return {"kind": "bond", "amount": amount, "rate": loan_rate(eng, "bond"),
                "fee": round(amount * k["delegate_fee_pct"] / 100, 4), "term": eng.cfg["finance"]["bond_term"], "refused": False}
    return {"kind": "bank_loan", "amount": amount, "rate": loan_rate(eng, "bank"),
            "fee": round(amount * c["delegate_fee_pct"] / 100, 4),
            "term": eng.cfg["finance"]["bank_term"], "refused": False}


def _quote(eng, fraction: float, discount: Optional[float]) -> dict:
    from . import finance
    return finance.offering_quote(eng, fraction, discount)


def manual_terms(eng, neg: dict, support: Optional[float] = None) -> dict:
    c = cfg(eng)
    kind = neg.get("kind", "bank_loan")
    support = overall_support(neg["members"]) if support is None else support
    diff = support - neg["baseline"]
    if kind in EQUITY:
        return _manual_equity(eng, neg, kind, support, diff)
    if kind == "bond":
        return _manual_bond(eng, neg, support, diff)
    rate_adj = max(-c["rate_cap"], min(c["rate_cap"], -c["rate_per_10"] * diff / 10))
    lim_adj = max(-c["limit_cap"], min(c["limit_cap"], c["limit_per_10"] * diff / 10))
    amount = neg["amount"]
    granted = round(amount * min(1.0, 1.0 + lim_adj), 4)
    fee = round(granted * c["manual_fee_pct"] / 100 + neg["card_cost"], 4)
    refused = support < c["refuse_below"]
    pledge = "fin_pledge_collateral" in neg.get("used", [])
    if pledge:
        from . import finance_collateral as fc
        if fc.best_pledgeable(eng) is not None:
            rate_adj -= float(fc.cfg(eng)["rate_discount"])
    return {"kind": "bank_loan", "amount": granted, "rate": max(0.005, round(loan_rate(eng, "bank") + rate_adj, 6)), "fee": fee,
            "term": eng.cfg["finance"]["bank_term"], "refused": refused, "support": round(support, 3),
            "baseline": neg["baseline"], "rate_adj": round(rate_adj, 6), "limit_adj": round(lim_adj, 6)}


def _manual_bond(eng, neg: dict, support: float, diff: float) -> dict:
    c = cfg(eng)
    k = kind_cfg(eng, "bond")
    rate_adj = max(-k["rate_cap"], min(k["rate_cap"], -k["rate_per_10"] * diff / 10))
    lim_adj = max(-k["limit_cap"], min(k["limit_cap"], k["limit_per_10"] * diff / 10))
    amount = neg["amount"]
    minimum = eng.cfg["finance"]["bond_min"]
    granted = round(max(min(amount, minimum), amount * min(1.0, 1.0 + lim_adj)), 4)     # never below the bond minimum
    fee = round(granted * k["manual_fee_pct"] / 100 + neg["card_cost"], 4)
    return {"kind": "bond", "amount": granted, "rate": max(0.005, round(loan_rate(eng, "bond") + rate_adj, 6)), "fee": fee,
            "term": eng.cfg["finance"]["bond_term"], "refused": support < c["refuse_below"], "support": round(support, 3),
            "baseline": neg["baseline"], "rate_adj": round(rate_adj, 6), "limit_adj": round(lim_adj, 6)}


def _manual_equity(eng, neg: dict, kind: str, support: float, diff: float) -> dict:
    """Better support -> smaller issue discount (cheaper capital); worse -> bigger discount; low support
    also caps how much you may sell. The delegate baseline is today's discount and the requested share."""
    c = cfg(eng)
    k = kind_cfg(eng, kind)
    base = eng.cfg["finance"]["offering_discount"]
    disc = base - k["discount_per_10"] * diff / 10
    disc = max(base - k["discount_cap_better"], min(base + k["discount_cap_worse"], disc))
    fraction = neg["amount"]
    capped = support < k["low_support"]
    if capped:
        fraction = min(fraction, k["low_support_fraction_cap"])
    q = _quote(eng, fraction, disc)
    fee = round(q["proceeds"] * k["fee_pct"] / 100 + neg["card_cost"], 4)
    return {"kind": kind, "fraction": round(fraction, 6), "discount": round(disc, 6), "price": round(q["price"], 4),
            "proceeds": round(q["proceeds"], 4), "fee": fee, "refused": support < c["refuse_below"],
            "support": round(support, 3), "baseline": neg["baseline"], "fraction_capped": capped}


# ------------------------------------------------------------------ lifecycle
def active(eng) -> bool:
    return eng.finance_negotiation is not None


def _members(eng, amount: float, kind: str = "bank_loan") -> List[dict]:
    scores = base_scores(eng, amount, kind)
    out = []
    for m in _data(eng)["committees"][kind][:_by_difficulty(eng, "committee_size")]:
        row = {"id": m["id"], "name": m["name_en"] if eng.lang == "en" else m["name_zh"],
               "persona": m["persona"], "weights": dict(m["weights"]), "score": dict(scores),
               "mods": {k: 0.0 for k in criteria(eng)}, "plays": [], "rival_used": [], "done": False}
        row["support"] = member_support(eng, row)
        out.append(row)
    return out


def _static_ok(card: dict, kind: str) -> bool:
    return card["kind"] in (card_kind(kind), "any")


def _refill(eng):
    n = eng.finance_negotiation
    from . import gigo
    while gigo.hand_count(n) < cfg(eng)["hand_size"] and n["deck"]:
        n["hand"].append(n["deck"].pop(0))


def start(eng, kind: str, amount: float) -> dict:
    """Open a manual negotiation. Counts as this quarter's attempt even if abandoned."""
    from .action_checks import require_action
    require_action(eng, "fin_start", kind=kind, amount=amount)
    c = cfg(eng)
    members = _members(eng, amount, kind)
    baseline = overall_support(members)
    from . import gigo
    deck = sorted(cid for cid, card in cards(eng).items() if card["side"] == "player" and _static_ok(card, kind)
                  and gigo.in_deck(card))
    eng.rng.shuffle(deck)
    from . import card_rules as cr
    eng.finance_negotiation = {
        "kind": kind, "amount": float(amount), "notional": _notional(eng, kind, float(amount)),
        "t": eng.t, "members": members, "current": 0, "round": 1,
        "ap": c["ap_per_round"], "hand": [], "deck": deck, "used": [], "baseline": baseline,
        "card_cost": 0.0, "bonus_ap": 0, "log": [], "global": cr.draw_global(eng)}
    set_attempt(eng, kind)
    gigo.start(eng, eng.finance_negotiation, "finance")     # C5: rival GIGO count and inherited curses (no rng)
    _refill(eng)
    _open_member(eng, members[0])
    eng.log(f"開啟{LABEL_ZH[kind]}談判：" + (f"{amount:.0%} 新股" if kind in EQUITY else f"{amount:.0f} 億") + f"，對手 {len(members)} 位委員")
    return view(eng)


def _open_member(eng, member: dict) -> None:
    """T21 C3 hooks when a member becomes current (hard banker: hidden trap + telegraph)."""
    from . import card_rules as cr
    if not cr.enabled(eng):
        return
    n = eng.finance_negotiation
    cr.setup_member(eng, member, n["deck"] + n["hand"], cards(eng))
    cr.telegraph_stance(eng, member, _peek_rival_first(eng, member))


def _peek_rival_first(eng, member: dict) -> Optional[dict]:
    """The card the banker would lead with next (read-only twin of rival_play's greedy choice)."""
    from . import card_rules as cr
    n = eng.finance_negotiation
    from . import gigo
    left = max(0, _by_difficulty(eng, "rival_ap_per_round") + cr.rival_ap_bonus(eng, n.get("global"))
               + gigo.rival_ap_delta(member, n["round"]))
    pool = cards(eng)
    deck = sorted(cid for cid, c in pool.items() if c["side"] == "rival" and _static_ok(c, n["kind"]))
    cand = [pool[cid] for cid in deck if cid not in member["rival_used"] and pool[cid]["ap"] <= left]
    cand = [c for c in cand if card_value(eng, member, c) < 0 and not cr.blocked(member, c.get("stance"))]
    return min(cand, key=lambda c: (card_value(eng, member, c), c["id"])) if cand else None


LABEL_ZH = {"bank_loan": "銀行融資", "ipo": "IPO", "bond": "公司債", "secondary": "現金增資"}


def _notional(eng, kind: str, amount: float) -> float:
    """The money a card's percentage cost is charged on: the loan amount, or the expected offering proceeds."""
    return _quote(eng, amount, None)["proceeds"] if kind in EQUITY else amount


def _card_cost(eng, card: dict) -> float:
    n = eng.finance_negotiation
    return round(n.get("notional", n["amount"]) * float((card.get("cost") or {}).get("cash_pct_of_amount", 0)) / 100, 4)


def _apply(eng, member: dict, card: dict, factor: float = 1.0):
    from . import card_rules as cr
    gid = (eng.finance_negotiation or {}).get("global")
    mult = cr.multiplier(eng, member["plays"], card["side"], card, cards(eng), gid) * factor   # 1.0 unless enabled
    for e in card["effects"]:
        member["mods"][e["criterion"]] = (member["mods"].get(e["criterion"], 0.0)
                                          + float(e["value"]) * mult * cr.criterion_factor(eng, gid, e["criterion"]))


def play_card(eng, card_id: str) -> dict:
    from .action_checks import require_action
    require_action(eng, "fin_card", card_id=card_id)
    n = eng.finance_negotiation
    card = cards(eng)[card_id]
    member = n["members"][n["current"]]
    from . import gigo
    gigo.snapshot(eng, member, n["round"])                  # C5: round-start scores, for a later void
    cost = _card_cost(eng, card)
    n["card_cost"] = round(n["card_cost"] + cost, 4)
    n["ap"] -= card["ap"]
    n["hand"].remove(card_id)
    n["used"].append(card_id)
    member["plays"].append({"side": "player", "card": card_id, "round": n["round"]})
    if card.get("special") == "defer":
        # "delay the application": no more cards this round, +1 AP next round (no game time passes)
        n["ap"] = 0
        n["bonus_ap"] += 1
    from . import card_rules as cr
    factor = cr.rival_trap_factor(eng, member, card)          # hard banker's hidden trap
    _apply(eng, member, card, 1.0 if factor is None else factor)
    if factor is not None:
        member["plays"][-1]["trapped"] = "rival"
        n["ap"] = max(0, n["ap"] - int(cr.cfg(eng)["trap_rival_ap_penalty"]))
    if card.get("special_kind"):
        cr.apply_special(eng, member, card, n["round"])
        if card["special_kind"] in gigo.KINDS:
            gigo.player_special(eng, n, member, card, n["round"], cfg(eng)["rounds"], "finance")
    member["support"] = member_support(eng, member)
    return view(eng)


def card_value(eng, member: dict, card: dict) -> float:
    from . import card_rules as cr
    mult = cr.multiplier(eng, member["plays"], card["side"], card, cards(eng))
    return sum(member["weights"][e["criterion"]] * e["value"] * mult for e in card["effects"]) / card["ap"]


def rival_play(eng, member: dict) -> List[str]:
    """The skeptical banker answers: greedy on weighted damage per AP, each card once per member."""
    from . import card_rules as cr
    n = eng.finance_negotiation
    from . import gigo
    left = max(0, _by_difficulty(eng, "rival_ap_per_round") + cr.rival_ap_bonus(eng, n.get("global"))
               + gigo.rival_ap_delta(member, n["round"]))
    deck = sorted(cid for cid, c in cards(eng).items() if c["side"] == "rival" and _static_ok(c, n["kind"]))
    played = []
    while True:
        cand = [cards(eng)[cid] for cid in deck if cid not in member["rival_used"] and cards(eng)[cid]["ap"] <= left]
        cand = [c for c in cand if card_value(eng, member, c) < 0 and not cr.blocked(member, c.get("stance"))]
        if not cand:
            return played
        best = min(cand, key=lambda c: (card_value(eng, member, c), c["id"]))
        left -= best["ap"]
        member["rival_used"].append(best["id"])
        member["plays"].append({"side": "rival", "card": best["id"], "round": n["round"]})
        trap = cr.pop_trap(eng, member, best.get("stance"))
        if trap:
            member["plays"][-1]["trapped"] = True
            _apply(eng, member, best, factor=cr.cfg(eng)["trap_effect_factor"])
            left = max(0, left - int(cr.cfg(eng)["trap_rival_ap_penalty"]))
        else:
            _apply(eng, member, best)
        member["support"] = member_support(eng, member)
        played.append(best["id"])


def end_round(eng) -> Optional[dict]:
    """Close the round; returns the result dict when the negotiation concluded, else None."""
    from .action_checks import require_action
    require_action(eng, "fin_active")
    c = cfg(eng)
    n = eng.finance_negotiation
    member = n["members"][n["current"]]
    from . import gigo
    if not gigo.before_rival(eng, n, member, n["round"]):    # C5: a GIGO ends the round without the banker
        rival_play(eng, member)
    from . import card_rules as cr
    cr.end_round_cleanup(member)
    member["blocked"] = [b for b in member.get("blocked", []) if b["round"] > n["round"]]
    if n["round"] < c["rounds"]:
        cr.rival_exempt_after_round(eng, member, member["plays"], cards(eng), n["round"])   # blocks next round
        n["round"] += 1
        n["ap"] = gigo.round_ap(eng, c["ap_per_round"] + n["bonus_ap"], n)
        n["bonus_ap"] = 0
        if cr.enabled(eng):
            cr.telegraph_stance(eng, member, _peek_rival_first(eng, member))
        if gigo.skip_round(member, n["round"]):         # level 2/3 GIGO swallows this round too
            return end_round(eng)
        return None
    member["done"] = True
    nxt = next((i for i, m in enumerate(n["members"]) if not m["done"]), None)
    if nxt is None:
        return conclude(eng)
    n["current"], n["round"], n["ap"], n["bonus_ap"] = nxt, 1, gigo.round_ap(eng, c["ap_per_round"], n), 0
    _refill(eng)
    _open_member(eng, n["members"][nxt])
    return None


def _probe(eng, member: dict, card: dict) -> float:
    """Support after this card (read-only; ignores a hidden trap, which staff cannot see)."""
    import copy
    m = copy.deepcopy(member)
    _apply(eng, m, card)
    return member_support(eng, m)


def auto_play(eng) -> List[str]:
    """Greedy play of the current round (staff / 'play it for me'): best weighted value per AP."""
    n = eng.finance_negotiation
    member = n["members"][n["current"]]
    from . import gigo
    played = gigo.auto_discard(eng, n, lambda cid: play_card(eng, cid))    # C5: drop curses first
    while True:
        cand = []
        for cid in n["hand"]:
            card = cards(eng)[cid]
            from .action_checks import checks
            if all(i["ok"] for i in checks(eng, "fin_card", {"card_id": cid})) and card_value(eng, member, card) > 0 \
                    and (not gigo.enabled(eng) or gigo.staff_ok(eng, n, member, n["round"], _probe(eng, member, card))):
                cand.append(card)
        if not cand:
            return played
        best = min(cand, key=lambda c: (-card_value(eng, member, c), c["id"]))
        play_card(eng, best["id"])
        played.append(best["id"])


def auto_negotiation(eng) -> dict:
    """Finish the whole negotiation with greedy play."""
    from .action_checks import require_action
    require_action(eng, "fin_active")
    while True:
        auto_play(eng)
        res = end_round(eng)
        if res is not None:
            return res


def _refuse(eng, kind: str, terms: dict, label: str) -> dict:
    """A refused negotiation closes that financing window for a while and costs a little trust."""
    c = cfg(eng)
    k = kind_cfg(eng, kind) if kind != "bank_loan" else c
    quarters = int(k.get("refuse_cooldown", c["refuse_cooldown"]))
    set_closed(eng, kind, eng.t + quarters)
    eng.player.trust = max(0.0, eng.player.trust - float(k.get("refuse_trust_loss", c["refuse_trust_loss"])))
    eng.log(f"{LABEL_ZH[kind]}被拒絕（{label}）：支持度 {terms['support']:.0f}，{quarters} 季內不再受理")
    return {"ok": False, "refused": True, **terms}


def _book(eng, terms: dict, label: str, fab=None, covenants: Optional[dict] = None) -> dict:
    """Book a bank-loan outcome (kept as the F1/F1b entry point)."""
    set_attempt(eng, "bank_loan")
    if terms["refused"]:
        return _refuse(eng, "bank_loan", terms, label)
    loan = Loan("bank", terms["amount"], terms["rate"], terms["term"])
    if fab is not None:                                  # T19 F1b: pledged fab (rate discount already in terms)
        loan.collateral_fab = fab.name
    if covenants:
        loan.covenants = dict(covenants)
    eng.player.loans.append(loan)
    eng.player.cash += terms["amount"] - terms["fee"]
    extra = (f"，質押 {fab.name}" if fab is not None else "") + (
        f"，限制條款（最低現金 {covenants['min_cash']:.0f} 億、單廠資本支出上限 {covenants['capex_cap']:.0f} 億）" if covenants else "")
    eng.log(f"{label}：借款 {terms['amount']:.1f} 億，年利率 {loan.rate:.2%}，手續費 {terms['fee']:.2f} 億，{loan.quarters_left} 季攤還{extra}")
    return {"ok": True, "refused": False, **terms, "collateral_fab": loan.collateral_fab, "covenants": dict(loan.covenants)}


def _book_bond(eng, terms: dict, label: str, rate_adj: float) -> dict:
    from . import finance
    set_attempt(eng, "bond")
    if terms["refused"]:
        return _refuse(eng, "bond", terms, label)
    finance.issue_bond(eng, terms["amount"], rate_adj=rate_adj, fee=terms["fee"])
    loan = eng.player.loans[-1]
    eng.log(f"{label}：發行公司債 {terms['amount']:.1f} 億，票面利率 {loan.rate:.2%}，費用 {terms['fee']:.2f} 億")
    return {"ok": True, "refused": False, **terms, "rate": loan.rate}


def _book_equity(eng, kind: str, terms: dict, label: str) -> dict:
    from . import finance
    set_attempt(eng, kind)
    if terms["refused"]:
        return _refuse(eng, kind, terms, label)
    fn = finance.ipo if kind == "ipo" else finance.secondary_offering
    proceeds = fn(eng, terms["fraction"], discount=terms["discount"], fee=terms["fee"])
    eng.log(f"{label}：{LABEL_ZH[kind]}釋出 {terms['fraction']:.0%}，折價 {terms['discount']:.0%}，募得 {proceeds:.1f} 億，費用 {terms['fee']:.2f} 億")
    return {"ok": True, "refused": False, **terms, "proceeds": round(proceeds, 4)}


def conclude(eng) -> dict:
    n = eng.finance_negotiation
    kind = n.get("kind", "bank_loan")
    if kind != "bank_loan":
        return _conclude_other(eng, n, kind)
    terms = manual_terms(eng, n)
    from . import finance
    from . import finance_collateral as fc
    # T19 F1b: the pledge / covenant cards change the loan itself, not just the support score
    fab = fc.best_pledgeable(eng) if "fin_pledge_collateral" in n["used"] else None
    covenants = fc.make_covenants(eng, terms["amount"]) if "fin_accept_covenants" in n["used"] else None
    if fab is not None:
        terms["rate"] = max(0.005, round(terms["rate"] - float(fc.cfg(eng)["rate_discount"]), 6))
    # the granted amount must still satisfy today's credit rule (plus the pledged fab's credit bonus)
    limit = finance.bank_credit_available(eng) + fc.prospective_bonus(eng, fab)
    terms["amount"] = round(min(terms["amount"], limit), 4)
    if terms["amount"] <= 0:
        terms["refused"] = True
    if covenants:
        covenants = fc.make_covenants(eng, terms["amount"])
    baseline_rate = standard_terms(eng, n["amount"])["rate"]      # before the new loan changes leverage
    res = _book(eng, terms, "融資談判", fab=None if terms["refused"] else fab, covenants=None if terms["refused"] else covenants)
    res["delegate_baseline"] = baseline_rate
    res["plays"] = [p["card"] for m in n["members"] for p in m["plays"] if p["side"] == "player"]
    eng.finance_negotiation = None
    return res


def _conclude_other(eng, n: dict, kind: str) -> dict:
    """Conclude a bond / IPO / secondary negotiation: the terms are re-checked against today's limits."""
    from . import finance
    terms = manual_terms(eng, n)
    baseline = standard_terms(eng, n["amount"], kind)
    if kind == "bond":
        terms["amount"] = round(min(terms["amount"], finance.bond_capacity(eng)), 4)
        if terms["amount"] < eng.cfg["finance"]["bond_min"] - 1e-9:
            terms["refused"] = True
        res = _book_bond(eng, terms, "債券談判", terms["rate_adj"])
        res["delegate_baseline"] = baseline["rate"]
    else:
        res = _book_equity(eng, kind, terms, "股權談判")
        res["delegate_baseline"] = baseline["discount"]
    res["plays"] = [p["card"] for m in n["members"] for p in m["plays"] if p["side"] == "player"]
    eng.finance_negotiation = None
    return res


def delegate(eng, kind: str, amount: float) -> dict:
    """'Let the finance team handle it': market-standard terms, small fee, no special cards."""
    from .action_checks import require_action
    require_action(eng, "fin_delegate", kind=kind, amount=amount)
    terms = standard_terms(eng, amount, kind)
    if kind == "bond":
        return _book_bond(eng, terms, "委任財務團隊", 0.0)
    if kind in EQUITY:
        return _book_equity(eng, kind, terms, "委任承銷團隊")
    return _book(eng, terms, "委任財務團隊")


def abandon(eng) -> dict:
    from .action_checks import require_action
    require_action(eng, "fin_active")
    eng.finance_negotiation = None
    eng.log("放棄融資談判")
    return {"ok": True, "abandoned": True}


def _rules_on(eng) -> bool:
    from . import card_rules as cr
    return cr.enabled(eng)


def _preview(eng, member: dict, card: dict) -> dict:
    from . import card_rules as cr
    return cr.preview(eng, member["plays"], card["side"], card, cards(eng),
                      (eng.finance_negotiation or {}).get("global"))


def _public(eng, member: dict, n: dict) -> dict:
    from . import card_rules as cr
    return cr.public_view(eng, member, n.get("global"))


def view(eng) -> Optional[dict]:
    """UI projection of the active negotiation (read-only)."""
    n = eng.finance_negotiation
    if n is None:
        return None
    terms = manual_terms(eng, n)
    m = n["members"][n["current"]]
    return {"kind": n["kind"], "amount": n["amount"], "round": n["round"], "rounds": cfg(eng)["rounds"],
            "ap": n["ap"], "baseline": n["baseline"],
            "hand": [dict(cards(eng)[c], rules=_preview(eng, m, cards(eng)[c])) for c in n["hand"]],
            "rules_enabled": _rules_on(eng),
            "support": overall_support(n["members"]), "terms": terms,
            "standard": standard_terms(eng, n["amount"], n.get("kind", "bank_loan")), "current": n["current"],
            "specials": _public(eng, m, n),
            "members": [{"id": x["id"], "name": x["name"], "persona": x["persona"], "support": x["support"],
                         "weights": x["weights"], "mods": x["mods"], "score": x["score"], "done": x["done"],
                         "plays": x["plays"]} for x in n["members"]],
            "current_member": m["id"]}
