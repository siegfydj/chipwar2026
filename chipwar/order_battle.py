"""Order card battle (owner playtest 2026-12-02): every contested offer is a 3-round card duel.

Off unless config "order_battle".enabled. When on, _generate_offers() no longer drops the offers
rivals would have won: every offer on a node a rival also covers carries ``Contract.battle`` and
must be fought (play_card x3) or auto-resolved before it can be accepted. With no rival on the node the
opponent is the client's in-house fab (still the hidden roll's outcome on auto).

Auto-resolve keeps today's odds exactly: the hidden roll _generate_offers() already makes becomes
``battle["auto"]`` ("win" -> small win on the base terms, "lose" -> big loss, the rival takes it),
so a player who always skips gets the same expected result as with the feature off.

A round: both sides reveal one card from a hand of criteria (price, tech, yield, capacity, trust,
ecosystem). Card value = 3 + the side's real strength on that criterion; a criterion the client
cares about ("needs", 2 of 6) counts double. Price always takes the round but cuts the offer's price
(config price_card_cut); if both play price the round is a tie. After 3 rounds the score decides:

    3:0 big_win    price x (1 + big_win_price), +big_win_quarters, relation +big_win_relation
    win small_win  base terms
    loss small_loss half the volume, price x (1 - small_loss_price), quarters -small_loss_quarters
    0:3 big_loss   the rival takes the order, relation -big_loss_relation
A tied score goes to the side with more total points (ties of points go to the rival).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional

from . import competitors as comp
from .finance import ActionError

if TYPE_CHECKING:
    from .engine import SemiconductorEngine
    from .models import Contract

CRITERIA = ("price", "tech", "yield", "capacity", "trust", "ecosystem")
LABELS = {"price": ("報價", "Price"), "tech": ("技術", "Technology"), "yield": ("良率", "Yield"),
          "capacity": ("產能", "Capacity"), "trust": ("信任", "Trust"), "ecosystem": ("生態系", "Ecosystem")}
PRICE_VALUE = 99.0


def cfg(eng: "SemiconductorEngine") -> dict:
    return eng.cfg.get("order_battle") or {}


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


# ------------------------------------------------------------------ creation (called by _generate_offers)
def new_battle(eng: "SemiconductorEngine", client: dict, node: str, player_won_roll: bool,
               rival_name: Optional[str] = None) -> Optional[dict]:
    """Battle record for an offer on `node`. Every offer is fought (owner 2026-12-02): with no rival
    foundry on the node the opponent is the client's own in-house fab, an easy duel."""
    rivals = comp.covering(eng, node)
    if not rivals:
        rival_name = "客戶自有工廠" if eng.lang != "en" else "In-house fab"
    elif rival_name is None:
        r = comp.pick_winner(eng, node)
        rival_name = r.name if r else rivals[0].name
    tier_needs = (("tech", "capacity"), ("tech", "yield"), ("tech", "ecosystem")) if client.get("tier") == "leading" \
        else (("price", "capacity"), ("price", "trust"), ("yield", "trust"))
    needs = list(eng.rng.choice(tier_needs))
    return {"rival": rival_name, "auto": "win" if player_won_roll else "lose", "needs": needs,
            "status": "open", "rounds": [], "hand": None, "rival_hand": None, "result": None,
            "tier": client.get("tier")}


# ------------------------------------------------------------------ strengths
def _clamp(v: float, lo: float = 0.0, hi: float = 6.0) -> float:
    return max(lo, min(hi, v))


def _rival(eng: "SemiconductorEngine", name: str):
    return next((r for r in eng.rivals if r.name == name), None)


