"""T21 C5: the "Garbage In, Garbage Out" special card (docs/design/GIGO_CARD.md).

Shared by the T4 annual meeting (``eng.pending_meeting``) and the T19 financing negotiation
(``eng.finance_negotiation``); ``state`` below is whichever of those dicts is active.

* **void**: every play of the current round (both sides) loses its effect: the member's scores
  go back to the snapshot taken at the start of the round. Costs already paid are not refunded.
* GIGO level 1 voids and ends the round (the rival does not play); level 2 also skips the next
  round; level 3 skips every remaining round of this member.
* lock ("minutes signed"): this round cannot be voided; a rival GIGO fizzles and costs it AP.
* curse ("rambling"): injected into the player's next meeting of the same kind after an own
  level 2/3 GIGO (or a tired CEO); 1 AP to discard, otherwise -1 AP next round (minimum 1).
* The rival (normal/hard) holds one GIGO per meeting and plays it, before its own cards, when the
  player's round raised support by at least ``rival_trigger``. Deterministic, no randomness.

Active only when ``card_rules.enabled`` and ``card_rules.gigo.enabled``; otherwise every hook is
a no-op and games are bit-identical to before.
"""
from __future__ import annotations

import copy
from typing import Dict, List, Optional

DEFAULTS = {
    "enabled": False, "player_max_per_meeting": 1, "lv2_trust_loss": 1, "lv3_trust_loss": 2,
    "curses": {"lv2": 1, "lv3": 2, "tired_ceo": 1, "max_per_meeting": 2, "tired_ceo_stamina": 30, "ap_penalty": 1},
    "rival": {"easy": 0, "normal": 1, "hard": 2, "rival_trigger": 16, "rival_lv2_trigger": 20},
    "lock": {"max_per_meeting": 1, "backfire_rival_ap": 1},
    "ui_timer_cut_seconds": 10,
}
SNAP_KEYS = ("mods_player", "mods_rival", "direct_support", "mods", "support")
CURSE_IDS = ("sp_curse_rambling_1", "sp_curse_rambling_2")
GIGO_IDS = ("sp_gigo_lv1", "sp_gigo_lv2", "sp_gigo_lv3")
RIVAL_CARD = {1: "sp_gigo_lv1", 2: "sp_gigo_lv2"}      # shown in the log when the rival plays its GIGO
KINDS = ("gigo", "lock", "curse")


def cfg(eng) -> dict:
    raw = (eng.cfg.get("card_rules") or {}).get("gigo") or {}
    out = copy.deepcopy(DEFAULTS)
    for k, v in raw.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def enabled(eng) -> bool:
    from . import card_rules as cr
    return cr.enabled(eng) and bool(((eng.cfg.get("card_rules") or {}).get("gigo") or {}).get("enabled", False))


def cards(eng) -> Dict[str, dict]:
    """The five GIGO-family cards (empty unless enabled)."""
    if not enabled(eng):
        return {}
    from . import card_rules as cr
    return dict(cr._specials_data(eng)["gigo"])


def rival_level(eng) -> int:
    if not enabled(eng):
        return 0
    r = cfg(eng)["rival"]
    return int(r.get(eng.difficulty, r.get("normal", 1)))


# ------------------------------------------------------------------ meeting start
def _tired_ceo(eng) -> bool:
    if getattr(eng, "execs", None) is None:
        return False
    from . import executives as ex
    eid = ex.holder(eng, "ceo")
    if not eid:
        return False
    s = eng.execs["staff"].get(eid) or {}
    return float(s.get("stamina", 100)) < float(cfg(eng)["curses"]["tired_ceo_stamina"])


def start(eng, state: dict, kind: str) -> None:
    """Called once when a meeting/negotiation starts, after its deck is shuffled and before the
    first hand is dealt: rival GIGO count and the curses this meeting inherits (no randomness)."""
    if not enabled(eng):
        return
    c = cfg(eng)["curses"]
    book = eng.gigo if isinstance(getattr(eng, "gigo", None), dict) else {}
    pending = int(book.get("curses", {}).get(kind, 0))
    n = min(int(c["max_per_meeting"]), pending + (int(c["tired_ceo"]) if _tired_ceo(eng) else 0), len(CURSE_IDS))
    book.setdefault("curses", {})[kind] = 0
    eng.gigo = book
    deck = state["deck"]
    for i, cid in enumerate(CURSE_IDS[:n]):
        deck.insert(min(2 * i, len(deck)), cid)       # positions 0 and 2: they reach the hand early
    state["gigo"] = {"rival_left": 1 if rival_level(eng) >= 1 else 0, "curses": n}
    if int(cfg(eng)["player_max_per_meeting"]) > 0:
        state["hand"].extend(GIGO_IDS)                # always at hand, outside hand_size (no dead draws)


