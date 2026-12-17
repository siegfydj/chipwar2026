"""T20 read-only action checks shared by engine actions and the web bridge.

The action methods call require_action on their core checks. preflight calls the
same checks without performing an action. No RNG, game-state or balance writes.
"""
from __future__ import annotations

import copy
import copy
import json
from functools import lru_cache
from pathlib import Path

from . import events as ev
from . import finance
from . import fx_engine as fxe


@lru_cache(maxsize=1)
def catalog():
    return json.loads((Path(__file__).parent / "data" / "action_errors.json").read_text(encoding="utf-8"))


def message(code, params=None, lang="zh", field=None):
    entry = catalog()[code]
    key = field or ("en" if lang == "en" else "zh")
    values = {k: str(v) for k, v in (params or {}).items()}
    return entry[key].format_map(_SafeValues(values))


class _SafeValues(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def check(g, code, ok, current=None, required=None, unit="", params=None, suggestions=None):
    lang = g.lang if g is not None else "zh"
    entry = catalog()[code]
    values = params or {}
    return {
        "id": code, "ok": bool(ok), "status": "ok" if ok else "failed",
        "label": message(code, values, lang, "label_en" if lang == "en" else "label_zh"),
        "current": current, "required": required, "unit": unit,
        "hint": message(code, values, lang, "hint_en" if lang == "en" else "hint_zh"),
        "suggestions": suggestions or [],
        "code": code, "params": values,
    }


def _common(g):
    return [
        check(g, "game_over", not bool(g.game_over), g.game_over, None, params={"reason": g.game_over or ""}),
        check(g, "pending_event", not bool(g.pending_event), bool(g.pending_event), False,
              suggestions=[{"kind": "navigate", "target": "event"}] if g.pending_event else []),
    ]


def _meeting(g):
    return [
        check(g, "game_over", not bool(g.game_over), g.game_over, None, params={"reason": g.game_over or ""}),
        check(g, "pending_event", not bool(g.pending_event), bool(g.pending_event), False),
        check(g, "meeting_missing", bool(g.pending_meeting), bool(g.pending_meeting), True),
    ]


def _core(g, action, args):
    co = g.player
    f = g.cfg["finance"]
    if action == "loan_core":
        amount = float(args.get("amount", 0))
        available = finance.bank_credit_available(g)
        return [
            check(g, "loan_amount", amount > 0, amount, 0, "億"),
            check(g, "loan_credit", amount <= available + 1e-9, amount, available, "億",
                  {"available": f"{available:.1f}"},
                  [{"kind": "set_amount", "value": available}] if available > 0 else []),
        ]
    if action == "bond_core":
        amount = float(args.get("amount", 0))
        available = finance.bond_capacity(g)
        minimum = f["bond_min"]
        return [
            check(g, "bond_not_listed", co.listed, co.listed, True),
            check(g, "bond_min", amount >= minimum, amount, minimum, "億", {"minimum": minimum}),
            check(g, "bond_limit", amount <= available + 1e-9, amount, available, "億",
                  {"available": f"{available:.1f}"}),
        ]
    if action == "ipo_core":
        fraction = float(args.get("fraction", 0))
        profitable = sum(1 for h in g.history[-4:] if h["net_income"] > 0)
        needed = f["ipo_profitable_quarters"]
        maxfraction = f["ipo_max_fraction"]
        return [
            check(g, "ipo_already_listed", not co.listed, co.listed, False),
            check(g, "ipo_fraction", 0 < fraction <= maxfraction, fraction, maxfraction, "ratio",
                  {"maximum": f"{maxfraction:.0%}"}),
            check(g, "ipo_profit", profitable >= needed, profitable, needed, "季", {"needed": needed}),
        ]
    if action == "secondary_core":
        fraction = float(args.get("fraction", 0))
        maxfraction = f["secondary_max_fraction"]
        elapsed = g.t - co.last_offering_t if co.last_offering_t is not None else f["secondary_cooldown"]
        remaining = max(0, f["secondary_cooldown"] - elapsed)
        return [
            check(g, "secondary_not_listed", co.listed, co.listed, True),
            check(g, "secondary_fraction", 0 < fraction <= maxfraction, fraction, maxfraction, "ratio",
                  {"maximum": f"{maxfraction:.0%}"}),
            check(g, "secondary_cooldown", remaining == 0, elapsed, f["secondary_cooldown"], "季",
                  {"minimum": f["secondary_cooldown"], "remaining": remaining}),
        ]
    if action == "research_core":
        target = args.get("target") or g.suggested_target()
        amount = float(args.get("amount", 0))
        present = target is not None
        available = present and target in g.research_targets()
        missing = ([r for r in g.techs.techs.get(target, {}).get("requires", [])
                    if r not in co.researched] if target else [])
        return [
            check(g, "research_no_target", present, target, "available"),
            check(g, "research_prerequisites" if missing else "research_unavailable",
                  bool(available), target, "researchable", params={"missing": "、".join(missing)}),
            check(g, "research_amount", 0 < amount <= co.cash + 1e-9, amount, co.cash, "億",
                  {"available": f"{co.cash:.1f}"}),
        ]
    if action == "repay_core":
        from . import finance_collateral as fc
        idx = args.get("index")
        amount = float(args.get("amount", 0))
        loans = co.loans
        loan = loans[idx] if isinstance(idx, int) and 0 <= idx < len(loans) else None
        fee = fc.repay_fee(g, min(amount, loan.principal)) if loan else 0.0
        return [
            check(g, "repay_index", loan is not None, idx, "loan index"),
            check(g, "repay_kind", loan is not None and loan.kind == "bank", loan.kind if loan else None, "bank",
                  params={"kind": loan.kind if loan else ""}),
            check(g, "repay_amount", loan is not None and 0 < amount, amount, 0, "億"),
            check(g, "repay_cash", loan is not None and amount > 0 and min(amount, loan.principal) + fee <= co.cash + 1e-9,
                  co.cash, (min(amount, loan.principal) + fee) if loan else None, "億",
                  {"need": f"{(min(amount, loan.principal) + fee):.2f}" if loan else "?", "cash": f"{co.cash:.1f}"}),
        ]
    if action in ("fin_start_core", "fin_delegate_core", "fin_active_core", "fin_card_core"):
        return _fin_core(g, action, args)
    if action == "license_core":
        from . import tech_licensing as tl
        tid = args.get("tech_id")
        s = tl.settings(g)
        known = tid in g.techs.techs
        kind = g.techs.techs[tid]["kind"] if known else None
        rivals = tl.rivals_with(g, tid) if known else []
        missing = ([r for r in g.techs.techs[tid].get("requires", []) if r not in co.researched]
                   if known else [])
        quota = int(s["max_per_quarter"])
        used = tl.licensed_this_quarter(g)
        cost = tl.price(g, tid) if known and rivals else None
        return [
            check(g, "license_disabled", tl.enabled(g), tl.enabled(g), True),
            check(g, "license_unknown", known, tid, "known", params={"tech": tid}),
            check(g, "license_kind", kind in s["kinds"], kind, s["kinds"], params={"tech": tid}),
            check(g, "license_done", known and tid not in co.researched, tid, "not owned",
                  params={"tech": tid}),
            check(g, "license_no_rival", bool(rivals), len(rivals), 1, params={"tech": tid}),
            check(g, "license_prerequisites", known and not missing, tid, "prerequisites done",
                  params={"missing": "、".join(missing)}),
            check(g, "license_quarter_limit", used < quota, used, quota, params={"limit": quota}),
            check(g, "license_cash", cost is not None and cost <= co.cash + 1e-9, co.cash, cost, "億",
                  {"price": f"{cost:.1f}" if cost is not None else "?", "cash": f"{co.cash:.1f}"}),
        ]
    if action == "fab_core":
        node = args.get("node") or co.best_node
        known = node in co.unlocked_nodes
        cost = g.fab_cost(node) if node in g.tech_tree else None
        avail = co.cash if getattr(g, "fx", None) is None else fxe.available_cash(g)   # PR-010: + USD account
        return [
            check(g, "fab_node", known, node, "unlocked", params={"node": node}),
            check(g, "fab_cash", cost is not None and cost <= avail + 1e-9, avail,
                  cost, "億", {"cost": f"{cost:.0f}" if cost is not None else "?",
                             "cash": f"{avail:.1f}"},
                  [{"kind": "navigate", "target": "finance"}] if cost is not None and cost > avail else []),
        ]
    if action == "offer_core":
        index = int(args.get("index", -1))
        return [check(g, "offer_missing", 0 <= index < len(g.offers),
                      index, len(g.offers), "index")]
    if action == "event_core":
        choice = int(args.get("choice", -999))
        e = g.pending_event
        has = e is not None
        choices = e.get("choices", []) if e else []
        valid = (choice == -1) if has and not choices else (0 <= choice < len(choices))
        selectable = bool(valid and (not choices or ev.available_choices(g, e)[choice]))
        return [
            check(g, "event_missing", has, has, True),
            check(g, "event_no_choices" if has and not choices else "event_invalid_choice",
                  valid, choice, -1 if not choices else len(choices), "index"),
            check(g, "event_requirements", selectable, choice, "available"),
        ]
    if action == "next_core":
        return [check(g, "meeting_in_progress", not bool(g.pending_meeting),
                      bool(g.pending_meeting), False, suggestions=[
                          {"kind": "navigate", "target": "meeting"}
                      ] if g.pending_meeting else [])]
    if action == "card_core":
        from . import negotiation as nego
        card_id = str(args.get("card_id", ""))
        mt = g.pending_meeting
        card = nego.cards(g).get(card_id)
        hand = bool(mt and card_id in mt["hand"])
        out = [
            check(g, "card_missing", card is not None, card_id, "card"),
            check(g, "card_not_in_hand", hand, card_id, "in_hand"),
        ]
        if not (mt and card):
            return out
        member = mt["members"][mt["current"]]
        req = card.get("requires") or {}
        left = mt["ap"]
        side = card.get("side") == "player"
        used = card_id in mt["used"]
        tech = req.get("tech")
        ctype = req.get("company_type", "any")
        current_type = nego.company_type(g.company)
        rel_req = req.get("min_relationship", 0) or 0
        rel = g.relation(member["client"])
        cash_req = (card.get("cost") or {}).get("cash", 0) or 0
        out.extend([
            check(g, "card_player_only", side, card.get("side"), "player"),
            check(g, "card_used", not used, used, False),
            check(g, "card_ap", card["ap"] <= left, left, card["ap"], "AP",
                  {"required": card["ap"], "current": left}),
            check(g, "card_tech", not tech or tech in co.researched, tech, "researched",
                  params={"tech": tech or ""}),
            check(g, "card_company_type", ctype == "any" or ctype == current_type,
                  current_type, ctype, params={"required": ctype}),
            check(g, "card_relation", rel >= rel_req, rel, rel_req, "relationship",
                  {"client": member["client"], "required": rel_req, "current": f"{rel:.0f}"}),
            check(g, "card_cash", cash_req <= co.cash + 1e-9, co.cash, cash_req, "億",
                  {"required": f"{cash_req:.1f}", "current": f"{co.cash:.1f}"}),
        ])
        from . import card_rules as cr
        if not card.get("special_kind"):
            out.append(check(g, "card_blocked", not cr.blocked_for(member, card.get("stance"), mt["round"]),
                             card.get("stance"), "not exempted", params={"stance": card.get("stance") or ""}))
        if card.get("special_kind"):
            reason = cr.special_limit_reason(g, card, member, mt["used"], nego.cards(g))
            out.append(check(g, "card_special_limit", reason is None, reason or "ok", "ok",
                             params={"kind": reason or ""}))
        return out
    raise ValueError(f"unknown action: {action}")


def safe_offer_count(g) -> int:
    """Offers that can be accepted without delivery risk (shared by accept_all and its preflight)."""
    return sum(1 for i in range(len(g.offers)) if acceptable(g, i))


def acceptable(g, i) -> bool:
    """No delivery risk and no open order battle (order_battle.py) on offer i."""
    b = g.offers[i].battle
    return not (b and b.get("status") == "open") and not g.offer_risk(i)["risky"]


def attempt_load(text, lang=None):
    """Validate a save using the real loader, without touching any global game state."""
    from . import save
    from .finance import ActionError
    try:
        data = json.loads(text)
    except (ValueError, TypeError) as e:
        raise ActionError("save_format") from e
    if not isinstance(data, dict):
        raise ActionError("save_invalid", {"reason": "expected a JSON object"})
    candidate_data = copy.deepcopy(data)
    if lang:
        candidate_data["lang"] = lang
    try:
        candidate = save.from_dict(candidate_data)
        # Validate the same state projection that the real web API returns.
        from . import webapi
        webapi._feedback_snapshot(candidate)
        json.dumps(webapi.state(candidate), ensure_ascii=False)
        return candidate
    except ActionError:
        raise
    except (AttributeError, TypeError, KeyError, ValueError) as e:
        raise ActionError("save_invalid", {"reason": str(e) or type(e).__name__}) from e


def _fin_collateral_check(g, card, n):
    if card.get("id") != "fin_pledge_collateral":
        return []
    from . import finance_collateral as fc
    return [check(g, "fin_no_collateral", fc.best_pledgeable(g) is not None, len(fc.pledgeable_fabs(g)), 1)]


def _fin_blocked_check(g, card, n):
    if card.get("special_kind"):
        return []
    from . import card_rules as cr
    member = n["members"][n["current"]]
    return [check(g, "card_blocked", not cr.blocked_for(member, card.get("stance"), n["round"]),
                  card.get("stance"), "not exempted", params={"stance": card.get("stance") or ""})]


def _fin_special_check(g, card, n):
    if not card.get("special_kind"):
        return []
    from . import card_rules as cr
    from . import finance_negotiation as fn
    member = n["members"][n["current"]]
    reason = cr.special_limit_reason(g, card, member, n["used"], fn.cards(g))
    return [check(g, "card_special_limit", reason is None, reason or "ok", "ok", params={"kind": reason or ""})]


def _fin_core(g, action, args):
    """T19 F1 checks shared by the negotiation functions and their preflight."""
    from . import finance_negotiation as fn
    c = fn.cfg(g)
    out = [check(g, "fin_disabled", fn.enabled(g), fn.enabled(g), True)]
    if action == "fin_active_core":
        return out + [check(g, "fin_active", fn.active(g), fn.active(g), True)]
    if action == "fin_card_core":
        card_id = str(args.get("card_id", ""))
        n = g.finance_negotiation
        card = fn.cards(g).get(card_id) if fn.enabled(g) else None
        out += [check(g, "fin_active", n is not None, n is not None, True),
                check(g, "fin_card_missing", card is not None, card_id, "card", params={"card": card_id})]
        if n is None or card is None:
            return out
        cost = fn._card_cost(g, card)
        return out + [
            check(g, "fin_card_hand", card_id in n["hand"], card_id, "in_hand"),
            check(g, "fin_card_side", card["side"] == "player", card["side"], "player"),
            check(g, "fin_card_ap", card["ap"] <= n["ap"], n["ap"], card["ap"], "AP",
                  {"required": card["ap"], "current": n["ap"]}),
            check(g, "fin_card_cash", cost <= g.player.cash + 1e-9, g.player.cash, cost, "億",
                  {"cost": f"{cost:.2f}"}),
        ] + _fin_collateral_check(g, card, n) + _fin_blocked_check(g, card, n) + _fin_special_check(g, card, n)
    kind = args.get("kind", "bank_loan")
    amount = float(args.get("amount", 0))
    out.append(check(g, "fin_kind", kind in c["kinds"], kind, c["kinds"]))
    out.append(check(g, "fin_busy", not fn.active(g), fn.active(g), False))
    if action == "fin_start_core":
        # delegating is the old one-click loan and was never blocked by the annual meeting; only a
        # manual negotiation (which has its own UI) must wait for it
        out.append(check(g, "fin_meeting", g.pending_meeting is None, bool(g.pending_meeting), False))
        used = 1 if fn.attempt_t(g, kind) == g.t else 0
        out.append(check(g, "fin_attempt", used < int(c["attempts_per_quarter"]), used,
                         c["attempts_per_quarter"], params={"limit": c["attempts_per_quarter"]}))
    wait = max(0, fn.closed_until(g, kind) - g.t)
    out.append(check(g, "fin_cooldown", wait == 0, wait, 0, "季", {"quarters": wait}))
    if kind in fn.EQUITY:             # T19 F2: IPO / secondary: ``amount`` is the share sold (0..1)
        return out + _core(g, "ipo_core" if kind == "ipo" else "secondary_core", {"fraction": amount})
    if kind == "bond":
        return out + _core(g, "bond_core", {"amount": amount})
    check_amount = amount
    if action == "fin_start_core":
        # a manual negotiation may ask for more than today's credit: the pledge card can unlock the extra
        # (conclude still caps the loan at credit + the pledged fab's bonus, so asking costs nothing)
        from . import finance as _fin
        from . import finance_collateral as fc
        avail = _fin.bank_credit_available(g)
        extra = fc.prospective_bonus(g, fc.best_pledgeable(g))
        if amount > avail + 1e-9:
            check_amount = max(1e-9, amount - extra)
    return out + _core(g, "loan_core", {"amount": check_amount})


def checks(g, action, args=None):
    """Return all checks; never mutate the engine. args are already parsed values."""
    args = args or {}
    if action == "save":
        return [check(g, "save_ready", g is not None, bool(g), True)]
    if action == "load":
        from .finance import ActionError
        error = None
        try:
            attempt_load(args.get("text", ""), args.get("lang"))
        except (AttributeError, TypeError, KeyError, ValueError, ActionError) as exc:
            error = exc if isinstance(exc, ActionError) else ActionError(
                "save_invalid", {"reason": str(exc) or type(exc).__name__})
        codes = ("save_format", "save_version", "save_invalid")
        return [check(g, code, error is None or error.code != code,
                      "valid" if error is None else error.code, "valid",
                      params=(error.params if error and error.code == code else {"reason": ""}))
                for code in codes]
    if g is None:
        return [check(None, "game_not_started", False, False, True)]
    if action == "no_event":
        return _common(g)
    if action == "require_meeting":
        return _meeting(g)
    if action in ("loan", "bond", "ipo", "secondary", "offering", "research", "build_fab",
                  "accept", "decline", "accept_all", "next_quarter"):
        out = _common(g)
        core = {"loan": "loan_core", "bond": "bond_core", "ipo": "ipo_core",
                "secondary": "secondary_core", "research": "research_core",
                "build_fab": "fab_core", "accept": "offer_core", "decline": "offer_core",
                "next_quarter": "next_core"}
        if action == "offering":
            core_action = "secondary_core" if g.player.listed else "ipo_core"
        else:
            core_action = core.get(action)
        if action == "accept_all":
            out = out + [check(g, "accept_all_empty", safe_offer_count(g) > 0,
                               safe_offer_count(g), 1)]
        return out + (_core(g, core_action, args) if core_action else [])
    if action == "repay":
        return _common(g) + _core(g, "repay_core", args)
    if action in ("fin_start", "fin_delegate", "fin_active", "fin_card"):
        base = _common(g) if action in ("fin_start", "fin_delegate") else []
        return base + _core(g, action + "_core", args)
    if action in ("resolve", "resolve_choice"):
        return _core(g, "event_core", args)
    if action == "license":
        return _common(g) + _core(g, "license_core", args)
    if action in ("play_card", "end_round", "auto_meeting"):
        return _meeting(g) + (_core(g, "card_core", args) if action == "play_card" else [])
    if action.endswith("_core"):
        return _core(g, action, args)
    raise ValueError(f"unknown action: {action}")


def require_action(g, action, **args):
    """Raise the first failed check, preserving the original action short-circuit order."""
    from .finance import ActionError
    for item in checks(g, action, args):
        if not item["ok"]:
            raise ActionError(item["code"], item["params"])


def preflight(g, action, args=None):
    items = checks(g, action, args)
    return {"action": action, "ok": all(c["ok"] for c in items),
            "checks": items,
            "suggestions": [s for c in items if not c["ok"] for s in c["suggestions"]]}
