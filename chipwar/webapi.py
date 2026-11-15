"""JSON bridge for the browser UI (Pyodide). Every function returns a JSON string:
{"ok": bool, "error": str|None, "state": {...}}  (save_json returns the save file text).
"""
from __future__ import annotations

import json
import math
from typing import Optional

from . import competitors as comp
from . import events as ev
from . import market as mkt
from . import negotiation as nego
from . import finance
from . import i18n
from . import save
from . import traits as tr
from .engine import SemiconductorEngine
from .finance import ActionError

G: Optional[SemiconductorEngine] = None
LAST_REPORT: Optional[dict] = None
LAST_MEETING: Optional[dict] = None


def _r(v, n=2):
    return round(v, n) if isinstance(v, float) else v




def _event_category(event_id: str) -> str:
    """Map stable event IDs to procedural icon categories; never inspect display copy."""
    key = (event_id or "").lower()
    disaster = {
        "rand_power_outage", "921_earthquake", "sars_outbreak", "tohoku_quake",
        "pandemic_shortage_2020", "drought_crisis", "taiwan_quake_2024", "fab_contamination",
    }
    geopolitics = {"huawei_export_ban", "us_tariffs_2025", "spec_taiwan_strait"}
    technology = {
        "tech_transfer", "copper_lowk", "65nm_competition", "40nm_ramp", "28nm_battle",
        "euv_consortium", "finfet_transition", "info_packaging", "7nm_race", "gf_drop_7nm",
        "gf_7nm_decision", "euv_mass_production", "2nm_mass_production", "spec_high_na_euv",
        "spec_backside_power", "spec_cpo_photonics",
    }
    customer = {"rand_customer_bankruptcy", "apple_a8_order", "trust_crisis"}
    if key in disaster or any(x in key for x in ("earthquake", "quake", "flood", "typhoon", "fire", "accident", "outage")):
        return "disaster"
    if key in geopolitics or any(x in key for x in ("export", "sanction", "embargo", "trade_war", "geopolit", "tariff", "strait")):
        return "geopolitics"
    if key in technology or any(x in key for x in ("node", "euv", "litho", "process", "technology", "tech_", "yield", "fab_", "nm_")):
        return "technology"
    if key in customer or any(x in key for x in ("customer", "client", "apple", "qualcomm", "nvidia", "amd", "google")):
        return "customer"
    return "market"

