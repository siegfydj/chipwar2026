"""Card negotiation engine (T4 P1): the annual capacity-allocation meeting.

Spec: docs/design/CARD_BATTLE_ENGINE.md v1.0 (§3–§7). Pure logic: no printing, no input().
Every number lives in data/config.json -> "card_battle"; cards in data/cards.json, committee
weights in data/committee.json. The only randomness is one deck shuffle per meeting with eng.rng.

Flow
----
_begin_quarter() (after offers and the event roll) calls start_meeting() in `meeting_quarter`.
The meeting state lives in eng.pending_meeting (plain JSON, saved with the game). Each committee
member is negotiated for `rounds` rounds: the player plays cards (play_card) with `ap_per_round`
AP, then end_round() lets the rival AI answer. After the last member finish_meeting() turns the
support bars into eng.allocations, which _generate_offers() uses for those clients only.

Effects
-------
player card  criterion c in CRITERIA  -> mods_player[c] += v
             criterion rival_<c>      -> mods_rival[c]  -= v
             criterion support        -> direct_support += v
rival card   criterion c or rival_<c> -> mods_rival[c]  += v   (the rival strengthens itself)
             criterion support        -> direct_support -= v
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple
import copy

from . import competitors as comp
from . import traits as tr
from .finance import ActionError

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

CRITERIA = ("price", "tech", "yield", "capacity", "trust", "ecosystem")
RISK_ORDER = ("none", "low", "med", "high")
PURE_PLAY = {"tsmc", "umc", "chartered", "globalfoundries", "smic", "startup"}
IDM = {"samsung", "intel_foundry"}
AUTO_CASH_SHARE = 0.2          # auto_play skips cards whose cash cost exceeds 20% of current cash


# ------------------------------------------------------------------ config & data
def cfg(eng: "SemiconductorEngine") -> dict:
    return eng.cfg.get("card_battle") or {}


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


def _data(eng: "SemiconductorEngine") -> dict:
    d = getattr(eng, "_nego_data", None)
    if d is None:
        from .engine import load_json
        cards = load_json("cards.json")
        d = {"cards": {c["id"]: c for c in cards}, "committee": load_json("committee.json")}
        eng._nego_data = d
    return d


def cards(eng: "SemiconductorEngine") -> Dict[str, dict]:
    from . import card_rules as cr
    base = _data(eng)["cards"]
    return {**base, **cr.specials(eng)} if cr.enabled(eng) else base      # T21 C2 specials only when enabled


def _by_difficulty(eng: "SemiconductorEngine", key: str) -> int:
    v = cfg(eng)[key]
    return v[eng.difficulty] if isinstance(v, dict) else v


def company_type(company_id: str) -> str:
    return "idm" if company_id in IDM else "pure_play"


# ------------------------------------------------------------------ committee (§4)
def _client(eng: "SemiconductorEngine", name: str) -> Optional[dict]:
    return next((c for c in eng.clients if c["name"] == name), None)


def preferred_node(eng: "SemiconductorEngine", client: dict) -> str:
    """Leading clients want the player's best node; mature clients its largest-capacity node."""
    co = eng.player
    if client["tier"] == "leading":
        return co.best_node
    cap = eng.capacity_by_node()
    if not cap:
        return co.best_node
    return max(cap, key=lambda n: (cap[n], eng.node_order.index(n)))


def pick_rival(eng: "SemiconductorEngine", node: str) -> Optional[comp.Rival]:
    """The covering rival with the largest rival_weight on `node` (first in list on ties)."""
    best, best_w = None, 0.0
    for r in comp.covering(eng, node):
        w = comp.rival_weight(eng, r, node)
        if w > best_w + 1e-12:
            best, best_w = r, w
    return best


