"""JSON bridge for the browser UI (Pyodide). Every function returns a JSON string:
{"ok": bool, "error": str|None, "state": {...}}  (save_json returns the save file text).
"""
from __future__ import annotations

import json
import math
from typing import Optional

from . import competitors as comp
from . import order_battle as ob
from . import loan_quiz as lq
from . import rd_team as rdt
from . import rd_materials as rm
from . import intel_trophies as it
from . import events as ev
from . import market as mkt
from . import negotiation as nego
from . import finance
from . import i18n
from . import save
from . import action_checks
from . import card_rules as cr
from . import finance_collateral as fc
from . import finance_negotiation as fn
from . import fx_engine as fxe
from . import tech_licensing as tl
from . import tech_capability as capability_calc
from . import executives as exec_calc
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

_EFFECT_LABELS = {
    "company.cash": ("資金", "Cash"), "company.trust": ("客戶信任", "Customer trust"),
    "company.yield_all": ("全廠良率", "Yield (all fabs)"), "company.rd_cost_mult": ("研發成本", "R&D cost"),
    "market.demand_mult": ("市場需求", "Market demand"), "market.price_mult": ("晶圓價格", "Wafer prices"),
    "market.sentiment": ("股市氣氛", "Market sentiment"), "market.base_rate": ("基準利率", "Base rate"),
}
# effects that are good for the player when they go up (base_rate and R&D cost are good when they go down)
_LOWER_IS_BETTER = {"company.rd_cost_mult", "market.base_rate"}


def effect_summary(g, effects) -> list:
    """Readable chips for event effects, e.g. 良率 +12% · 研發成本 −15%（12 季）. Playtest 2026-12-02:
    the event dialog showed only the cash cost, so non-cash consequences were invisible."""
    out = []
    zh = g.lang != "en"
    for e in effects or []:
        if "add_trait" in e:
            t = e["add_trait"]
            out.append({"text": t.get("label_zh" if zh else "label_en", t.get("label_zh", t.get("type", ""))), "good": False})
            continue
        path, op, v = e.get("path", ""), e.get("op", "add"), float(e.get("value", 0))
        if path == "company.rd_cost_mult" and not g.cfg.get("event_rd_effects", {}).get("enabled", False):
            continue
        if path.startswith("rival."):
            rid, attr = path.split(".")[1:3]
            r = next((x for x in g.rivals if x.id == rid), None)
            name = r.name if r else rid
            label = {"lag_offset": ("技術進度", "tech timing"), "strength": ("競爭力", "strength"),
                     "price_aggr": ("殺價力道", "price aggression")}.get(attr, (attr, attr))
            good = (v > 0) if attr == "lag_offset" else (v < 0)
            if attr == "lag_offset":
                txt = (f"{name} {label[0]} {'延後' if v > 0 else '提前'} {abs(v):g} 年" if zh
                       else f"{name} {label[1]} {'delayed' if v > 0 else 'advanced'} {abs(v):g} yr")
            else:
                txt = f"{name} {label[0 if zh else 1]} {v:+g}"
            out.append({"text": txt, "good": good})
            continue
        if path == "company.cash" and op == "add":
            continue                       # already in the choice label (−800億)
        lab = _EFFECT_LABELS.get(path, (path, path))[0 if zh else 1]
        if op == "mul":
            delta = v - 1
            txt = f"{lab} {delta * 100:+.0f}%"
        elif path in ("company.yield_all",):
            delta = v
            txt = f"{lab} {v * 100:+.0f}%"
        elif path.startswith("market.") and path != "market.base_rate":
            delta = v
            txt = f"{lab} {v * 100:+.0f}%"
        elif path == "market.base_rate":
            delta = v
            txt = f"{lab} {v * 100:+.2f}%"
        else:
            delta = v
            txt = f"{lab} {v:+g}"
        if op == "set":
            txt = f"{lab} = {v:g}"
            delta = 0
        dur = e.get("duration")
        if dur:
            txt += f"（{dur} 季）" if zh else f" ({dur} qtrs)"
        good = (delta < 0) if path in _LOWER_IS_BETTER else (delta > 0)
        out.append({"text": txt, "good": good})
    return out


