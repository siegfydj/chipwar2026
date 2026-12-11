"""Order duel: an optional three-round card contest for one contested order (R-033).

Pure logic, no I/O. Everything is JSON state on ``eng.contested`` (list of dicts) so saves round-trip.
Default OFF (``config.order_duel.enabled``). With the switch off the engine draws exactly the same
random numbers as before, so every golden test is unchanged.

Design (docs/design/ORDER_DUEL.md):
  * A contested order is an order on a node where a rival is present. The client names two criteria
    it cares about. The player picks 3 of 5 dealt criteria cards and plays them in order; the rival
    plays 3 hidden cards at the same time. A card played on a criterion the client named counts double.
  * Each round the higher value wins a point. A "price" card always wins its round but cuts this
    order's price by ``price_card_discount``.
  * Rival strength is calibrated from the current win probability ``p`` (the same number the hidden
    roll used), so a player who plays non-price cards at random wins about ``p`` of the time and "AI auto"
    (the old hidden roll) has the same expected result. Skill (matching the client's criteria) pays.
"""
from __future__ import annotations

import math
from statistics import NormalDist
from typing import TYPE_CHECKING, Dict, List, Optional

if TYPE_CHECKING:  # pragma: no cover
    from .engine import SemiconductorEngine

CRITERIA = ["price", "tech", "yield", "capacity", "trust", "ecosystem"]
_ND = NormalDist()

DEFAULTS = {
    "enabled": False,
    "hand_size": 5,
    "rounds": 3,
    "double_mult": 2.0,
    "price_card_discount": 0.05,
    "noise": 0.35,                      # log-normal spread of the rival's card values
    "outcomes": {
        "3-0": {"price_mult": 1.10, "quarters": 2, "relation": 5},
        "2-1": {"price_mult": 1.00, "quarters": 0, "relation": 0},
        "1-2": {"price_mult": 0.95, "quarters": -2, "relation": 0, "volume_mult": 0.5},
        "0-3": {"price_mult": 1.00, "quarters": 0, "relation": -3, "lost": True},
    },
}


def cfg(eng: "SemiconductorEngine") -> dict:
    out = dict(DEFAULTS)
    out.update(eng.cfg.get("order_duel", {}))
    return out


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