def select_committee(eng: "SemiconductorEngine") -> List[dict]:
    """Committee members for this year's meeting, largest buyers first (§4)."""
    co = eng.player
    out = []
    for item in _data(eng)["committee"]:
        if not any(a <= eng.year <= b for a, b in item["eras"]):
            continue
        cl = _client(eng, item["customer"])
        if cl is None or not cl["from"] <= eng.year <= cl.get("to", 9999):
            continue
        if co.banned_until.get(cl["name"], -1) > eng.t or tr.client_banned(eng, cl["name"]):
            continue
        out.append((cl, item))
    out.sort(key=lambda p: -p[0]["vol_max"] * (0.5 + eng.relation(p[0]["name"]) / 100))   # stable
    members = []
    for cl, item in out[:_by_difficulty(eng, "committee_size")]:
        node = preferred_node(eng, cl)
        rival = pick_rival(eng, node)
        members.append({"client": cl["name"], "tier": cl["tier"], "node": node,
                        "rival_id": rival.id if rival else None, "weights": dict(item["weights"])})
    return members


# ------------------------------------------------------------------ base scores (§5)
def _clamp(x: float, lo: float = 0.0, hi: float = 10.0) -> float:
    return max(lo, min(hi, x))


def base_scores(eng: "SemiconductorEngine", client: dict, node: str, rival: comp.Rival) -> Tuple[dict, dict]:
    from . import market as mkt
    co = eng.player
    price_coef = tr.mult(eng, "price_mult") * mkt.oversupply_factor(eng, node)
    p_price = _clamp(5.0 / price_coef) if price_coef > 0 else 10.0
    r_price = _clamp(5.0 * rival.price_aggr)

    pi = eng.node_order.index(co.best_node)
    ri = eng.node_order.index(rival.node) if rival.node else 0
    p_tech = _clamp(5.0 + 1.5 * (pi - ri))

    ys = [f.yield_rate for f in co.fabs if f.operational and f.node == node]
    p_yield = _clamp((sum(ys) / len(ys) - 0.5) / 0.45 * 10) if ys else 0.0

    tn = eng.tech_tree[node]
    ref = tn.fab_capacity * 3 * tn.base_yield * client["vol_max"]
    free = max(0.0, eng.capacity_by_node().get(node, 0.0) - eng.committed_by_node().get(node, 0.0))
    p_cap = _clamp(free / ref * 5) if ref > 0 else 0.0

    p_trust = _clamp(eng.relation(client["name"]) / 10)
    pkg = sum(1 for t in co.researched if eng.techs.techs.get(t, {}).get("kind") == "packaging")
    p_eco = _clamp(pkg * 2.0)

    idm = rival.id in IDM
    player = {"price": p_price, "tech": p_tech, "yield": p_yield, "capacity": p_cap,
              "trust": p_trust, "ecosystem": p_eco}
    rival_s = {"price": r_price, "tech": 10.0 - p_tech, "yield": 5.0, "capacity": 5.0,
               "trust": 3.0 if idm else 5.0, "ecosystem": 6.0 if idm else 5.0}
    return {k: round(v, 6) for k, v in player.items()}, {k: round(v, 6) for k, v in rival_s.items()}


def weighted(member: dict, scores: dict, mods: dict) -> float:
    w = member["weights"]
    return sum(w[c] * (scores[c] + mods.get(c, 0.0)) for c in CRITERIA) / 100.0


def compute_support(eng: "SemiconductorEngine", member: dict) -> float:
    c = cfg(eng)
    lo, hi = c["support_clamp"]
    p = weighted(member, member["player_score"], member["mods_player"])
    r = weighted(member, member["rival_score"], member["mods_rival"])
    s = 50 + c["support_k"] * (p - r) + c["direct_support_mult"] * member["direct_support"]
    return round(max(lo, min(hi, s)), 6)