def state() -> dict:
    g = G
    co = g.player
    cap, com = g.capacity_by_node(), g.committed_by_node()
    nodes = []
    for node in sorted(set(cap) | set(com) | {f.node for f in co.fabs}, key=g.node_order.index):
        nodes.append({"node": node, "capacity": _r(cap.get(node, 0.0), 1),
                      "committed": _r(com.get(node, 0.0), 1), "price": _r(g.wafer_price(node), 2),
                      "demand": _r(mkt.addressable(g, node), 1),
                      "oversupply": _r(mkt.oversupply_factor(g, node), 3),
                      "rivals": [r.name for r in g.rivals if r.node and
                                 g.node_order.index(r.node) >= g.node_order.index(node)]})
    free = {n["node"]: n["capacity"] - n["committed"] for n in nodes}
    best_shares = comp.shares(g, co.best_node)
    risks = [g.offer_risk(i) for i in range(len(g.offers))]
    best = co.best_node
    done = set(co.researched)
    avail = set(g.research_targets())
    sug = g.suggested_target()
    reveal = {
        tid for tid in g.techs.order
        if tid in done or tid in avail
        or any(req in done for req in g.techs.techs[tid]["requires"])
    }
    techs = []
    for tid in g.techs.order:
        t = g.techs.techs[tid]
        if tid not in reveal:
            # Do not send identifying metadata for technologies behind the fog.
            techs.append({"hidden": True, "kind": t["kind"]})
            continue
        active_project = tid in co.rd_progress
        status = "done" if tid in done else "available" if tid in avail or active_project else "locked"
        visible_requires = [req for req in t["requires"] if req in reveal]
        project_cost = g.rd_project_cost(tid) if active_project else g.tech_cost(tid)
        progress_value = co.rd_progress.get(tid, 0.0)
        min_quarters = g.rd_tech_data.get(tid, {}).get("min_rd_quarters")
        quarter_cap = g.research_progress_limit(tid) if g.tech_time_enabled else 0.0
        remaining_progress = max(0.0, project_cost - progress_value)
        remaining_quarters = (math.ceil(remaining_progress / quarter_cap)
                              if g.tech_time_enabled and quarter_cap > 1e-9 else None)
        start_reason = None
        if g.tech_time_enabled and status != "done":
            missing = [req for req in t["requires"]
                       if not g._prerequisite_ready_for_predevelopment(req)]
            if active_project and remaining_progress <= 1e-6 and any(req not in done for req in t["requires"]):
                start_reason = ("研發進度已滿，等待前置技術完成"
                                if g.lang == "zh" else "Progress is complete; waiting for prerequisites to finish")
            elif active_project and g.research_budget_limit(tid) <= 1e-9:
                start_reason = ("本季投入上限已達，下一季可繼續"
                                if g.lang == "zh" else "This quarter's cap is reached; continue next quarter")
            elif missing:
                start_reason = ("前置技術尚未達 60% 預研門檻"
                                if g.lang == "zh" else "Prerequisites have not reached the 60% predevelopment threshold")
            elif not active_project and len(co.rd_progress) >= g.research_project_limit():
                start_reason = (f"同時研發專案已達上限（{g.research_project_limit()}）"
                                if g.lang == "zh" else f"Concurrent project limit reached ({g.research_project_limit()})")
        techs.append({"id": tid, "name": t.get("name_en", tid) if g.lang == "en" else t["name_zh"], "name_en": t.get("name_en", tid), "kind": t["kind"],
                      "year": t["year"], "requires": visible_requires, "status": status,
                      "effect": t.get("effect", {}), "desc": t.get("desc_en", t.get("desc_zh", "")) if g.lang == "en" else t.get("desc_zh", ""),
                      "cost": _r(project_cost, 1) if status == "available" else None,
                      "progress": _r(progress_value, 1), "project_active": active_project,
                      "min_rd_quarters": min_quarters, "remaining_quarters": remaining_quarters,
                      "quarter_budget": _r(g.research_budget_limit(tid), 2) if status == "available" else 0,
                      "start_reason": start_reason})
    f = g.cfg["finance"]
    recent = [h["net_income"] for h in g.history[-4:]]
    cooldown = 0
    if co.last_offering_t is not None:
        cooldown = max(0, f["secondary_cooldown"] - (g.t - co.last_offering_t))
    pe = None
    if g.pending_event:
        e = g.pending_event
        choices = e.get("choices", [])
        ok = ev.available_choices(g, e)
        pe = {"id": e["id"], "title": e["title"], "text": e.get("text", ""),
              "category": _event_category(e["id"]),
              "choices": [{"label": c.get("label", ""), "enabled": ok[i]} for i, c in enumerate(choices)]}
    return {
        "date": g.date, "year": g.year, "quarter": g.quarter, "lang": g.lang,
        "end_year": g.cfg["end_year"], "start_year": g.cfg["start_year"],
        "company": {"id": g.company, "name": g.companies[g.company].get("name_en", co.name) if g.lang == "en" else co.name, "cash": _r(co.cash, 1), "debt": _r(co.debt, 1), "trust": _r(co.trust, 1),
                    "share_price": _r(co.share_price, 2), "stake": _r(co.stake, 4), "listed": co.listed,
                    "market_cap": _r(co.share_price * co.shares_total, 0), "best_node": best},
        "traits": [{"label": (t.get("label_en", t["type"]) if g.lang == "en" else t.get("label_zh", t["type"])), "desc": t.get("desc_en", t.get("desc_zh", "")) if g.lang == "en" else t.get("desc_zh", ""),
                    "active": tr.is_active(g, t)} for t in co.traits],
        "fabs": [{"name": x.name, "node": x.node, "capacity": x.capacity, "yield": _r(x.yield_rate, 3),
                  "operational": x.operational, "quarters_left": x.quarters_to_complete,
                  "build_total": g.tech_tree[x.node].build_quarters} for x in co.fabs],
        "node_order": g.node_order,
        "contracts": [{"client": c.client_name, "node": c.tech_node, "wafers": c.wafers_per_quarter,
                       "price": c.price_per_wafer, "quarters_left": c.quarters_left,
                       "shortfalls": c.shortfalls, "relation": _r(g.relation(c.client_name), 0)}
                      for c in co.contracts],
        "nodes": nodes,
        "rivals": [{"name": r.name, "node": r.node, "index": g.node_order.index(r.node),
                    "ahead": bool(r.node and g.node_order.index(r.node) > g.node_order.index(best)),
                    "share_on_best": _r(best_shares.get(r.name, 0.0), 3)}
                   for r in g.rivals if r.node],
        "player_share_on_best": _r(best_shares.get("player", 1.0), 3),
        "battle": {"won": g.battle["won"], "lost": g.battle["lost"],
                   "lost_total": sum(g.battle["lost"].values())},
        "difficulty": g.difficulty,
        "best_index": g.node_order.index(best),
        "offers": [{"index": i, "client": o.client_name, "node": o.tech_node, "wafers": o.wafers_per_quarter,
                    "price": o.price_per_wafer, "quarters": o.quarters_left,
                    "fits": not risks[i]["risky"], "risk": risks[i],
                    "relation": _r(g.relation(o.client_name), 0)}
                   for i, o in enumerate(g.offers)],
        "techs": techs,
        "research": {"suggested": sug, "next_node": g.next_research_node(),
                     "project_count": len(co.rd_progress), "project_limit": g.research_project_limit() if g.tech_time_enabled else 0,
                     "tech_time_enabled": g.tech_time_enabled,
                     "targets": [t for t in techs if t.get("status") == "available"]},
        "build": {"node": best, "cost": _r(g.fab_cost(best), 1),
                  "quarters": g.tech_tree[best].build_quarters,
                  "capacity": g.tech_tree[best].fab_capacity},
        "finance": {
            "bank_available": _r(finance.bank_credit_available(g), 1),
            "credit_limit": _r(finance.bank_credit_available(g) + sum(
                l.principal for l in co.loans if l.kind in ("bank", "emergency")), 1),
            "bank_rate": _r(finance.loan_rate(g, "bank"), 4),
            "bond_capacity": _r(finance.bond_capacity(g), 1) if co.listed else 0,
            "bond_rate": _r(finance.loan_rate(g, "bond"), 4), "bond_min": f["bond_min"],
            "ipo_max": f["ipo_max_fraction"], "ipo_need": f["ipo_profitable_quarters"],
            "profitable_quarters": sum(1 for x in recent if x > 0),
            "secondary_max": f["secondary_max_fraction"], "secondary_cooldown": cooldown,
            "loans": [{"kind": l.kind, "principal": _r(l.principal, 1), "rate": _r(l.rate, 4),
                       "quarters_left": l.quarters_left} for l in co.loans],
        },
        "pending_event": pe,
        "meeting_active": bool(g.pending_meeting and not g.pending_event),
        "history": [{"date": h["date"], "revenue": _r(h["revenue"], 1), "net_income": _r(h["net_income"], 1),
                     "market_cap": _r(h.get("market_cap", 0.0), 0), "cash": _r(h["cash"], 1),
                     "share_price": _r(h.get("share_price", 0.0), 2)}
                    for h in g.history],
        "last_report": LAST_REPORT or ({k: _r(v, 2) for k, v in g.history[-1].items()} if g.history else None),
        "last_meeting": LAST_MEETING,
        "messages": g.messages[-40:],
        "game_over": g.game_over,
        "end_state_warning": g.end_state_warning,
        "end_state_result": g.end_state_result,
        "book_equity": _r(finance.book_equity(g), 1),
    }


