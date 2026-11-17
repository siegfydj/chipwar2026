"""Lint for T19 finance negotiation data and config (finance_cards.json, config.finance_negotiation)."""
from __future__ import annotations

import json
from pathlib import Path

SIDES = ("player", "rival")
KINDS = ("bank_loan", "ipo", "bond", "offering", "any")


def lint_finance_negotiation(data_dir: Path) -> list:
    errors = []
    try:
        doc = json.loads((data_dir / "finance_cards.json").read_text(encoding="utf-8"))
        cfg = json.loads((data_dir / "config.json").read_text(encoding="utf-8")).get("finance_negotiation", {})
    except (OSError, ValueError) as e:
        return [f"cannot read finance negotiation data: {e}"]
    crit = doc.get("criteria", [])
    if len(crit) != 6 or len(set(crit)) != 6:
        errors.append("criteria must be six distinct names")
    seen = set()
    for c in doc.get("cards", []):
        cid = c.get("id", "?")
        if cid in seen:
            errors.append(f"{cid}: duplicate id")
        seen.add(cid)
        if c.get("side") not in SIDES:
            errors.append(f"{cid}: bad side")
        if c.get("kind") not in KINDS:
            errors.append(f"{cid}: bad kind")
        if c.get("stance") not in ("DATA", "TRUST", "TERMS"):
            errors.append(f"{cid}: stance must be DATA, TRUST or TERMS (T21)")
        if not isinstance(c.get("ap"), int) or not 1 <= c["ap"] <= 3:
            errors.append(f"{cid}: ap must be 1..3")
        for key in ("name_zh", "name_en", "real_basis_zh"):
            if not str(c.get(key, "")).strip():
                errors.append(f"{cid}: missing {key}")
        if not c.get("effects"):
            errors.append(f"{cid}: no effects")
        for e in c.get("effects", []):
            v = e.get("value")
            if e.get("criterion") not in crit:
                errors.append(f"{cid}: unknown criterion {e.get('criterion')!r}")
            if not isinstance(v, (int, float)) or not 1 <= abs(v) <= 5:
                errors.append(f"{cid}: effect value must be 1..5 in magnitude (T4 scale)")
            if (c.get("side") == "player") != (isinstance(v, (int, float)) and v > 0):
                errors.append(f"{cid}: player cards must be positive, rival cards negative")
        pct = (c.get("cost") or {}).get("cash_pct_of_amount", 0)
        if not isinstance(pct, (int, float)) or not 0 <= pct <= 5:
            errors.append(f"{cid}: cash_pct_of_amount must be 0..5")
    for kind, members in doc.get("committees", {}).items():
        for m in members:
            if sorted(m.get("weights", {})) != sorted(crit) or sum(m["weights"].values()) != 100:
                errors.append(f"committee {kind}/{m.get('id')}: weights must cover all criteria and sum to 100")
    try:
        if float(cfg["delegate_fee_pct"]) < 0 or float(cfg["manual_fee_pct"]) < 0:
            errors.append("fees must be >= 0")
        if not 0 < float(cfg["rate_cap"]) <= 0.05 or not 0 < float(cfg["limit_cap"]) <= 0.5:
            errors.append("rate_cap/limit_cap out of range")
        if not 0 <= float(cfg["refuse_below"]) < 50:
            errors.append("refuse_below must be below 50")
        if int(cfg["attempts_per_quarter"]) < 1:
            errors.append("attempts_per_quarter must be >= 1")
    except (KeyError, TypeError, ValueError) as e:
        errors.append(f"finance_negotiation config invalid: {e!r}")
    errors.extend(_lint_card_rules(json.loads((data_dir / "config.json").read_text(encoding="utf-8")).get("card_rules", {})))
    return errors


def _lint_card_rules(s: dict) -> list:
    try:
        win, lose = float(s["win_mult"]), float(s["lose_mult"])
    except (KeyError, TypeError, ValueError) as e:
        return [f"card_rules config invalid: {e!r}"]
    out = []
    if not 1.0 <= win <= 3.0:
        out.append("card_rules.win_mult must be 1..3")
    if not 0.0 <= lose <= 1.0:
        out.append("card_rules.lose_mult must be 0..1")
    if abs((win - 1.0) - (1.0 - lose)) > 0.5:
        out.append("card_rules multipliers should be roughly symmetric (win-1 vs 1-lose within 0.5)")
    return out
