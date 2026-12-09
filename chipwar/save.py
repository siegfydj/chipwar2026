"""Save / load game state as JSON.

Only mutable state is saved; static data (tech tree, clients, events, config,
competitor definitions) is reloaded from chipwar/data on load.
"""
from __future__ import annotations

import copy
import dataclasses
import json
from dataclasses import asdict
from pathlib import Path
from typing import Union

from . import scenario
from .engine import SemiconductorEngine
from .finance import ActionError
from .models import Company, Contract, Fab, KeyFigure, Loan, Market, Modifier

VERSION = 9          # v9: R-030 world spec (v8: PR-010 fx ledger; v7: T10 executives; v6: T18 licensed technologies; v5: capped operating-experience points)
SUPPORTED = (1, 2, 3, 4, 5, 6, 7, 8, VERSION)
RIVAL_STATE = ("node", "lag_offset", "strength", "price_aggr", "history")


def _rng_to_json(state):
    version, internal, gauss = state
    return [version, list(internal), gauss]


def _rng_from_json(data):
    version, internal, gauss = data
    return (version, tuple(internal), gauss)


def to_dict(eng: SemiconductorEngine) -> dict:
    co = eng.player
    return {
        "version": VERSION,
        "company": eng.company,
        "lang": eng.lang,
        "difficulty": eng.difficulty,
        "battle": eng.battle,
        "year": eng.year,
        "quarter": eng.quarter,
        "player": asdict(co),
        "market": asdict(eng.market),
        "modifiers": [asdict(m) for m in eng.modifiers],
        "fired_events": sorted(eng.fired_events),
        "pending_event": eng.pending_event["id"] if eng.pending_event else None,
        "pending_meeting": copy.deepcopy(eng.pending_meeting),
        "allocations": copy.deepcopy(eng.allocations),
        "meeting_log": copy.deepcopy(eng.meeting_log),
        "finance_negotiation": copy.deepcopy(eng.finance_negotiation),   # optional keys: older saves lack them
        "fin_attempt_t": eng.fin_attempt_t,
        "fin_cooldown_until": eng.fin_cooldown_until,
        "fin_kind_state": copy.deepcopy(eng.fin_kind_state),
        "offers": [asdict(o) for o in eng.offers],
        "contested": copy.deepcopy(eng.contested),
        "briefing": copy.deepcopy(eng.briefing),
        "bank_briefing_enabled": bool(eng.cfg.get("bank_briefing", {}).get("enabled", False)),
        "order_duel_enabled": bool(eng.cfg.get("order_duel", {}).get("enabled", False)),
        "history": eng.history,
        "messages": eng.messages,
        "game_over": eng.game_over,
        "q_rd": eng._q_rd,
        "distress": eng._distress,
        "end_state_streaks": copy.deepcopy(eng._end_state_streaks),
        "end_state_warning": copy.deepcopy(eng.end_state_warning),
        "end_state_result": copy.deepcopy(eng.end_state_result),
        "executives": copy.deepcopy(eng.execs),   # T10; None when disabled
        "fx": copy.deepcopy(eng.fx),              # PR-010; None when disabled
        "world": eng.world.to_dict(),             # R-030; saves before v9 lack it and load as offset "none"
        "rivals": {r.id: {k: getattr(r, k) for k in RIVAL_STATE} for r in eng.rivals},
        "rng": _rng_to_json(eng.rng.getstate()),
    }