def _wrap(fn, *args) -> str:
    try:
        res = fn(*args)
        out = {"ok": True, "error": None, "result": res if isinstance(res, (str, int, float, bool, dict, list)) else None}
    except (ActionError, ValueError) as e:
        out = {"ok": False, "error": i18n.message(str(e), G.lang if G else "zh")}
    out["state"] = state()
    return json.dumps(out, ensure_ascii=False)


def companies() -> str:
    from .engine import load_json as _lj
    return json.dumps(_lj("companies.json"), ensure_ascii=False)


def new_game(seed=None, lang="zh", difficulty="normal", company="tsmc") -> str:
    global G, LAST_REPORT, LAST_MEETING
    G = SemiconductorEngine(seed=None if seed in (None, "") else int(seed), lang=lang,
                            difficulty=difficulty or "normal", company=company or "tsmc")
    LAST_REPORT = None
    LAST_MEETING = None
    return _wrap(lambda: None)


def get_state() -> str:
    return _wrap(lambda: None)


def accept(index) -> str:
    return _wrap(G.accept_offer, int(index))


def decline_offer(index) -> str:
    """Dismiss an unaccepted offer without changing game economics."""
    def run():
        G._require_no_event()
        i = int(index)
        if not 0 <= i < len(G.offers):
            raise ActionError("無此訂單")
        offer = G.offers.pop(i)
        G.log(f"婉拒 {offer.client_name} {offer.tech_node} 訂單")
        return offer.client_name
    return _wrap(run)


