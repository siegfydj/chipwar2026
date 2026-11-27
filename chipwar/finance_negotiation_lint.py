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
        if not set(cfg["kinds"]) <= {"bank_loan", "ipo", "bond", "secondary"}:
            errors.append("finance_negotiation.kinds must be a subset of bank_loan, ipo, bond, secondary")
        for kind in ("ipo", "secondary"):
            k = cfg[kind]
            if not 0 <= float(k["fee_pct"]) <= 10 or not 0 < float(k["discount_per_10"]) <= 0.05 \
                    or not 0 <= float(k["discount_cap_better"]) <= 0.1 or not 0 <= float(k["discount_cap_worse"]) <= 0.2 \
                    or not 0 < float(k["low_support_fraction_cap"]) <= 0.3 or int(k["refuse_cooldown"]) < 1:
                errors.append(f"finance_negotiation.{kind} settings out of range")
        bk = cfg["bond"]
        if not 0 <= float(bk["delegate_fee_pct"]) <= 5 or not 0 <= float(bk["manual_fee_pct"]) <= 5 \
                or not 0 < float(bk["rate_cap"]) <= 0.05 or not 0 < float(bk["limit_cap"]) <= 0.5:
            errors.append("finance_negotiation.bond settings out of range")
        for kind in ("bank_loan", "ipo", "bond", "secondary"):
            if kind not in doc.get("committees", {}):
                errors.append(f"committees: missing {kind}")
        col = cfg["collateral"]
        if not 0 < float(col["ltv"]) <= 1 or not 0 <= float(col["rate_discount"]) <= 0.02:
            errors.append("collateral ltv must be 0..1 and rate_discount 0..2%")
        if not 0 <= float(col["repay_fee_pct"]) <= 5 or not 0 < float(col["min_cash_pct"]) <= 100 \
                or not 0 < float(col["capex_cap_equity_pct"]) <= 500 or int(col["strikes_to_accelerate"]) < 1:
            errors.append("collateral fees/covenant settings out of range")
    except (KeyError, TypeError, ValueError) as e:
        errors.append(f"finance_negotiation config invalid: {e!r}")
    errors.extend(_lint_card_specials(data_dir))
    errors.extend(_lint_card_rules(json.loads((data_dir / "config.json").read_text(encoding="utf-8")).get("card_rules", {})))
    return errors