def player_values(eng: "SemiconductorEngine", o: "Contract") -> Dict[str, float]:
    co = eng.player
    node = o.tech_node
    r = _rival(eng, o.battle["rival"])
    ri = eng.node_order.index(r.node) if r and r.node else eng.node_order.index(node)
    pi = eng.node_order.index(co.best_node)
    fabs = [f for f in co.fabs if f.operational]
    avg_yield = sum(f.yield_rate for f in fabs) / len(fabs) if fabs else 0.6
    free = eng.capacity_by_node().get(node, 0.0) - eng.committed_by_node().get(node, 0.0)
    cap_bonus = 3.0 if free >= 2 * o.wafers_per_quarter else 2.0 if free >= o.wafers_per_quarter else 0.0 if free > 0 else -2.0
    terms = {
        "tech": _clamp(2 * (pi - ri) + 1, -3, 3),
        "yield": _clamp((avg_yield - 0.7) * 20, -3, 3),
        "capacity": cap_bonus,
        "trust": _clamp((co.trust - 50) / 15, -3, 3),
        "ecosystem": _clamp((eng.relation(o.client_name) - 50) / 15, -3, 3),
    }
    out = {"price": PRICE_VALUE}
    for k, t in terms.items():          # your real strength counts half; the deal adds the luck
        out[k] = round(max(0.5, 3 + 0.5 * t + eng.rng.uniform(-1.5, 1.5)), 1)
    return out


def rival_values(eng: "SemiconductorEngine", o: "Contract") -> Dict[str, float]:
    """The rival's hand is tied to the hidden roll: an offer the roll gave the rival is a hard duel,
    one the roll gave you is an easier one. Skill moves the odds; skipping keeps them."""
    c = cfg(eng)
    edge = c.get("rival_edge_lose", 2.0) if o.battle["auto"] == "lose" else c.get("rival_edge_win", 0.5)
    out = {"price": PRICE_VALUE}
    for k in CRITERIA[1:]:
        out[k] = round(max(0.5, 3 + edge + eng.rng.uniform(-1.5, 1.5)), 1)
    return out


def _deal(eng: "SemiconductorEngine", values: Dict[str, float], size: int) -> Dict[str, float]:
    keys = list(CRITERIA)
    eng.rng.shuffle(keys)
    return {k: values[k] for k in keys[:size]}


def _ensure_dealt(eng: "SemiconductorEngine", o: "Contract"):
    b = o.battle
    if b["hand"] is None:
        size = int(cfg(eng).get("hand_size", 5))
        b["hand"] = _deal(eng, player_values(eng, o), size)
        rv = _deal(eng, rival_values(eng, o), size)
        # rival AI: its three strongest cards on the client's needs first, price as a last resort
        order = sorted((k for k in rv if k != "price"),
                       key=lambda k: -(rv[k] * (2 if k in b["needs"] else 1)))[:3]
        if len(order) < 3 and "price" in rv:
            order.append("price")
        b["rival_hand"] = {k: rv[k] for k in order}
        b["rival_order"] = order


# ------------------------------------------------------------------ actions
def _offer(eng: "SemiconductorEngine", index: int) -> "Contract":
    if not 0 <= index < len(eng.offers):
        raise ActionError("offer_missing")
    o = eng.offers[index]
    if not o.battle or o.battle.get("status") != "open":
        raise ActionError("battle_not_open")
    return o


def start(eng: "SemiconductorEngine", index: int) -> dict:
    o = _offer(eng, index)
    _ensure_dealt(eng, o)
    return view(eng, o, index)


def play_card(eng: "SemiconductorEngine", index: int, card: str) -> dict:
    o = _offer(eng, index)
    _ensure_dealt(eng, o)
    b = o.battle
    if card not in b["hand"]:
        raise ActionError("battle_card_missing", {"card": card})
    rounds = int(cfg(eng).get("rounds", 3))
    pv_raw = b["hand"].pop(card)
    rc = b["rival_order"][len(b["rounds"])]
    rv_raw = b["rival_hand"][rc]
    pv = pv_raw * (2 if card in b["needs"] and card != "price" else 1)
    rv = rv_raw * (2 if rc in b["needs"] and rc != "price" else 1)
    if card == "price":
        o.price_per_wafer = round(o.price_per_wafer * (1 - cfg(eng).get("price_card_cut", 0.05)), 2)
    win = 1 if pv > rv else -1 if pv < rv else 0
    b["rounds"].append({"card": card, "value": pv, "rival_card": rc, "rival_value": rv, "win": win})
    if len(b["rounds"]) >= rounds:
        _finish(eng, index, o)
    return view(eng, o, index)