def accept_all() -> str:
    def run():
        # best-paying first; re-check delivery risk after each acceptance (indexes shift)
        taken = 0
        while True:
            safe = [i for i in range(len(G.offers)) if not G.offer_risk(i)["risky"]]
            if not safe:
                return taken
            G.accept_offer(max(safe, key=lambda i: G.offers[i].price_per_wafer))
            taken += 1
    return _wrap(run)


def research(amount, target=None) -> str:
    # the UI may ask for more than is on hand: invest what there is
    return _wrap(lambda: G.research(min(float(amount), max(0.0, G.player.cash)), target or None))


def build_fab() -> str:
    return _wrap(lambda: G.build_fab() and None)


def loan(amount) -> str:
    return _wrap(lambda: G.take_loan(float(amount)) and None)


def bond(amount) -> str:
    return _wrap(lambda: G.issue_bond(float(amount)) and None)


def offering(pct) -> str:
    frac = float(pct) / 100
    return _wrap(lambda: (G.secondary_offering(frac) if G.player.listed else G.ipo(frac)))


def resolve(choice) -> str:
    return _wrap(G.resolve_event, int(choice))


def meeting_state() -> str:
    """Return the current meeting, localized hand cards, weights, and complete play log."""
    def payload():
        nego._require_meeting(G)
        mt = G.pending_meeting
        member = nego.current_member(G)
        all_cards = nego.cards(G)
        hand = []
        for card_id in mt["hand"]:
            card = all_cards[card_id]
            playable, reason = nego.card_playable(G, card, member)
            cost = card.get("cost") or {}
            req = card.get("requires") or {}
            hand.append({
                "id": card_id,
                "name": card.get("name_en", card_id) if G.lang == "en" else card.get("name_zh", card_id),
                "category": card.get("category", ""),
                "ap": card.get("ap", 0),
                "effects": card.get("effects", []),
                "cost": cost,
                "requires": req,
                "flavor": card.get("flavor_en", card.get("flavor_zh", "")) if G.lang == "en" else card.get("flavor_zh", ""),
                "playable": playable,
                "reason": i18n.message(reason, G.lang) if reason else "",
            })
        plays = []
        for play in member.get("plays", []):
            card = all_cards.get(play["card"], {})
            plays.append({
                "side": play["side"], "round": play["round"], "card": play["card"],
                "name": card.get("name_en", play["card"]) if G.lang == "en" else card.get("name_zh", play["card"]),
            })
        return {
            "date": G.date, "round": mt["round"], "rounds": nego.cfg(G).get("rounds", 3),
            "ap": mt["ap"], "ap_per_round": nego.cfg(G).get("ap_per_round", 3),
            "current": mt["current"], "member_count": len(mt["members"]),
            "client": member["client"], "node": member["node"], "rival_id": member.get("rival_id"),
            "support": member["support"], "weights": member["weights"],
            "members": [{"client": m["client"], "support": m["support"], "done": m["done"],
                         "weights": m["weights"]} for m in mt["members"]],
            "hand": hand, "plays": plays,
            "cash": _r(G.player.cash, 1),
        }
    return _wrap(payload)


def play_card(card_id) -> str:
    return _wrap(lambda: nego.play_card(G, str(card_id)))


def end_round() -> str:
    global LAST_MEETING
    def run():
        global LAST_MEETING
        result = nego.end_round(G)
        if result is not None:
            LAST_MEETING = result
        return result
    return _wrap(run)


def auto_meeting() -> str:
    global LAST_MEETING
    def run():
        global LAST_MEETING
        LAST_MEETING = nego.auto_meeting(G)
        return LAST_MEETING
    return _wrap(run)


def next_quarter() -> str:
    global LAST_REPORT, LAST_MEETING

    def run():
        global LAST_REPORT, LAST_MEETING
        LAST_MEETING = None
        r = G.step_quarter()
        LAST_REPORT = {k: _r(v, 2) for k, v in r.items()}
    return _wrap(run)


def save_json() -> str:
    return json.dumps(save.to_dict(G), ensure_ascii=False)


def load_json(text, lang=None) -> str:
    global G, LAST_REPORT, LAST_MEETING
    try:
        d = json.loads(text)
        if lang:
            d["lang"] = lang
        G = save.from_dict(d)
        LAST_REPORT = None
        LAST_MEETING = None
        return _wrap(lambda: None)
    except (ValueError, KeyError, TypeError) as e:
        error_lang = lang or (G.lang if G else "zh")
        error = i18n.message(f"讀檔失敗：{e}", error_lang)
        return json.dumps({"ok": False, "error": error, "state": state() if G else None},
                          ensure_ascii=False)


def set_lang(lang) -> str:
    return load_json(save_json(), lang)