# ------------------------------------------------------------------ meeting lifecycle (§3)
def start_meeting(eng: "SemiconductorEngine"):
    """Build eng.pending_meeting for this quarter (called from _begin_quarter when enabled)."""
    c = cfg(eng)
    raw = select_committee(eng)
    if not raw:
        return
    members = []
    for m in raw:
        cl = _client(eng, m["client"])
        base = {"client": m["client"], "tier": m["tier"], "node": m["node"], "rival_id": m["rival_id"],
                "weights": m["weights"], "mods_player": {k: 0.0 for k in CRITERIA},
                "mods_rival": {k: 0.0 for k in CRITERIA}, "direct_support": 0.0, "plays": [],
                "rival_used": [], "margin_pct": 0.0, "reserve_pct": 0.0, "max_risk": "none"}
        if m["rival_id"] is None:                  # monopoly: no negotiation, full allocation
            base.update(player_score=None, rival_score=None, support=100.0, done=True)
        else:
            rival = comp.get_rival(eng, m["rival_id"])
            ps, rs = base_scores(eng, cl, m["node"], rival)
            base.update(player_score=ps, rival_score=rs, done=False)
            base["support"] = compute_support(eng, base)
        members.append(base)
    meeting = {"kind": "annual", "case_id": None, "label": "simulated", "members": members,
               "current": 0, "round": 1, "ap": c["ap_per_round"], "hand": [], "used": [], "deck": []}
    eng.pending_meeting = meeting
    if all(m["done"] for m in members):
        finish_meeting(eng)
        return
    from . import gigo
    deck = sorted(cid for cid, card in cards(eng).items() if card["side"] == "player"
                  and _static_ok(eng, card) and gigo.in_deck(card))
    eng.rng.shuffle(deck)
    meeting["deck"] = deck
    from . import card_rules as cr
    meeting["global"] = cr.draw_global(eng)        # None (and no rng use) unless card_rules is enabled
    gigo.start(eng, meeting, "annual")              # C5: rival GIGO count and inherited curses (no rng)
    meeting["current"] = next(i for i, m in enumerate(members) if not m["done"])
    _refill(eng)
    _open_member(eng, members[meeting["current"]])


def _open_member(eng: "SemiconductorEngine", member: dict):
    """T21 C3 hooks when a member becomes current: hard rival sets its hidden trap, telegraphs its lead."""
    from . import card_rules as cr
    if not cr.enabled(eng) or member.get("rival_id") is None:
        return
    mt = eng.pending_meeting
    cr.setup_member(eng, member, mt["deck"] + mt["hand"], cards(eng))
    cr.telegraph_stance(eng, member, _peek_rival_first(eng, member))


def _peek_rival_first(eng: "SemiconductorEngine", member: dict) -> Optional[dict]:
    """The card the rival would play first next (read-only twin of rival_play's greedy choice)."""
    from . import card_rules as cr
    rid = member["rival_id"]
    from . import gigo
    left = _by_difficulty(eng, "rival_ap_per_round") + cr.rival_ap_bonus(eng, eng.pending_meeting.get("global"))
    left = max(0, left + gigo.rival_ap_delta(member, eng.pending_meeting["round"]))
    pool = cards(eng)
    deck = sorted(cid for cid, c in pool.items() if c["side"] == "rival" and rid in (c.get("rivals") or []))
    cand = [pool[cid] for cid in deck if cid not in member["rival_used"] and pool[cid]["ap"] <= left]
    cand = [c for c in cand if card_value(eng, member, c) > 0 and not cr.blocked(member, c.get("stance"))]
    return min(cand, key=lambda c: (-card_value(eng, member, c), c["id"])) if cand else None


def _refill(eng: "SemiconductorEngine"):
    mt = eng.pending_meeting
    from . import gigo
    while gigo.hand_count(mt) < cfg(eng)["hand_size"] and mt["deck"]:
        mt["hand"].append(mt["deck"].pop(0))


def current_member(eng: "SemiconductorEngine") -> dict:
    from .action_checks import require_action
    require_action(eng, "require_meeting")
    mt = eng.pending_meeting
    return mt["members"][mt["current"]]


