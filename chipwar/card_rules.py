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
        if p["side"] != side and not p.get("void") and not cards[p["card"]].get("special_kind"):   # utility / voided cards never set the wheel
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
        d = {"cards": {c["id"]: c for c in raw["cards"]}, "globals": {g["id"]: g for g in raw["globals"]},
             "gigo": {c["id"]: c for c in raw.get("gigo_cards", [])}}
        eng._card_specials = d
    return d


def specials(eng) -> Dict[str, dict]:
    """Special player cards (exempt / trap); empty unless card_rules is enabled."""
    if not enabled(eng):
        return {}
    from . import gigo
    return {**_specials_data(eng)["cards"], **gigo.cards(eng)}      # C5 GIGO cards only when gigo is on too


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
    if kind in ("gigo", "lock", "curse"):
        from . import gigo
        return gigo.limit_reason(eng, card, used_ids, all_cards)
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
            "rival_trap_set": bool(member.get("rival_trap")),
            "rival_trap_sprung": member.get("rival_trap_sprung"),
            "blocked": [b["stance"] for b in member.get("blocked", [])],
            "telegraph": member.get("telegraph") if rival_level(eng) >= 2 else None,
            **_gigo_view(eng, member),
            "global": ({"id": g["id"], "name": g["name_en"] if eng.lang == "en" else g["name_zh"],
                        "desc": g["desc_en"] if eng.lang == "en" else g["desc_zh"]} if g else None)}


def _gigo_view(eng, member: dict) -> dict:
    from . import gigo
    if not gigo.enabled(eng):
        return {}
    fin = eng.finance_negotiation
    state = fin if fin and member in fin.get("members", []) else eng.pending_meeting
    return {"gigo": gigo.public(eng, state, member)}


# ================================================================== C3: the rival uses specials, hard-mode telegraph
def rival_level(eng) -> int:
    """0 = the rival uses no specials (easy), 1 = exempt (normal), 2 = exempt + hidden trap + telegraph (hard)."""
    if not enabled(eng):
        return 0
    table = cfg(eng).get("rival_specials", {"easy": 0, "normal": 1, "hard": 2})
    return int(table.get(eng.difficulty, table.get("normal", 1)))


def setup_member(eng, member: dict, player_ids: List[str], all_cards: Dict[str, dict]) -> None:
    """Called when a member becomes current: the rival (hard) sets one hidden trap on the stance the
    player's remaining cards contain most (pure function of the shuffled deck, so no new randomness)."""
    if rival_level(eng) < 2 or "rival_trap" in member:
        return
    counts = {s: 0 for s in STANCES}
    for cid in player_ids:
        c = all_cards.get(cid, {})
        if not c.get("special_kind") and c.get("stance") in counts:
            counts[c["stance"]] += 1
    member["rival_trap"] = {"stance": sorted(STANCES, key=lambda s: (-counts[s], s))[0]}
    member["rival_exempt_used"] = 0


def blocked_for(member: dict, stance: Optional[str], rnd: int) -> bool:
    """Is the player forbidden to play this stance in round ``rnd`` (a rival exempt)?"""
    return any(b["stance"] == stance and b["round"] == rnd for b in member.get("blocked", []))


def rival_trap_factor(eng, member: dict, card: dict) -> Optional[float]:
    """If the player's (non-special) card springs the rival's hidden trap: consume it, return the factor."""
    t = member.get("rival_trap")
    if t and not card.get("special_kind") and card.get("stance") == t["stance"] and enabled(eng):
        member["rival_trap"] = None
        member["rival_trap_sprung"] = t["stance"]
        return float(cfg(eng)["trap_effect_factor"])
    return None


def rival_exempt_after_round(eng, member: dict, plays: List[dict], all_cards: Dict[str, dict], rnd: int) -> None:
    """After the rival's turn: block, for the player's next round, the stance the player used most this
    round (normal: once per member; hard: once per member too). Deterministic; announced publicly."""
    if rival_level(eng) < 1 or member.get("rival_exempt_used", 0) >= 1:
        return
    counts = {s: 0 for s in STANCES}
    for p in plays:
        c = all_cards.get(p["card"], {})
        if p["side"] == "player" and p["round"] == rnd and not p.get("void") and not c.get("special_kind") and c.get("stance") in counts:
            counts[c["stance"]] += 1
    best = sorted(STANCES, key=lambda s: (-counts[s], s))[0]
    if counts[best] == 0:
        return
    member["blocked"] = [{"stance": best, "round": rnd + 1}]
    member["rival_exempt_used"] = member.get("rival_exempt_used", 0) + 1


def telegraph_stance(eng, member: dict, first_card: Optional[dict]) -> Optional[str]:
    """Hard difficulty only: publicly announce the stance the rival will lead with next round."""
    if rival_level(eng) < 2:
        member["telegraph"] = None
        return None
    member["telegraph"] = first_card.get("stance") if first_card else None
    return member["telegraph"]