def state(game=None) -> dict:
    g = game if game is not None else G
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
    fab_nodes = {f.node for f in co.fabs}            # operational or under construction
    best = co.best_node
    done = set(co.researched)
    avail = set(g.research_targets())
    sug = g.suggested_target()
    capability = capability_calc.snapshot(g)
    reveal = {
        tid for tid in g.techs.order
        if tid in done or tid in avail
        or any(req in done for req in g.techs.techs[tid]["requires"])
    }
    techs = []
    licensing_on = tl.enabled(g)
    licensing_kinds = tl.settings(g)["kinds"]
    for tid in g.techs.order:
        t = g.techs.techs[tid]
        if tid not in reveal:
            # Do not send identifying metadata for technologies behind the fog.
            techs.append({"hidden": True, "kind": t["kind"]})
            continue
        status = "done" if tid in done else "available" if tid in avail else "locked"
        visible_requires = [req for req in t["requires"] if req in reveal]
        item = {"id": tid, "name": t.get("name_en", tid) if g.lang == "en" else t["name_zh"], "name_en": t.get("name_en", tid), "kind": t["kind"],
                 "year": math.floor(t["year"]), "requires": visible_requires, "status": status,
                 "effect": t.get("effect", {}), "desc": t.get("desc_en", t.get("desc_zh", "")) if g.lang == "en" else t.get("desc_zh", ""),
                 "cost": _r(g.tech_cost(tid), 1) if status == "available" else None,
                 "progress": _r(co.rd_progress.get(tid, 0.0), 1)}
        if capability is not None:
            item["capability"] = capability["techs"].get(tid, [])
        if tid in co.licensed:
            item["licensed"] = co.licensed[tid]
        if licensing_on and status != "done" and t["kind"] in licensing_kinds:
            lic = tl.status(g, tid)
            if lic["rivals"]:
                item["licensing"] = lic
        techs.append(item)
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
              "effects": effect_summary(g, e.get("effects")),
              "choices": [{"label": c.get("label", ""), "enabled": ok[i],
                           "effects": effect_summary(g, c.get("effects"))} for i, c in enumerate(choices)]}
    out = {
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
        "order_battle": {"enabled": ob.enabled(g), "open": ob.open_count(g)},
        "loan_quiz": lq.enabled(g),
        "rd_team": rdt.view(g),
        "rd_materials": rm.view(g),
        "intel_trophies": it.view(g),
        "battle": {"won": g.battle["won"], "lost": g.battle["lost"],
                   "lost_total": sum(g.battle["lost"].values())},
        "difficulty": g.difficulty,
        "world": {"mode": g.world.mode, "offset": g.world.offset},   # R-030; locked for the whole game
        "best_index": g.node_order.index(best),
        "offers": [{"index": i, "client": o.client_name, "node": o.tech_node, "wafers": o.wafers_per_quarter,
                    "price": o.price_per_wafer, "quarters": o.quarters_left,
                    "fits": not risks[i]["risky"], "risk": risks[i],
                    "relation": _r(g.relation(o.client_name), 0),
                    "has_fab": o.tech_node in fab_nodes,
                    "battle": ({"status": o.battle["status"], "rival": o.battle["rival"], "needs": o.battle["needs"],
                                "result": o.battle.get("result"), "played": len(o.battle["rounds"])}
                               if o.battle else None)}
                   for i, o in enumerate(g.offers)],
        "techs": techs,
        "research": {"suggested": sug, "next_node": g.next_research_node(),
                     "targets": [t for t in techs if t.get("status") == "available"]},
        "build": {"node": best, "cost": _r(g.fab_cost(best), 1),
                  "quarters": g.tech_tree[best].build_quarters,
                  "capacity": g.tech_tree[best].fab_capacity,
                  # playtest 2026-12-02: any researched node can be built, so a skipped node (e.g. 0.25um)
                  # is not lost for good once the next node is researched
                  "options": [{"node": n, "cost": _r(g.fab_cost(n), 1), "quarters": g.tech_tree[n].build_quarters,
                               "capacity": g.tech_tree[n].fab_capacity, "demand": _r(mkt.addressable(g, n), 1),
                               "has_fab": n in fab_nodes, "best": n == best}
                              for n in reversed(co.unlocked_nodes)]},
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
                       "quarters_left": l.quarters_left, "index": i,
                       "collateral_fab": l.collateral_fab, "covenants": dict(l.covenants or {}),
                       "strikes": l.covenant_strikes, "accelerated": l.accelerated,
                       "repay_fee": fc.repay_fee(g, l.principal) if l.kind == "bank" else None}
                      for i, l in enumerate(co.loans)],
            "covenant_warnings": [{"index": i, "strikes": l.covenant_strikes, "accelerated": l.accelerated}
                                  for i, l in enumerate(co.loans) if l.covenants and (l.covenant_strikes or l.accelerated)],
            "repay_fee_pct": fc.cfg(g)["repay_fee_pct"],
            "negotiation": {"enabled": fn.enabled(g), "active": fn.view(g) if fn.enabled(g) else None,
                            "tried_this_quarter": g.fin_attempt_t == g.t,
                            "cooldown_quarters": max(0, g.fin_cooldown_until - g.t),
                            "kinds": {k: {"enabled": k in fn.cfg(g)["kinds"],
                                          "tried": fn.attempt_t(g, k) == g.t,
                                          "closed_quarters": max(0, fn.closed_until(g, k) - g.t)}
                                      for k in fn.KINDS},
                            "delegate_fee_pct": fn.cfg(g)["delegate_fee_pct"]},
            # T19 F0: every number the help text quotes comes from config, never hard-coded in the UI
            "rules": {
                "min_credit": f["min_credit"], "credit_ratio": f["credit_ratio"],
                "spread_base": f["spread_base"], "spread_per_leverage": f["spread_per_leverage"],
                "base_rate": _r(g.market.base_rate, 4), "leverage": _r(finance.leverage(g), 2),
                "bank_term": f["bank_term"], "bond_term": f["bond_term"], "bond_min": f["bond_min"],
                "bond_ratio": f["bond_ratio"], "bond_discount": f["bond_discount"],
                "emergency_rate_premium": f["emergency_rate_premium"],
                "ipo_profitable_quarters": f["ipo_profitable_quarters"],
                "ipo_max_fraction": f["ipo_max_fraction"], "ipo_sentiment_boost": f["ipo_sentiment_boost"],
                "ipo_boost_quarters": 4, "secondary_max_fraction": f["secondary_max_fraction"],
                "secondary_cooldown": f["secondary_cooldown"], "secondary_sentiment_hit": f["secondary_sentiment_hit"],
                "secondary_hit_quarters": 2, "offering_discount": f["offering_discount"],
                "bankruptcy_negative_equity_quarters": int(g.cfg.get("end_states", {}).get(
                    "bankruptcy_negative_equity_quarters", 4)),
            },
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
    if exec_calc.enabled(g):
        out["executives"] = exec_calc.snapshot(g)
    if capability is not None:
        public_capability = dict(capability)
        public_capability.pop("techs", None)
        out["tech_capability"] = public_capability
    if getattr(g, "fx", None) is not None:
        st = g.fx
        q = fxe.rates(g)
        out["fx"] = {"home": st["home"], "hedge": st["hedge"], "retention": st["retention"],
                     "cash_usd": _r(st["cash_usd"], 1), "cash_usd_home": _r(fxe.usd_home_value(g), 1),
                     "rate_open": _r(q["opening"], 4), "e_ref": _r(st["e_ref"], 4),
                     "max_retention": float(fxe.settings(g).get("max_usd_retention_ratio", 0.8)),
                     "last": st.get("last")}
    return out