def _require_meeting(eng: "SemiconductorEngine"):
    from .action_checks import require_action
    require_action(eng, "require_meeting")


# ------------------------------------------------------------------ cards (§6)
def _static_ok(eng: "SemiconductorEngine", card: dict) -> bool:
    req = card.get("requires") or {}
    if req.get("tech") and req["tech"] not in eng.player.researched:
        return False
    ct = req.get("company_type", "any")
    return ct == "any" or ct == company_type(eng.company)


def card_playable(eng: "SemiconductorEngine", card: dict, member: dict) -> Tuple[bool, str]:
    """Use exactly the same card checks as actual play_card and preflight."""
    from .action_checks import checks, message
    items = checks(eng, "card_core", {"card_id": card["id"]})
    # The card preview historically shows "already used" even after play
    # removes that card from the hand; retain that specific preview reason.
    failures = [item for item in items if not item["ok"]]
    reused = next((item for item in failures if item["id"] == "card_used"), None)
    first = reused or (failures[0] if failures else None)
    return (False, message(first["code"], first["params"], "zh")) if first else (True, "")


def _apply_effects(eng: "SemiconductorEngine", member: dict, card: dict, side: str, factor: float = 1.0):
    from . import card_rules as cr
    gid = (eng.pending_meeting or {}).get("global")
    mult = cr.multiplier(eng, member["plays"], side, card, cards(eng), gid) * factor   # 1.0 unless enabled
    for e in card.get("effects", []):
        crit, v = e["criterion"], float(e["value"]) * mult * cr.criterion_factor(eng, gid, e["criterion"])
        if side == "player":
            if crit in CRITERIA:
                member["mods_player"][crit] += v
            elif crit.startswith("rival_") and crit[6:] in CRITERIA:
                member["mods_rival"][crit[6:]] -= v
            elif crit == "support":
                member["direct_support"] += v
        else:
            c = crit[6:] if crit.startswith("rival_") else crit
            if c in CRITERIA:
                member["mods_rival"][c] += v
            elif c == "support":
                member["direct_support"] -= v
    member["support"] = compute_support(eng, member)


def card_value(eng: "SemiconductorEngine", member: dict, card: dict) -> float:
    """Greedy score: committee weight × effect value / AP (support effects in weight-equivalents)."""
    c = cfg(eng)
    w = member["weights"]
    tot = 0.0
    from . import card_rules as cr
    side = "player" if card.get("side") == "player" else "rival"
    mult = cr.multiplier(eng, member["plays"], side, card, cards(eng), (eng.pending_meeting or {}).get("global"))
    for e in card.get("effects", []):
        crit = e["criterion"]
        base = crit[6:] if crit.startswith("rival_") else crit
        if base in CRITERIA:
            tot += w[base] * e["value"] * mult
        elif base == "support":
            tot += e["value"] * mult * c["direct_support_mult"] * 100.0 / c["support_k"]
    return tot / card["ap"]


def play_card(eng: "SemiconductorEngine", card_id: str) -> dict:
    _require_meeting(eng)
    mt = eng.pending_meeting
    member = current_member(eng)
    card = cards(eng).get(card_id)
    from .action_checks import require_action
    require_action(eng, "card_core", card_id=card_id)
    from . import gigo
    gigo.snapshot(eng, member, mt["round"])                 # C5: round-start scores, for a later void
    cost = card.get("cost") or {}
    eng.player.cash -= cost.get("cash", 0) or 0
    member["margin_pct"] += cost.get("margin_pct", 0) or 0
    member["reserve_pct"] += cost.get("reserve_capacity_pct", 0) or 0
    risk = cost.get("penalty_risk", "none") or "none"
    if RISK_ORDER.index(risk) > RISK_ORDER.index(member["max_risk"]):
        member["max_risk"] = risk
    mt["ap"] -= card["ap"]
    mt["hand"].remove(card_id)
    mt["used"].append(card_id)
    member["plays"].append({"side": "player", "card": card_id, "round": mt["round"]})
    from . import card_rules as cr
    factor = cr.rival_trap_factor(eng, member, card)          # hard rival's hidden trap, if this card springs it
    _apply_effects(eng, member, card, "player", 1.0 if factor is None else factor)
    if factor is not None:
        member["plays"][-1]["trapped"] = "rival"
        mt["ap"] = max(0, mt["ap"] - int(cr.cfg(eng)["trap_rival_ap_penalty"]))
    if card.get("special_kind"):
        cr.apply_special(eng, member, card, mt["round"])
        if card["special_kind"] in gigo.KINDS:
            gigo.player_special(eng, mt, member, card, mt["round"], cfg(eng)["rounds"], "annual")
    return member