def auto(eng: "SemiconductorEngine", index: int) -> dict:
    o = _offer(eng, index)
    result = "small_win" if o.battle["auto"] == "win" else "big_loss"
    _apply(eng, index, o, result, auto=True)
    return view(eng, o, index)


def auto_all(eng: "SemiconductorEngine") -> int:
    n = 0
    for i in reversed(range(len(eng.offers))):
        b = eng.offers[i].battle
        if b and b.get("status") == "open":
            auto(eng, i)
            n += 1
    return n


def open_count(eng: "SemiconductorEngine") -> int:
    return sum(1 for o in eng.offers if o.battle and o.battle.get("status") == "open")


def _finish(eng: "SemiconductorEngine", index: int, o: "Contract"):
    rs = o.battle["rounds"]
    pw = sum(1 for r in rs if r["win"] > 0)
    rw = sum(1 for r in rs if r["win"] < 0)
    if pw == rw:
        pts = sum(min(r["value"], 12) for r in rs) - sum(min(r["rival_value"], 12) for r in rs)
        pw, rw = (pw + 1, rw) if pts > 0 else (pw, rw + 1)
    if pw > rw:
        result = "big_win" if rw == 0 and pw >= 2 else "small_win"
    else:
        result = "big_loss" if pw == 0 else "small_loss"
    _apply(eng, index, o, result)


def _apply(eng: "SemiconductorEngine", index: int, o: "Contract", result: str, auto: bool = False):
    c = cfg(eng)
    b = o.battle
    b["status"], b["result"], b["auto_used"] = "done", result, auto
    name = o.client_name
    rel = eng.player.relations
    if result == "big_win":
        o.price_per_wafer = round(o.price_per_wafer * (1 + c.get("big_win_price", 0.10)), 2)
        o.quarters_left += int(c.get("big_win_quarters", 2))
        rel[name] = min(100.0, eng.relation(name) + c.get("big_win_relation", 5))
        if b.get("tier") == "leading" and not auto:
            from . import rd_materials as rm
            rm.add_codev(eng, name)
    elif result == "small_loss":
        o.wafers_per_quarter = round(o.wafers_per_quarter * 0.5, 1)
        o.price_per_wafer = round(o.price_per_wafer * (1 - c.get("small_loss_price", 0.05)), 2)
        o.quarters_left = max(2, o.quarters_left - int(c.get("small_loss_quarters", 2)))
    elif result == "big_loss":
        rel[name] = max(0.0, eng.relation(name) - c.get("big_loss_relation", 3))
        eng.offers.pop(index)
        eng.log(f"接單戰：{b['rival']} 拿下 {name} {o.tech_node} 訂單")
        return
    label = {"big_win": "大勝", "small_win": "小勝", "small_loss": "小敗（分到一半）"}[result]
    eng.log(f"接單戰{'（AI 代打）' if auto else ''}：{name} {o.tech_node} {label}")


def view(eng: "SemiconductorEngine", o: "Contract", index: int) -> dict:
    b = o.battle
    zh = eng.lang != "en"
    lab = {k: v[0 if zh else 1] for k, v in LABELS.items()}
    shown_rival = {k: v for k, v in (b.get("rival_hand") or {}).items()
                   if k in {r["rival_card"] for r in b["rounds"]}}
    return {"index": index, "client": o.client_name, "node": o.tech_node, "rival": b["rival"],
            "needs": b["needs"], "status": b["status"], "result": b.get("result"),
            "hand": [{"card": k, "label": lab[k], "value": v, "need": k in b["needs"]}
                     for k, v in (b.get("hand") or {}).items()],
            "rival_cards_left": len(b.get("rival_order") or []) - len(b["rounds"]) if b.get("rival_order") else None,
            "rival_shown": shown_rival,
            "rounds": b["rounds"], "labels": lab,
            "wafers": o.wafers_per_quarter, "price": o.price_per_wafer, "quarters": o.quarters_left,
            "rounds_total": int(cfg(eng).get("rounds", 3))}