def hand_count(state: dict) -> int:
    """Hand size for refills: the GIGO cards do not take a slot."""
    return sum(1 for cid in state["hand"] if cid not in GIGO_IDS)


def in_deck(card: dict) -> bool:
    """Ordinary deck building skips curses and GIGO cards (they only arrive through start())."""
    return not card.get("no_deck")


# ------------------------------------------------------------------ snapshot and void
def snapshot(eng, member: dict, rnd: int) -> None:
    """Remember the member's scores at the start of round ``rnd`` (lazy: first call in the round)."""
    if not enabled(eng) or (member.get("gigo_snap") or {}).get("round") == rnd:
        return
    member["gigo_snap"] = {"round": rnd, "vals": {k: copy.deepcopy(member[k]) for k in SNAP_KEYS if k in member}}


def _void_round(member: dict, rnd: int) -> None:
    snap = member.get("gigo_snap") or {}
    if snap.get("round") == rnd:
        for k, v in snap["vals"].items():
            member[k] = copy.deepcopy(v)
    for p in member["plays"]:
        if p["round"] == rnd:
            p["void"] = True


def round_gain(member: dict, rnd: int) -> float:
    snap = member.get("gigo_snap") or {}
    if snap.get("round") != rnd:
        return 0.0
    return float(member["support"]) - float(snap["vals"].get("support", member["support"]))


def _book_curses(eng, kind: str, n: int) -> None:
    if n <= 0:
        return
    book = eng.gigo if isinstance(getattr(eng, "gigo", None), dict) else {}
    cur = book.setdefault("curses", {})
    cur[kind] = min(int(cfg(eng)["curses"]["max_per_meeting"]), int(cur.get(kind, 0)) + n)
    eng.gigo = book


# ------------------------------------------------------------------ player cards
def limit_reason(eng, card: dict, used_ids: List[str], all_cards: Dict[str, dict]) -> Optional[str]:
    kind = card.get("special_kind")
    c = cfg(eng)
    count = sum(1 for cid in used_ids if all_cards.get(cid, {}).get("special_kind") == kind)
    if kind == "gigo" and count >= int(c["player_max_per_meeting"]):
        return "gigo"
    if kind == "lock" and count >= int(c["lock"]["max_per_meeting"]):
        return "lock"
    return None


def player_special(eng, state: dict, member: dict, card: dict, rnd: int, rounds: int, kind: str) -> None:
    """Resolve a GIGO-family card the player just played (AP and hand already handled)."""
    sk = card.get("special_kind")
    if sk == "lock":
        member["gigo_lock"] = rnd
    elif sk == "gigo":
        lv = int(card.get("gigo_level", 1))
        used = sum(1 for cid in state.get("used", []) if cid in GIGO_IDS)
        if used >= int(cfg(eng)["player_max_per_meeting"]):
            state["hand"][:] = [cid for cid in state["hand"] if cid not in GIGO_IDS]
        if member.get("gigo_lock") != rnd:               # your own signed minutes also protect this round
            _void_round(member, rnd)
        through = rnd + 1 if lv == 2 else rounds if lv == 3 else rnd
        member["gigo_skip"] = {"through": min(through, rounds), "by": "player", "level": lv}
        state["ap"] = 0
        c = cfg(eng)
        loss = float(c["lv2_trust_loss"]) if lv == 2 else float(c["lv3_trust_loss"]) if lv == 3 else 0.0
        if loss:
            eng.player.trust = max(0.0, eng.player.trust - loss)
        _book_curses(eng, kind, int(c["curses"]["lv2"]) if lv == 2 else int(c["curses"]["lv3"]) if lv == 3 else 0)
    # curse: playing it only discards it (AP already paid)