def rival_play(eng: "SemiconductorEngine", member: dict) -> List[str]:
    """Rival AI for one round: greedy on value/AP, ties by card id; each card once per member."""
    rid = member["rival_id"]
    deck = sorted(cid for cid, c in cards(eng).items() if c["side"] == "rival" and rid in (c.get("rivals") or []))
    from . import card_rules as cr
    gid = eng.pending_meeting.get("global")
    from . import gigo
    left = _by_difficulty(eng, "rival_ap_per_round") + cr.rival_ap_bonus(eng, gid)
    left = max(0, left + gigo.rival_ap_delta(member, eng.pending_meeting["round"]))
    played = []
    while True:
        cand = [cards(eng)[cid] for cid in deck if cid not in member["rival_used"] and cards(eng)[cid]["ap"] <= left]
        cand = [c for c in cand if card_value(eng, member, c) > 0 and not cr.blocked(member, c.get("stance"))]
        if not cand:
            break
        best = min(cand, key=lambda c: (-card_value(eng, member, c), c["id"]))
        left -= best["ap"]
        member["rival_used"].append(best["id"])
        member["plays"].append({"side": "rival", "card": best["id"], "round": eng.pending_meeting["round"]})
        trap = cr.pop_trap(eng, member, best.get("stance"))            # face-down trap, if it matches
        if trap:
            member["plays"][-1]["trapped"] = True
            _apply_effects(eng, member, best, "rival", factor=cr.cfg(eng)["trap_effect_factor"])
            left = max(0, left - int(cr.cfg(eng)["trap_rival_ap_penalty"]))
        else:
            _apply_effects(eng, member, best, "rival")
        played.append(best["id"])
    return played


def _probe(eng: "SemiconductorEngine", member: dict, card: dict) -> float:
    """Support after this card (read-only; ignores a hidden trap, which staff cannot see)."""
    m = copy.deepcopy(member)
    _apply_effects(eng, m, card, "player")
    return m["support"]


def auto_play(eng: "SemiconductorEngine", member: Optional[dict] = None) -> List[str]:
    """Play the current round for the player with the rival's greedy rule, skipping cards whose cash
    cost exceeds 20% of current cash (simulation bot / "delegate to staff")."""
    _require_meeting(eng)
    member = member or current_member(eng)
    mt = eng.pending_meeting
    from . import gigo
    played = gigo.auto_discard(eng, mt, lambda cid: play_card(eng, cid))   # C5: drop curses first
    while True:
        cand = []
        for cid in mt["hand"]:
            card = cards(eng)[cid]
            if (card.get("cost") or {}).get("cash", 0) > AUTO_CASH_SHARE * max(0.0, eng.player.cash):
                continue
            if card_playable(eng, card, member)[0] and card_value(eng, member, card) > 0 \
                    and (not gigo.enabled(eng) or gigo.staff_ok(eng, mt, member, mt["round"], _probe(eng, member, card))):
                cand.append(card)
        if not cand:
            return played
        best = min(cand, key=lambda c: (-card_value(eng, member, c), c["id"]))
        play_card(eng, best["id"])
        played.append(best["id"])