def _lint_card_specials(data_dir: Path) -> list:
    out = []
    try:
        doc = json.loads((data_dir / "card_specials.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"cannot read card_specials.json: {e}"]
    seen = set()
    for c in doc.get("cards", []):
        cid = c.get("id", "?")
        if cid in seen:
            out.append(f"{cid}: duplicate id")
        seen.add(cid)
        if c.get("special_kind") not in ("exempt", "trap"):
            out.append(f"{cid}: special_kind must be exempt or trap")
        if c.get("stance") not in ("DATA", "TRUST", "TERMS"):
            out.append(f"{cid}: stance must be DATA, TRUST or TERMS")
        if c.get("side") != "player" or c.get("effects"):
            out.append(f"{cid}: special cards are player cards without direct effects")
        if c.get("ap") not in (1, 2, 3):
            out.append(f"{cid}: ap must be 1..3")
        for key in ("name_zh", "name_en", "real_basis_zh", "flavor_zh", "flavor_en"):
            if not str(c.get(key, "")).strip():
                out.append(f"{cid}: missing {key}")
    kinds = {(c.get("special_kind"), c.get("stance")) for c in doc.get("cards", [])}
    for kind in ("exempt", "trap"):
        for stance in ("DATA", "TRUST", "TERMS"):
            if (kind, stance) not in kinds:
                out.append(f"missing {kind} card for stance {stance}")
    gseen = set()
    for g in doc.get("globals", []):
        gid = g.get("id", "?")
        if gid in gseen:
            out.append(f"{gid}: duplicate global id")
        gseen.add(gid)
        for key in ("name_zh", "name_en", "desc_zh", "desc_en"):
            if not str(g.get(key, "")).strip():
                out.append(f"{gid}: missing {key}")
        for k, v in list(g.get("stance_mult", {}).items()) + list(g.get("criterion_mult", {}).items()):
            if not isinstance(v, (int, float)) or not 0.25 <= v <= 2.0:
                out.append(f"{gid}: multiplier {k}={v!r} must be 0.25..2")
        if not isinstance(g.get("rival_ap_delta", 0), int) or abs(g.get("rival_ap_delta", 0)) > 2:
            out.append(f"{gid}: rival_ap_delta must be an integer within ±2")
    if len(gseen) < 4:
        out.append("need at least four global conditions")
    out.extend(_lint_gigo_cards(doc, seen))
    return out


def _lint_gigo_cards(doc: dict, seen: set) -> list:
    """T21 C5 GIGO family (docs/design/GIGO_CARD.md): two level-1, one level-2, one level-3, a lock, two curses."""
    out = []
    from .gigo import CURSE_IDS, GIGO_IDS
    ids = set()
    for c in doc.get("gigo_cards", []):
        cid = c.get("id", "?")
        if cid in seen or cid in ids:
            out.append(f"{cid}: duplicate id")
        ids.add(cid)
        kind = c.get("special_kind")
        if kind not in ("gigo", "lock", "curse"):
            out.append(f"{cid}: special_kind must be gigo, lock or curse")
        if c.get("stance") is not None:
            out.append(f"{cid}: GIGO-family cards have no stance")
        if c.get("side") != "player" or c.get("effects"):
            out.append(f"{cid}: GIGO-family cards are player cards without direct effects")
        if kind == "gigo" and c.get("gigo_level") not in (1, 2, 3):
            out.append(f"{cid}: gigo_level must be 1..3")
        if kind == "gigo" and c.get("ap") != c.get("gigo_level"):
            out.append(f"{cid}: a GIGO card costs AP equal to its level")
        if kind in ("lock", "curse") and c.get("ap") != 1:
            out.append(f"{cid}: lock and curse cost 1 AP")
        if (kind in ("curse", "gigo")) != bool(c.get("no_deck")):
            out.append(f"{cid}: exactly the curse and GIGO cards are no_deck")
        for key in ("name_zh", "name_en", "real_basis_zh", "flavor_zh", "flavor_en"):
            if not str(c.get(key, "")).strip():
                out.append(f"{cid}: missing {key}")
    if doc.get("gigo_cards"):
        levels = sorted(c.get("gigo_level") for c in doc["gigo_cards"] if c.get("special_kind") == "gigo")
        if levels != [1, 2, 3]:
            out.append("GIGO cards must be one each of level 1, 2 and 3")
        for cid in list(CURSE_IDS) + list(GIGO_IDS) + ["sp_gigo_lock"]:
            if cid not in ids:
                out.append(f"missing GIGO-family card {cid}")
    return out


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
    try:
        if int(s["max_exempt_per_meeting"]) < 0 or int(s["max_traps_face_down"]) < 0:
            out.append("special-card limits must be >= 0")
        if not -1.0 <= float(s["trap_effect_factor"]) <= 1.0:
            out.append("trap_effect_factor must be within -1..1")
        ot = s["overtime"]
        if not (0 <= int(ot["items_per_match"]) <= 3 and 5 <= int(ot["seconds"]) <= 60 and 1 <= int(ot["max_per_round"]) <= 3):
            out.append("card_rules.overtime out of range (items 0..3, seconds 5..60, max_per_round 1..3)")
        rs = s["rival_specials"]
        if any(int(rs.get(k, -1)) not in (0, 1, 2) for k in ("easy", "normal", "hard")):
            out.append("card_rules.rival_specials must map easy/normal/hard to 0, 1 or 2")
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        out.append(f"card_rules special config invalid: {e!r}")
    if "gigo" in s:
        out.extend(_lint_gigo_cfg(s["gigo"]))
    return out


def _lint_gigo_cfg(g: dict) -> list:
    out = []
    try:
        if int(g["player_max_per_meeting"]) not in (0, 1, 2):
            out.append("card_rules.gigo.player_max_per_meeting must be 0..2")
        if not (0 <= float(g["lv2_trust_loss"]) <= 5 and 0 <= float(g["lv3_trust_loss"]) <= 5):
            out.append("card_rules.gigo trust losses must be 0..5")
        cu = g["curses"]
        if not (0 <= int(cu["max_per_meeting"]) <= 2 and 0 <= int(cu["ap_penalty"]) <= 2):
            out.append("card_rules.gigo.curses: max_per_meeting 0..2, ap_penalty 0..2")
        r = g["rival"]
        if any(int(r.get(k, -1)) not in (0, 1, 2) for k in ("easy", "normal", "hard")):
            out.append("card_rules.gigo.rival must map easy/normal/hard to 0, 1 or 2")
        if not 0 < float(r["rival_trigger"]) <= float(r["rival_lv2_trigger"]) <= 50:
            out.append("card_rules.gigo.rival triggers must satisfy 0 < rival_trigger <= rival_lv2_trigger <= 50")
        if not (0 <= int(g["lock"]["max_per_meeting"]) <= 2 and 0 <= int(g["lock"]["backfire_rival_ap"]) <= 2):
            out.append("card_rules.gigo.lock out of range (0..2)")
        if not 0 <= int(g["ui_timer_cut_seconds"]) <= 20:
            out.append("card_rules.gigo.ui_timer_cut_seconds must be 0..20")
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        out.append(f"card_rules.gigo config invalid: {e!r}")
    return out