def _feedback_snapshot(game=None):
    """Read a compact before/after projection; do not alter the game state."""
    game = game if game is not None else G
    if game is None:
        return None
    co = game.player
    return {
        "cash": co.cash, "debt": co.debt, "stake": co.stake,
        "share_price": co.share_price, "trust": co.trust,
        "fabs": len(co.fabs), "contracts": len(co.contracts),
        "research": len(co.researched), "date": G.date,
        "progress": dict(co.rd_progress),
        "meeting_support": (game.pending_meeting["members"][game.pending_meeting["current"]]["support"]
                            if game.pending_meeting else None),
    }


def _feedback(before, after, action, result):
    units = {"cash": "億", "debt": "億", "stake": "ratio", "share_price": "元",
             "trust": "points", "fabs": "座", "contracts": "筆", "research": "項",
             "meeting_support": "points", "date": ""}
    labels = {
        "cash": ("現金", "Cash"), "debt": ("負債", "Debt"),
        "stake": ("持股比例", "Ownership"), "share_price": ("股價", "Share price"),
        "trust": ("信任度", "Trust"), "fabs": ("晶圓廠數量", "Fabs"),
        "contracts": ("合約數量", "Contracts"), "research": ("已研發技術", "Researched technologies"),
        "meeting_support": ("會議支持度", "Meeting support"),
        "date": ("日期", "Date"),
    }
    lang = G.lang if G else "zh"
    changes = []
    if before and after:
        for key in units:
            if before[key] != after[key]:
                label = labels[key][1 if lang == "en" else 0]
                changes.append({"label": label, "before": before[key], "after": after[key],
                                "unit": units[key]})
        for tech in sorted(set(before["progress"]) | set(after["progress"])):
            old, new = before["progress"].get(tech, 0), after["progress"].get(tech, 0)
            if old != new:
                changes.append({"label": ("R&D progress: " if lang == "en" else "研發進度：") + tech,
                                "before": old, "after": new, "unit": "億"})
    names = {
        "zh": {"loan": "銀行借款完成", "bond": "公司債發行完成",
               "offering": "募資完成", "research": "研發操作完成", "license": "技術授權完成",
               "build_fab": "晶圓廠動工", "accept": "接受訂單完成",
               "decline": "婉拒訂單完成", "accept_all": "批次接受訂單完成",
               "resolve": "事件處理完成", "next_quarter": "季度結算完成",
               "play_card": "談判出牌完成", "end_round": "會議回合完成",
               "auto_meeting": "會議委託完成", "load": "讀檔完成",
               "repay": "提前還款完成", "fin_start": "融資談判開始", "fin_play": "融資談判出牌完成", "fin_end_round": "融資談判回合結束",
               "fin_auto": "融資談判完成", "fin_delegate": "委任融資完成", "fin_abandon": "已放棄融資談判",
               "save": "存檔完成", "new_game": "新遊戲已開始"},
        "en": {"loan": "Bank loan completed", "bond": "Bond issued",
               "offering": "Share offering completed", "research": "Research action completed", "license": "Technology licensed",
               "build_fab": "Fab construction started", "accept": "Offer accepted",
               "decline": "Offer declined", "accept_all": "Available offers accepted",
               "resolve": "Event resolved", "next_quarter": "Quarter completed",
               "play_card": "Meeting card played", "end_round": "Meeting round ended",
               "auto_meeting": "Meeting delegated", "load": "Save loaded",
               "repay": "Early repayment completed", "fin_start": "Financing negotiation started", "fin_play": "Financing card played", "fin_end_round": "Financing round ended",
               "fin_auto": "Financing negotiation finished", "fin_delegate": "Financing delegated", "fin_abandon": "Financing negotiation abandoned",
               "save": "Game saved", "new_game": "New game started"}
    }
    summary = names.get(lang, names["zh"]).get(action, "Action completed" if lang == "en" else "操作完成")
    if action == "loan" and G and G.player.loans:
        ln = G.player.loans[-1]
        summary += (f"：{ln.principal:.1f} 億，年利率 {ln.rate:.2%}，{ln.quarters_left} 季"
                    if lang != "en" else
                    f": {ln.principal:.1f} hundred million, rate {ln.rate:.2%}, {ln.quarters_left} quarters")
    if action == "bond" and G and G.player.loans:
        ln = G.player.loans[-1]
        summary += (f"：{ln.principal:.1f} 億，票面利率 {ln.rate:.2%}，{ln.quarters_left} 季"
                    if lang != "en" else
                    f": {ln.principal:.1f} hundred million, coupon {ln.rate:.2%}, {ln.quarters_left} quarters")
    return changes, summary