def end_round(eng: "SemiconductorEngine") -> Optional[dict]:
    """Close the player's round: the rival answers, then the next round / member / finish.
    Returns the meeting summary when the meeting finished, else None."""
    _require_meeting(eng)
    c = cfg(eng)
    mt = eng.pending_meeting
    member = current_member(eng)
    from . import gigo
    if not gigo.before_rival(eng, mt, member, mt["round"]):   # C5: a GIGO ends the round without the rival
        rival_play(eng, member)
    from . import card_rules as cr
    cr.end_round_cleanup(member)                    # exempt lasts for this round only
    member["blocked"] = [b for b in member.get("blocked", []) if b["round"] > mt["round"]]
    if mt["round"] < c["rounds"]:
        cr.rival_exempt_after_round(eng, member, member["plays"], cards(eng), mt["round"])   # blocks next round
        mt["round"] += 1
        mt["ap"] = gigo.round_ap(eng, c["ap_per_round"], mt)
        if cr.enabled(eng) and member.get("rival_id") is not None:
            cr.telegraph_stance(eng, member, _peek_rival_first(eng, member))
        if gigo.skip_round(member, mt["round"]):        # level 2/3 GIGO swallows this round too
            return end_round(eng)
        return None
    member["done"] = True
    nxt = next((i for i, m in enumerate(mt["members"]) if not m["done"]), None)
    if nxt is None:
        return finish_meeting(eng)
    mt["current"], mt["round"], mt["ap"] = nxt, 1, gigo.round_ap(eng, c["ap_per_round"], mt)
    _refill(eng)
    _open_member(eng, mt["members"][nxt])
    return None


def auto_meeting(eng: "SemiconductorEngine") -> dict:
    """Delegate the rest of the meeting to auto_play."""
    _require_meeting(eng)
    while True:
        auto_play(eng)
        res = end_round(eng)
        if res is not None:
            return res


# ------------------------------------------------------------------ result (§7)
def finish_meeting(eng: "SemiconductorEngine") -> dict:
    c = cfg(eng)
    mt = eng.pending_meeting
    until = eng.t + c["allocation_quarters"]
    allocs = {k: v for k, v in eng.allocations.items() if eng.t < v["until_t"]}
    results = []
    for m in mt["members"]:
        a = {"share": round(m["support"] / 100.0, 6), "until_t": until,
             "price_mult": round(1 - m["margin_pct"] / 100.0, 6), "reserve": round(m["reserve_pct"] / 100.0, 6),
             "penalty_mult": c["penalty_mult"][m["max_risk"]], "rival_id": m["rival_id"],
             "label": mt["label"], "node": m["node"]}
        allocs[m["client"]] = a
        results.append({"client": m["client"], "rival_id": m["rival_id"], "share": a["share"],
                        "price_mult": a["price_mult"], "reserve": a["reserve"],
                        "penalty_mult": a["penalty_mult"],
                        "plays": [p["card"] for p in m["plays"] if p["side"] == "player"],
                        "rival_plays": [p["card"] for p in m["plays"] if p["side"] == "rival"]})
    eng.allocations = allocs
    summary = {"date": eng.date, "t": eng.t, "kind": mt["kind"], "case_id": mt["case_id"],
               "label": mt["label"], "results": results}
    eng.meeting_log = (eng.meeting_log + [summary])[-8:]
    eng.pending_meeting = None
    eng.log("年度產能分配會議：" + "、".join(f"拿下 {r['share'] * 100:.0f}%（{r['client']}）" for r in results))
    return summary


def allocation(eng: "SemiconductorEngine", client: str) -> Optional[dict]:
    """The client's active allocation, or None (then the old comp.share roll applies)."""
    if not eng.allocations:
        return None
    a = eng.allocations.get(client)
    if a is None or eng.t >= a["until_t"]:
        return None
    return a