# --- calibration ---------------------------------------------------------------------------
def round_win_prob(p: float, rounds: int = 3) -> float:
    """Per-round win probability q such that winning a majority of ``rounds`` has probability p."""
    p = min(max(p, 0.001), 0.999)
    need = rounds // 2 + 1

    def maj(q: float) -> float:
        return sum(math.comb(rounds, k) * q ** k * (1 - q) ** (rounds - k) for k in range(need, rounds + 1))

    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if maj(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# --- player card values --------------------------------------------------------------------
def card_values(eng: "SemiconductorEngine") -> Dict[str, float]:
    """Value of each criterion card for the player's company (roughly 8..28)."""
    co = eng.player
    order = eng.node_order
    best = order.index(co.best_node) / max(1, len(order) - 1)
    fabs = [f for f in co.fabs if f.operational]
    avg_yield = sum(f.yield_rate for f in fabs) / len(fabs) if fabs else 0.5
    cap = eng.capacity_by_node()
    com = eng.committed_by_node()
    total_cap = sum(cap.values())
    idle = max(0.0, (total_cap - sum(com.values())) / total_cap) if total_cap > 0 else 0.0
    return {
        "price": 14.0,
        "tech": 8 + 20 * best,
        "yield": 8 + 20 * min(1.0, avg_yield),
        "capacity": 8 + 20 * min(1.0, idle * 1.5),
        "trust": 8 + 20 * min(1.0, co.trust / 100),
        "ecosystem": 8 + 20 * min(1.0, len(co.researched) / max(1, len(eng.techs.order))),
    }


# --- contested orders ----------------------------------------------------------------------
def make_contested(eng: "SemiconductorEngine", client: dict, node: str, vol: float, price: float,
                   quarters: int, p: float, rival: Optional[str]) -> dict:
    crit = sorted(eng.rng.sample(CRITERIA, 2), key=CRITERIA.index)
    return {"client": client["name"], "node": node, "vol": round(vol, 1), "price": round(price, 2),
            "quarters": quarters, "p": round(p, 4), "rival": rival or "其他業者", "criteria": crit,
            "duel": None}


def _deal(eng: "SemiconductorEngine", c: dict) -> dict:
    k = cfg(eng)
    vals = card_values(eng)
    hand = eng.rng.sample(CRITERIA, k["hand_size"])
    hand_vals = {name: round(vals[name], 1) for name in hand}
    scored = [v for name, v in hand_vals.items() if name != "price"]    # the price card wins by rule, not by value
    m = math.exp(sum(math.log(v) for v in scored) / len(scored))      # geometric mean: log-space calibration
    q = round_win_prob(c["p"], k["rounds"])
    # spread of (player value / rival value) in log space: rival noise + doubling on each side + hand spread
    logs = [math.log(v) for v in scored]
    mean_l = sum(logs) / len(logs)
    var_hand = sum((x - mean_l) ** 2 for x in logs) / len(logs)
    var_double = (1 / 3) * (2 / 3) * math.log(k["double_mult"]) ** 2
    sigma = math.sqrt(k["noise"] ** 2 + 2 * var_double + var_hand)
    mu = -sigma * _ND.inv_cdf(min(max(q, 0.001), 0.999))
    rival_cards, rival_vals = [], []
    for _ in range(k["rounds"]):
        crit = eng.rng.choice(CRITERIA)
        z = eng.rng.gauss(0, 1)
        v = m * math.exp(mu + k["noise"] * z)
        if crit in c["criteria"]:
            v *= k["double_mult"]
        rival_cards.append(crit)
        rival_vals.append(round(v, 1))
    return {"hand": hand, "hand_vals": hand_vals, "played": [], "rival_cards": rival_cards,
            "rival_vals": rival_vals, "round_results": [], "done": False, "result": None}


def _get(eng: "SemiconductorEngine", index: int) -> dict:
    eng._require_no_event()
    if not 0 <= index < len(eng.contested):
        raise ValueError(f"no contested order #{index}")
    return eng.contested[index]


def start(eng: "SemiconductorEngine", index: int) -> dict:
    c = _get(eng, index)
    if c["duel"] is None:
        c["duel"] = _deal(eng, c)
    return c


def play(eng: "SemiconductorEngine", index: int, card: str) -> dict:
    """Play ``card`` as the next round. Resolves the duel after the last round."""
    c = start(eng, index)
    d, k = c["duel"], cfg(eng)
    if d["done"]:
        raise ValueError("this duel is already finished")
    if card not in d["hand"] or card in d["played"]:
        raise ValueError(f"card {card} is not in your hand or was already played")
    r = len(d["played"])
    d["played"].append(card)
    pv = d["hand_vals"][card] * (k["double_mult"] if card in c["criteria"] else 1.0)
    rv = d["rival_vals"][r]
    win = card == "price" or pv > rv
    d["round_results"].append({"card": card, "value": round(pv, 1), "rival_card": d["rival_cards"][r],
                               "rival_value": rv, "win": bool(win)})
    if len(d["played"]) >= k["rounds"]:
        _finish(eng, c)
    return c


def _finish(eng: "SemiconductorEngine", c: dict) -> None:
    k, d = cfg(eng), c["duel"]
    wins = sum(1 for r in d["round_results"] if r["win"])
    key = f"{wins}-{k['rounds'] - wins}"
    if key not in k["outcomes"]:                        # other round counts: map by share of wins
        key = {0: "0-3", 1: "1-2", 2: "2-1", 3: "3-0"}[min(3, round(3 * wins / k["rounds"]))]
    out = dict(k["outcomes"][key])
    cards_price = sum(1 for r in d["round_results"] if r["card"] == "price")
    out["price_mult"] = round(out.get("price_mult", 1.0) * (1 - k["price_card_discount"]) ** cards_price, 4)
    d["done"] = True
    d["result"] = {"score": key, "wins": wins, **out}
    _apply(eng, c, out)


def _apply(eng: "SemiconductorEngine", c: dict, out: dict) -> None:
    from .models import Contract
    from . import traits as tr
    rel = out.get("relation", 0)
    if rel:
        eng.player.relations[c["client"]] = max(0.0, min(100.0, eng.relation(c["client"]) + rel))
    score = c["duel"]["result"]["score"] if c["duel"] and c["duel"]["result"] else "AI"
    if out.get("lost"):
        eng.battle["lost"][c["rival"]] = eng.battle["lost"].get(c["rival"], 0) + 1
        eng.log(f"卡牌戰 {score}：{c['client']} {c['node']} 訂單被 {c['rival']} 搶走")
        return
    keep = tr.client_keep_prob(eng, c["client"])
    if keep < 1.0 and eng.rng.random() > keep:
        eng.battle["lost"]["客戶疑慮"] = eng.battle["lost"].get("客戶疑慮", 0) + 1
        eng.log(f"卡牌戰 {score}：{c['client']} 對我方有疑慮，訂單作罷")
        return
    eng.battle["won"] += 1
    vol = round(c["vol"] * out.get("volume_mult", 1.0), 1)
    q = max(1, c["quarters"] + int(out.get("quarters", 0)))
    price = round(c["price"] * out.get("price_mult", 1.0), 2)
    eng.offers.append(Contract(c["client"], c["node"], vol, price, q))
    eng.log(f"卡牌戰 {score}：拿下 {c['client']} {c['node']} 訂單（{vol:.1f}K × {price:.1f} 萬，{q} 季）")


def auto(eng: "SemiconductorEngine", index: int) -> dict:
    """AI plays for you: the old hidden roll with the same win probability (same expected result)."""
    c = _get(eng, index)
    if c["duel"] is not None and c["duel"]["done"]:
        raise ValueError("this duel is already finished")
    win = eng.rng.random() <= c["p"]
    c["duel"] = {"hand": [], "hand_vals": {}, "played": [], "rival_cards": [], "rival_vals": [],
                 "round_results": [], "done": True,
                 "result": {"score": "AI", "wins": None, "lost": not win, "price_mult": 1.0}}
    _apply(eng, c, {"lost": not win})
    return c


def auto_all(eng: "SemiconductorEngine") -> int:
    eng._require_no_event()
    n = 0
    for i, c in enumerate(eng.contested):
        if c["duel"] is None or not c["duel"]["done"]:
            auto(eng, i)
            n += 1
    return n


def pending(eng: "SemiconductorEngine") -> List[int]:
    return [i for i, c in enumerate(eng.contested) if c["duel"] is None or not c["duel"]["done"]]