def _wrap(fn, *args, action=None) -> str:
    before = _feedback_snapshot()
    try:
        res = fn(*args)
        after = _feedback_snapshot()
        changes, summary = _feedback(before, after, action, res)
        out = {"ok": True, "error": None,
               "result": res if isinstance(res, (str, int, float, bool, dict, list)) else None,
               "changes": changes, "summary": summary}
    except (ActionError, ValueError) as e:
        if isinstance(e, ActionError):
            error = e.localized(G.lang if G else "zh")
            out = {"ok": False, "error": error, "error_code": e.code, "error_params": e.params}
        else:
            out = {"ok": False, "error": i18n.message(str(e), G.lang if G else "zh")}
    out["state"] = state() if G else None
    return json.dumps(out, ensure_ascii=False)


def preflight(action, args=None) -> str:
    """Read-only action feasibility. Complete checklist shares engine validators."""
    if isinstance(args, str):
        args = json.loads(args)
    args = dict(args or {})
    action = str(action)
    if action == "research":
        try:
            args["amount"] = min(float(args.get("amount", 0)), max(0.0, G.player.cash))
        except (TypeError, ValueError):
            args["amount"] = 0
    if action == "offering":
        args["fraction"] = float(args.get("pct", args.get("fraction", 0)))
        if "pct" in args:
            args["fraction"] /= 100.0
    if action == "repay":
        try:
            args["index"] = int(args.get("index", -1))
        except (TypeError, ValueError):
            args["index"] = -1
    if action in ("fin_start", "fin_delegate") and str(args.get("kind", "bank_loan")) in fn.EQUITY:
        try:
            args["amount"] = float(args.get("amount", 0)) / 100.0
        except (TypeError, ValueError):
            args["amount"] = 0.0
    if action == "resolve choice":
        action = "resolve"
    if action == "decline_offer":
        action = "decline"
    result = action_checks.preflight(G, action, args)
    return json.dumps(result, ensure_ascii=False)


