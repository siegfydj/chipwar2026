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
        if p["side"] != side:
            return cards[p["card"]].get("stance")
    return None


def multiplier(eng, plays: List[dict], side: str, card: dict, cards: Dict[str, dict]) -> float:
    if not enabled(eng):
        return 1.0
    c = cfg(eng)
    rel = relation(card.get("stance"), last_opposing_stance(plays, side, cards))
    return float(c["win_mult"]) if rel == "win" else float(c["lose_mult"]) if rel == "lose" else 1.0


def preview(eng, plays: List[dict], side: str, card: dict, cards: Dict[str, dict]) -> dict:
    """UI projection: this card's stance, the opponent's last stance and the multiplier it would get."""
    opp = last_opposing_stance(plays, side, cards)
    return {"stance": card.get("stance"), "against": opp, "relation": relation(card.get("stance"), opp),
            "multiplier": multiplier(eng, plays, side, card, cards)}
