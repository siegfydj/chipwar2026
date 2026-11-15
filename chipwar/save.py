"""Save / load game state as JSON.

Only mutable state is saved; static data (tech tree, clients, events, config,
competitor definitions) is reloaded from chipwar/data on load.
"""
from __future__ import annotations

import copy
import json
from dataclasses import asdict
from pathlib import Path
from typing import Union

from .engine import SemiconductorEngine
from .models import Company, Contract, Fab, KeyFigure, Loan, Market, Modifier

VERSION = 5          # v5: Phase B quarterly R&D caps and frozen project costs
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
        "offers": [asdict(o) for o in eng.offers],
        "history": eng.history,
        "messages": eng.messages,
        "game_over": eng.game_over,
        "q_rd": eng._q_rd,
        "q_rd_by_tech": copy.deepcopy(eng._q_rd_by_tech),
        "rd_cost_by_tech": copy.deepcopy(eng._rd_cost_by_tech),
        "distress": eng._distress,
        "end_state_streaks": copy.deepcopy(eng._end_state_streaks),
        "end_state_warning": copy.deepcopy(eng.end_state_warning),
        "end_state_result": copy.deepcopy(eng.end_state_result),
        "rivals": {r.id: {k: getattr(r, k) for k in RIVAL_STATE} for r in eng.rivals},
        "rng": _rng_to_json(eng.rng.getstate()),
    }


def from_dict(d: dict) -> SemiconductorEngine:
    if d.get("version") not in (1, 2, 3, 4, VERSION):
        raise ValueError(f"unsupported save version {d.get('version')}")
    eng = SemiconductorEngine(seed=0, lang=d.get("lang", "zh"), difficulty=d.get("difficulty", "normal"),
                              company=d.get("company", "tsmc"))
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
    # v1/v2 saves predate card negotiation: no meeting in progress, no allocations
    eng.pending_meeting = copy.deepcopy(d.get("pending_meeting"))
    eng.allocations = copy.deepcopy(d.get("allocations") or {})
    eng.meeting_log = copy.deepcopy(d.get("meeting_log") or [])
    eng.history = d["history"]
    eng.messages = d["messages"]
    eng.game_over = d["game_over"]
    eng._q_rd = d["q_rd"]
    eng._q_rd_by_tech = copy.deepcopy(d.get("q_rd_by_tech") or {})
    eng._rd_cost_by_tech = copy.deepcopy(d.get("rd_cost_by_tech") or {})
    eng._distress = d["distress"]
    eng._end_state_streaks = copy.deepcopy(d.get("end_state_streaks") or {
        "negative_equity": 0, "delisting": 0, "acquisition": 0
    })
    eng.end_state_warning = copy.deepcopy(d.get("end_state_warning"))
    eng.end_state_result = copy.deepcopy(d.get("end_state_result"))
    for r in eng.rivals:
        for k, v in d["rivals"].get(r.id, {}).items():
            setattr(r, k, v)
    eng.rng.setstate(_rng_from_json(d["rng"]))
    return eng


def save_game(eng: SemiconductorEngine, path: Union[str, Path]):
    Path(path).write_text(json.dumps(to_dict(eng), ensure_ascii=False), encoding="utf-8")


def load_game(path: Union[str, Path]) -> SemiconductorEngine:
    return from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