def companies() -> str:
    from .engine import load_json as _lj
    return json.dumps(_lj("companies.json"), ensure_ascii=False)


def new_game(seed=None, lang="zh", difficulty="normal", company="tsmc", offset="none") -> str:
    global G, LAST_REPORT, LAST_MEETING
    G = SemiconductorEngine(seed=None if seed in (None, "") else int(seed), lang=lang,
                            difficulty=difficulty or "normal", company=company or "tsmc",
                            offset=offset or "none")
    LAST_REPORT = None
    LAST_MEETING = None
    return _wrap(lambda: None, action="new_game")


def get_state() -> str:
    return _wrap(lambda: None)


def quiz_start(amount) -> str:
    """Bank briefing quiz (loan_quiz.py)."""
    return _wrap(lambda: lq.start(G, float(amount)), action="loan")


def quiz_submit(answers) -> str:
    if isinstance(answers, str):
        answers = json.loads(answers)
    return _wrap(lambda: lq.submit(G, [str(a) for a in answers]), action="loan")


def rd_hire(cid) -> str:
    """R&D team (rd_team.py): hire one of this quarter's candidates."""
    return _wrap(lambda: rdt.hire(G, str(cid)), action="research")


def tune_try(values) -> str:
    """調機 minigame (rd_materials.py): one test run with three knob positions (0-based)."""
    if isinstance(values, str):
        values = json.loads(values)
    return _wrap(lambda: rm.tune(G, [int(v) for v in values]), action="research")