def from_dict(d: dict) -> SemiconductorEngine:
    """Restore a game, rejecting malformed save shapes before using them."""
    if not isinstance(d, dict):
        raise ActionError("save_invalid", {"reason": "expected a JSON object"})
    version = d.get("version")
    # bool is not a valid version even though bool subclasses int.
    if type(version) is not int or version not in SUPPORTED:
        raise ActionError("save_version", {"reason": f"unsupported save version {version!r}"})
    if type(d.get("year")) is not int or type(d.get("quarter")) is not int:
        raise ActionError("save_invalid", {"reason": "year and quarter must be integers"})
    player = d.get("player")
    if not isinstance(player, dict):
        raise ActionError("save_invalid", {"reason": "player must be an object"})
    cash = player.get("cash")
    if isinstance(cash, bool) or not isinstance(cash, (int, float)):
        raise ActionError("save_invalid", {"reason": "player.cash must be numeric"})
    eng = SemiconductorEngine(seed=0, lang=d.get("lang", "zh"), difficulty=d.get("difficulty", "normal"),
                              company=d.get("company", "tsmc"))
    if d.get("world") is not None:        # the saved spec replaces the default "none" world; older saves keep the default
        try:
            spec = scenario.WorldSpec.from_dict(d["world"])
            if spec.time_quarters > 0 and "rivals" not in spec.axes:     # saved before the rivals axis: rivals did not move
                spec = dataclasses.replace(spec, axes={**spec.axes, "rivals": {"frozen": True}})
            eng.set_world(spec)
        except ValueError as e:
            raise ActionError("save_invalid", {"reason": f"world: {e}"})
    eng.battle = d.get("battle", {"won": 0, "lost": {}})
    eng.year, eng.quarter = d["year"], d["quarter"]

    p = dict(d["player"])
    p["fabs"] = [Fab(**f) for f in p["fabs"]]
    p["staff"] = [KeyFigure(**k) for k in p["staff"]]
    p["contracts"] = [Contract(**c) for c in p["contracts"]]
    p["loans"] = [Loan(**l) for l in p["loans"]]
    if d["version"] == 1:        # v1: linear node ladder; rebuild researched techs from unlocked nodes
        p["company_id"] = "tsmc"
        p["researched"] = [t for t in eng.techs.order if t in eng.techs.with_closure(p["unlocked_nodes"])]
    p.setdefault("traits", eng.player.traits)       # saves before traits existed: company defaults
    p.setdefault("tech_capability_experience", {})  # v1-v4: completed-tech grants are rebuilt
    p.setdefault("licensed", {})                    # v1-v5: nothing was licensed
    eng.player = Company(**p)
    if d["version"] == 1:
        from . import techtree as tt
        for tid in eng.player.researched:
            tt.apply_effect(eng, tid, initial=True)

    eng.market = Market(**d["market"])
    eng.modifiers = [Modifier(**m) for m in d["modifiers"]]
    eng.fired_events = set(d["fired_events"])
    pid = d["pending_event"]
    eng.pending_event = next((e for e in eng.event_defs if e["id"] == pid), None) if pid else None
    if pid and eng.pending_event is None:
        raise ValueError(f"saved pending event '{pid}' no longer exists")
    eng.offers = [Contract(**o) for o in d["offers"]]
    eng.cfg["order_duel"] = dict(eng.cfg.get("order_duel", {}), enabled=bool(d.get("order_duel_enabled", False)))
    eng.cfg["bank_briefing"] = dict(eng.cfg.get("bank_briefing", {}), enabled=bool(d.get("bank_briefing_enabled", False)))
    eng.briefing = copy.deepcopy(d.get("briefing"))
    eng.contested = copy.deepcopy(d.get("contested") or [])    # R-033: optional key, older saves lack it
    # v1/v2 saves predate card negotiation: no meeting in progress, no allocations
    eng.pending_meeting = copy.deepcopy(d.get("pending_meeting"))
    eng.allocations = copy.deepcopy(d.get("allocations") or {})
    eng.meeting_log = copy.deepcopy(d.get("meeting_log") or [])
    eng.finance_negotiation = copy.deepcopy(d.get("finance_negotiation"))
    eng.fin_attempt_t = d.get("fin_attempt_t", -1)
    eng.fin_cooldown_until = d.get("fin_cooldown_until", -1)
    eng.fin_kind_state = copy.deepcopy(d.get("fin_kind_state") or {})
    eng.history = d["history"]
    eng.messages = d["messages"]
    eng.game_over = d["game_over"]
    eng._q_rd = d["q_rd"]
    eng._distress = d["distress"]
    eng._end_state_streaks = copy.deepcopy(d.get("end_state_streaks") or {
        "negative_equity": 0, "delisting": 0, "acquisition": 0
    })
    eng.end_state_warning = copy.deepcopy(d.get("end_state_warning"))
    eng.end_state_result = copy.deepcopy(d.get("end_state_result"))
    for r in eng.rivals:
        for k, v in d["rivals"].get(r.id, {}).items():
            setattr(r, k, v)
    if eng.execs is not None or d.get("executives") is not None:
        from . import executives as ex
        saved = d.get("executives")
        if saved is not None and ex.enabled(eng):
            eng.execs = copy.deepcopy(saved)
            ex.sanitize(eng)            # honour special_characters and the current roster (R-021)
        else:                           # v1-v6 save, or the switch changed: start a fresh roster for this year
            eng.execs = None
            ex.init_state(eng)
    if eng.fx is not None or d.get("fx") is not None:
        from . import fx_engine as fxe
        fxe.restore(eng, copy.deepcopy(d.get("fx")))
    eng.rng.setstate(_rng_from_json(d["rng"]))
    return eng


def save_game(eng: SemiconductorEngine, path: Union[str, Path]):
    Path(path).write_text(json.dumps(to_dict(eng), ensure_ascii=False), encoding="utf-8")


def load_game(path: Union[str, Path]) -> SemiconductorEngine:
    return from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