# ------------------------------------------------------------------ end of the player's round
def before_rival(eng, state: dict, member: dict, rnd: int) -> bool:
    """Called at the start of end_round. Returns True when the rival does not play this round
    (a GIGO already ended it, or the rival plays its own GIGO now)."""
    if not enabled(eng) or member.get("rival_id", "x") is None:
        return False
    snapshot(eng, member, rnd)
    sk = member.get("gigo_skip")
    if sk and rnd <= sk["through"]:
        return True
    g = state.get("gigo") or {}
    r = cfg(eng)["rival"]
    lvl = rival_level(eng)
    gain = round_gain(member, rnd)
    if lvl < 1 or g.get("rival_left", 0) <= 0 or gain < float(r["rival_trigger"]) - 1e-9:
        return False
    g["rival_left"] -= 1
    lv = 2 if lvl >= 2 and gain >= float(r["rival_lv2_trigger"]) - 1e-9 else 1
    play = {"side": "rival", "card": RIVAL_CARD[lv], "round": rnd, "gigo": lv}
    g["rival_last"] = {"level": lv, "fizzled": member.get("gigo_lock") == rnd}       # for the UI, which may already show the next member
    if member.get("gigo_lock") == rnd:
        play["fizzled"] = True
        member["gigo_rival_ap"] = {"round": rnd + 1, "delta": -int(cfg(eng)["lock"]["backfire_rival_ap"])}
        member["plays"].append(play)
    else:
        _void_round(member, rnd)
        member["plays"].append(play)
        member["gigo_skip"] = {"through": rnd + 1 if lv == 2 else rnd, "by": "rival", "level": lv}
    return True


def skip_round(member: dict, rnd: int) -> bool:
    """Is round ``rnd`` of this member swallowed by an earlier GIGO (so end_round runs at once)?"""
    sk = member.get("gigo_skip")
    return bool(sk) and rnd <= sk["through"]


def rival_ap_delta(member: dict, rnd: int) -> int:
    b = member.get("gigo_rival_ap")
    return int(b["delta"]) if b and b["round"] == rnd else 0


def round_ap(eng, base: int, state: dict) -> int:
    """AP for the next round: each curse still in hand costs ``ap_penalty`` (never below 1)."""
    if not enabled(eng):
        return base
    n = sum(1 for cid in state.get("hand", []) if cid in CURSE_IDS)
    if not n:
        return base
    return max(min(1, base), base - n * int(cfg(eng)["curses"]["ap_penalty"]))


def auto_discard(eng, state: dict, play) -> List[str]:
    """Delegation / bots: with 2+ AP, discard curses first (1 AP each), keeping at least 1 AP."""
    if not enabled(eng):
        return []
    out = []
    for cid in list(state.get("hand", [])):
        if cid in CURSE_IDS and state["ap"] >= 2:
            play(cid)
            out.append(cid)
    return out


def staff_ok(eng, state: dict, member: dict, rnd: int, support_after: float) -> bool:
    """Delegation reads the public threshold: while the rival still holds its GIGO, staff do not
    play a card that would lift this round's gain to the trigger (they keep it for a later round)."""
    if not enabled(eng) or rival_level(eng) < 1 or ((state.get("gigo") or {}).get("rival_left", 0) <= 0):
        return True
    if member.get("gigo_lock") == rnd:
        return True
    snapshot(eng, member, rnd)
    base = float(member["gigo_snap"]["vals"].get("support", member["support"]))
    return support_after - base < float(cfg(eng)["rival"]["rival_trigger"]) - 1e-9


def public(eng, state: Optional[dict], member: dict) -> Optional[dict]:
    if not enabled(eng):
        return None
    g = (state or {}).get("gigo") or {}
    rnd = (state or {}).get("round", 0)
    r = cfg(eng)["rival"]
    return {"rival_left": int(g.get("rival_left", 0)), "rival_trigger": float(r["rival_trigger"]),
            "round_gain": round(round_gain(member, rnd), 2), "lock": member.get("gigo_lock") == rnd,
            "skip": member.get("gigo_skip"), "curses_in_hand": sum(1 for c in (state or {}).get("hand", []) if c in CURSE_IDS),
            "timer_cut_seconds": int(cfg(eng)["ui_timer_cut_seconds"]), "rival_last": g.get("rival_last")}