def tune_auto() -> str:
    return _wrap(lambda: rm.auto(G), action="research")


def rd_dismiss(index) -> str:
    return _wrap(lambda: rdt.dismiss(G, int(index)), action="research")


def battle_start(index) -> str:
    """Order card battle (order_battle.py): deal the hands; result = battle view."""
    return _wrap(lambda: ob.start(G, int(index)), action="battle")


def battle_play(index, card) -> str:
    return _wrap(lambda: ob.play_card(G, int(index), str(card)), action="battle")


def battle_auto(index) -> str:
    return _wrap(lambda: ob.auto(G, int(index)), action="battle")


def battle_auto_all() -> str:
    return _wrap(lambda: ob.auto_all(G), action="battle")


def accept(index) -> str:
    return _wrap(G.accept_offer, int(index), action="accept")


def decline_offer(index) -> str:
    """Dismiss an unaccepted offer without changing game economics."""
    def run():
        G._require_no_event()
        i = int(index)
        action_checks.require_action(G, "offer_core", index=i)
        offer = G.offers.pop(i)
        G.log(f"婉拒 {offer.client_name} {offer.tech_node} 訂單")
        return offer.client_name
    return _wrap(run, action="decline")


def license_tech(tech_id) -> str:
    """T18: license a rival-completed technology (structured feedback like every other action)."""
    return _wrap(lambda: G.license_tech(str(tech_id)), action="license")


def accept_all() -> str:
    def run():
        # best-paying first; re-check delivery risk after each acceptance (indexes shift)
        taken = 0
        if not action_checks.safe_offer_count(G):
            raise ActionError("accept_all_empty")
        while True:
            safe = [i for i in range(len(G.offers)) if action_checks.acceptable(G, i)]
            if not safe:
                return taken
            G.accept_offer(max(safe, key=lambda i: G.offers[i].price_per_wafer))
            taken += 1
    return _wrap(run, action="accept_all")


def research(amount, target=None) -> str:
    # the UI may ask for more than is on hand: invest what there is
    return _wrap(lambda: G.research(min(float(amount), max(0.0, G.player.cash)), target or None), action="research")


def build_fab(node=None) -> str:
    return _wrap(lambda: G.build_fab(node or None) and None, action="build_fab")


def set_fx_policy(hedge, retention) -> str:
    """PR-010: quarterly hedge ratio (0 / 0.5 / 1) and USD retention ratio (0..max in 0.2 steps)."""
    return _wrap(lambda: fxe.set_policy(G, float(hedge), float(retention)), action="set_fx_policy")


def convert_usd(amount) -> str:
    """PR-010: sell part of the USD account at this quarter's opening rate."""
    return _wrap(lambda: fxe.convert_usd(G, float(amount)), action="convert_usd")


def loan(amount) -> str:
    return _wrap(lambda: G.take_loan(float(amount)) and None, action="loan")


def repay_loan(index, amount) -> str:
    """T19 F1b: repay (part of) a bank loan early for the configured fee; pledges unlock when it is cleared."""
    return _wrap(lambda: fc.repay_loan(G, int(index), float(amount)), action="repay")


def _fin_amount(kind, amount) -> float:
    """Loans take an amount in 億; IPO / secondary take a percentage of post-offering shares."""
    return float(amount) / 100.0 if str(kind) in fn.EQUITY else float(amount)


def fin_start(kind="bank_loan", amount=0) -> str:
    """T19 F1/F2: open a manual financing negotiation (one try per quarter and kind)."""
    return _wrap(lambda: fn.start(G, str(kind), _fin_amount(kind, amount)), action="fin_start")


