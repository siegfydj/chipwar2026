"""T21 card rules shared by the T4 annual meeting and the T19 financing negotiation.

Spec: docs/design/CARD_COUNTERS.md. C1 = the stance wheel. Every card carries a ``stance``:
DATA (facts, forecasts, yield, technology), TRUST (relationships, endorsement, ecosystem) or
TERMS (price, concessions, collateral, capacity). The wheel is DATA > TRUST > TERMS > DATA: a card
that beats the opponent's most recent card gets ``win_mult`` on its effects, one that loses gets
``lose_mult``, otherwise 1. The opponent's last card is public, so this is reading, not guessing.

Disabled (the default) every multiplier is exactly 1.0 and nothing else changes.
"""
from __future__ import annotations

from typing import Dict, List, Optional

STANCES = ("DATA", "TRUST", "TERMS")
BEATS = {("DATA", "TRUST"), ("TRUST", "TERMS"), ("TERMS", "DATA")}
DEFAULTS = {"enabled": False, "win_mult": 1.5, "lose_mult": 0.5}


def cfg(eng) -> dict:
    c = dict(DEFAULTS)
    c.update(eng.cfg.get("card_rules", {}))
    return c


def enabled(eng) -> bool:
    return bool(eng.cfg.get("card_rules", {}).get("enabled", False))


def relation(mine: Optional[str], theirs: Optional[str]) -> str:
    """'win', 'lose' or 'even' for my stance against the opponent's."""
    if not mine or not theirs or mine == theirs:
        return "even"
    if (mine, theirs) in BEATS:
        return "win"
    return "lose"


def last_opposing_stance(plays: List[dict], side: str, cards: Dict[str, dict]) -> Optional[str]:
    """Stance of the most recent card played by the other side (None before it plays)."""
    for p in reversed(plays):
        if p["side"] != side and not cards[p["card"]].get("special_kind"):   # utility cards never set the wheel
            return cards[p["card"]].get("stance")
    return None


def multiplier(eng, plays: List[dict], side: str, card: dict, cards: Dict[str, dict],
               gid: Optional[str] = None) -> float:
    if not enabled(eng):
        return 1.0
    c = cfg(eng)
    rel = relation(card.get("stance"), last_opposing_stance(plays, side, cards))
    m = float(c["win_mult"]) if rel == "win" else float(c["lose_mult"]) if rel == "lose" else 1.0
    return m * stance_factor(eng, gid, card.get("stance"))


def preview(eng, plays: List[dict], side: str, card: dict, cards: Dict[str, dict],
            gid: Optional[str] = None) -> dict:
    """UI projection: this card's stance, the opponent's last stance and the multiplier it would get."""
    opp = last_opposing_stance(plays, side, cards)
    return {"stance": card.get("stance"), "against": opp, "relation": relation(card.get("stance"), opp),
            "multiplier": multiplier(eng, plays, side, card, cards, gid)}


# ================================================================== C2: special cards and global conditions
def _specials_data(eng) -> dict:
    d = getattr(eng, "_card_specials", None)
    if d is None:
        from .engine import load_json
        raw = load_json("card_specials.json")
        d = {"cards": {c["id"]: c for c in raw["cards"]}, "globals": {g["id"]: g for g in raw["globals"]}}
        eng._card_specials = d
    return d


def specials(eng) -> Dict[str, dict]:
    """Special player cards (exempt / trap); empty unless card_rules is enabled."""
    return dict(_specials_data(eng)["cards"]) if enabled(eng) else {}


def draw_global(eng) -> Optional[str]:
    """One public global condition per meeting; the only rng use of C2, and only when enabled."""
    if not enabled(eng) or not cfg(eng).get("globals_enabled", True):
        return None
    ids = sorted(_specials_data(eng)["globals"])
    return ids[eng.rng.randrange(len(ids))]


def global_def(eng, gid: Optional[str]) -> Optional[dict]:
    return _specials_data(eng)["globals"].get(gid) if gid else None


def criterion_factor(eng, gid: Optional[str], criterion: str) -> float:
    g = global_def(eng, gid)
    if not g or not enabled(eng):
        return 1.0
    base = criterion[6:] if criterion.startswith("rival_") else criterion
    return float(g.get("criterion_mult", {}).get(base, 1.0))


def stance_factor(eng, gid: Optional[str], stance: Optional[str]) -> float:
    g = global_def(eng, gid)
    if not g or not enabled(eng):
        return 1.0
    return float(g.get("stance_mult", {}).get(stance, 1.0))


def rival_ap_bonus(eng, gid: Optional[str]) -> int:
    g = global_def(eng, gid)
    return int(g.get("rival_ap_delta", 0)) if g and enabled(eng) else 0


def special_used(state_used: List[str], all_cards: Dict[str, dict], kind: str) -> int:
    return sum(1 for cid in state_used if all_cards.get(cid, {}).get("special_kind") == kind)


def special_limit_reason(eng, card: dict, member: dict, used_ids: List[str], all_cards: Dict[str, dict]) -> Optional[str]:
    """None if the special card may be played, else a short reason key (shared by checks and play)."""
    kind = card.get("special_kind")
    if not kind:
        return None
    c = cfg(eng)
    if kind == "exempt" and special_used(used_ids, all_cards, "exempt") >= int(c["max_exempt_per_meeting"]):
        return "exempt"
    if kind == "trap" and len([t for t in [member.get("trap")] if t]) >= int(c["max_traps_face_down"]):
        return "trap"
    return None


def apply_special(eng, member: dict, card: dict, rnd: int) -> None:
    """Resolve a special card the player just played (state lives on the member, saved with the game)."""
    kind = card.get("special_kind")
    if kind == "exempt":
        member.setdefault("shields", []).append({"stance": card["stance"], "round": rnd})
    elif kind == "trap":
        member["trap"] = {"stance": card["stance"], "round": rnd}


def blocked(member: dict, stance: Optional[str]) -> bool:
    """Is the rival forbidden to play a card of this stance right now (an active exempt)?"""
    return any(s["stance"] == stance for s in member.get("shields", []))


def pop_trap(eng, member: dict, stance: Optional[str]) -> Optional[dict]:
    """Trigger and consume the face-down trap if it matches the rival card's stance."""
    t = member.get("trap")
    if t and t["stance"] == stance and enabled(eng):
        member["trap"] = None
        return t
    return None


def end_round_cleanup(member: dict) -> None:
    if member.get("shields"):
        member["shields"] = []


def public_view(eng, member: dict, gid: Optional[str]) -> dict:
    """What the UI may show: active shields, whether a trap is set (not its stance), the global condition."""
    g = global_def(eng, gid)
    return {"enabled": enabled(eng),
            # C4: UI-only overtime clock settings (the item count lives in the browser, never in the save)
            "overtime": dict(cfg(eng).get("overtime", {"items_per_match": 0, "seconds": 0, "max_per_round": 0})),
            "shields": [s["stance"] for s in member.get("shields", [])],
            "trap_set": bool(member.get("trap")),
            "global": ({"id": g["id"], "name": g["name_en"] if eng.lang == "en" else g["name_zh"],
                        "desc": g["desc_en"] if eng.lang == "en" else g["desc_zh"]} if g else None)}