def fin_play(card_id) -> str:
    return _wrap(lambda: fn.play_card(G, str(card_id)), action="fin_play")


def fin_end_round() -> str:
    return _wrap(lambda: fn.end_round(G) or fn.view(G), action="fin_end_round")


def fin_auto() -> str:
    return _wrap(lambda: fn.auto_negotiation(G), action="fin_auto")


def fin_delegate(kind="bank_loan", amount=0) -> str:
    return _wrap(lambda: fn.delegate(G, str(kind), _fin_amount(kind, amount)), action="fin_delegate")


def fin_abandon() -> str:
    return _wrap(lambda: fn.abandon(G), action="fin_abandon")


def bond(amount) -> str:
    return _wrap(lambda: G.issue_bond(float(amount)) and None, action="bond")


def offering(pct) -> str:
    frac = float(pct) / 100
    return _wrap(lambda: (G.secondary_offering(frac) if G.player.listed else G.ipo(frac)), action="offering")


def resolve(choice) -> str:
    return _wrap(G.resolve_event, int(choice), action="resolve")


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
                "stance": card.get("stance"),
                "rules": cr.preview(G, member.get("plays", []), "player", card, all_cards, mt.get("global")),
                "special_kind": card.get("special_kind"),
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
                "trapped": play.get("trapped") or False,
            })
        return {
            "specials": cr.public_view(G, member, mt.get("global")),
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
    return _wrap(lambda: nego.play_card(G, str(card_id)), action="play_card")


def end_round() -> str:
    global LAST_MEETING
    def run():
        global LAST_MEETING
        result = nego.end_round(G)
        if result is not None:
            LAST_MEETING = result
        return result
    return _wrap(run, action="end_round")


def auto_meeting() -> str:
    global LAST_MEETING
    def run():
        global LAST_MEETING
        LAST_MEETING = nego.auto_meeting(G)
        return LAST_MEETING
    return _wrap(run, action="auto_meeting")


def next_quarter() -> str:
    global LAST_REPORT, LAST_MEETING

    def run():
        global LAST_REPORT, LAST_MEETING
        LAST_MEETING = None
        r = G.step_quarter()
        LAST_REPORT = {k: _r(v, 2) for k, v in r.items()}
    return _wrap(run, action="next_quarter")


# ---------------------------------------------------------------- R-038 fast-forward (decisions/PR-021, F3)
FF_STOPS = ("game_over", "event", "meeting", "battle", "cash", "research", "warning", "unlock", "penalty", "loss",
            "goal", "limit")


def _ff_goal_marks(g):
    st = state(g).get("goals")                 # R-036 goal board when present; None otherwise
    if not st:
        return None
    return tuple((gl["id"], gl["status"]) for c in st["chapters"] for gl in c["goals"])


def ff_run(g, max_quarters: int = 8, rd_amount: float = 0.0, rd_target=None) -> dict:
    """Play quiet quarters the way a careful player would when there is nothing to decide: accept only offers
    that fit (the "accept all deliverable" rule), invest the same R&D amount toward the same target, advance.
    Stops before any decision the player must make and right after anything worth looking at. It only calls
    existing engine actions in player order and draws no randomness of its own (no balance number changes)."""
    max_quarters = max(1, min(int(max_quarters), 20))
    rd_amount = max(0.0, float(rd_amount or 0.0))
    played = accepted = 0
    rd_total, stop, last = 0.0, "limit", None
    for _ in range(max_quarters):
        if g.game_over is not None:
            stop = "game_over"
        elif g.pending_event:
            stop = "event"
        elif g.pending_meeting:
            stop = "meeting"
        elif ob.enabled(g) and ob.open_count(g):
            stop = "battle"
        elif rd_amount > 0 and g.player.cash < rd_amount:
            stop = "cash"
        else:
            stop = None
        if stop:
            break
        while True:
            safe = [i for i in range(len(g.offers)) if action_checks.acceptable(g, i)]
            if not safe:
                break
            g.accept_offer(max(safe, key=lambda i: g.offers[i].price_per_wafer))
            accepted += 1
        if rd_amount > 0:
            target = rd_target if rd_target in g.research_targets() else g.suggested_target()
            if target is None:
                rd_amount = 0.0
            else:
                try:
                    g.research(rd_amount, target)
                    rd_total += rd_amount
                except ActionError:
                    stop = "research"
                    break
        techs0 = len(g.player.researched)
        warn0 = bool(g.end_state_warning)
        marks0 = _ff_goal_marks(g)
        last = g.step_quarter()
        played += 1
        if g.game_over is not None:
            stop = "game_over"
        elif g.pending_event:
            stop = "event"
        elif g.pending_meeting:
            stop = "meeting"
        elif g.end_state_warning and not warn0:
            stop = "warning"
        elif len(g.player.researched) > techs0:
            stop = "unlock"
        elif last.get("penalty", 0.0) > 1e-6:
            stop = "penalty"
        elif last.get("net_income", 0.0) < 0:
            stop = "loss"           # every losing quarter: riding through loss streaks bankrupts a passive player
        elif marks0 is not None and _ff_goal_marks(g) != marks0:
            stop = "goal"
        else:
            stop = "limit"
            continue
        break
    return {"played": played, "stop": stop, "accepted": accepted, "rd": round(rd_total, 2), "report": last}


def fast_forward(max_quarters=4, rd_amount=0, rd_target=None) -> str:
    global LAST_REPORT, LAST_MEETING

    def run():
        global LAST_REPORT, LAST_MEETING
        if G.pending_event or G.pending_meeting or G.game_over is not None:
            raise ActionError("fast_forward_blocked")
        res = ff_run(G, max_quarters, rd_amount, rd_target)
        rep = res.pop("report")
        if rep is not None:
            LAST_MEETING = None
            LAST_REPORT = {k: _r(v, 2) for k, v in rep.items()}
        return res
    return _wrap(run, action="fast_forward")


def save_json() -> str:
    """Legacy raw-save-code contract used by existing browser UI."""
    return json.dumps(save.to_dict(G), ensure_ascii=False)


def save_feedback() -> str:
    """Structured save-action confirmation without changing the raw save-code API."""
    return _wrap(lambda: save.to_dict(G), action="save")


def probe_engine(eng) -> None:
    """Raise if a freshly loaded engine cannot be rendered/snapshotted (wrong-typed fields).

    Temporarily swaps the global game and always restores it; used by load_json and preflight.
    """
    global G
    old = G
    G = eng
    try:
        state()
        _feedback_snapshot()
    finally:
        G = old


def load_json(text, lang=None) -> str:
    """Validate the complete save before committing any global state changes."""
    global G, LAST_REPORT, LAST_MEETING
    previous_game, previous_report, previous_meeting = G, LAST_REPORT, LAST_MEETING
    try:
        candidate = action_checks.attempt_load(text, lang)
        # Validate downstream state projection before committing the candidate.
        _feedback_snapshot(candidate)
        state(candidate)
        G = candidate
        LAST_REPORT = None
        LAST_MEETING = None
        return _wrap(lambda: None, action="load")
    except (AttributeError, TypeError, KeyError, ValueError, ActionError) as exc:
        G, LAST_REPORT, LAST_MEETING = previous_game, previous_report, previous_meeting
        if isinstance(exc, ActionError):
            error = exc
        else:
            error = ActionError("save_invalid", {"reason": str(exc) or type(exc).__name__})
        error_lang = lang or (previous_game.lang if previous_game else "zh")
        return json.dumps({
            "ok": False, "error_code": error.code, "error_params": error.params,
            "error": error.localized(error_lang),
            "state": state() if G else None,
        }, ensure_ascii=False)

def set_lang(lang) -> str:
    return load_json(save_json(), lang)
