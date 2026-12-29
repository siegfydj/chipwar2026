"""R-030 world specification: which version of history a game runs on.

A ``WorldSpec`` is generated once when a game starts, from the game seed and the chosen offset level,
and is stored whole in the save file (it is never regenerated on load, so a later rebalance of the
level table cannot change a running game). It is frozen: the mode and level are locked for the life
of the game.

Step 1 was plumbing only (``axes`` empty). Step 2 fills the ``events`` axis: when the offset is not
"none" every dated event is moved in time (see ``make_event_axis``), and the date phrases in event
texts follow the moved date (``apply_events``). Step 3a adds the ``nodes`` axis (process-node and tech years,
``make_node_axis``), which the node-bound events follow; step 3b the ``rivals`` axis; step 3c the ``directory`` axis
(the dates in the company directory, ``make_directory_axis``); step 4 the ``people`` axis (executives' tenures and
abilities, ``make_people_axis``); step 4b the ``economy`` axis (FX, demand and price noise, ``make_economy_axis``). At offset "none" the spec is the unshifted historical data, so a
game is bit-identical to one played without this module. Everything here draws from its own RNG,
never from ``eng.rng`` (see HISTORY_MODE_FX.md section 4.3 and PR-016).
"""
from __future__ import annotations

import copy
import dataclasses
import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DATA_DIR = Path(__file__).parent / "data"

MODES = ("history",)                      # "fictional" arrives with R-031
LEVELS = ("none", "small", "mid", "big")
DEFAULT_MODE = "history"
DEFAULT_LEVEL = "none"                    # engine default; the new-game screen defaults to "mid" (owner 2026-11-24)


def _level_table() -> dict:
    cfg = json.loads((DATA_DIR / "config.json").read_text(encoding="utf-8"))
    return cfg["history_offset"]


@dataclass(frozen=True)
class WorldSpec:
    mode: str
    offset: str
    seed: int
    time_quarters: int                    # largest shift of any dated item, in quarters (resolved from config at start)
    value_pct: float                      # largest relative swing of any value (FX, market, ability)
    axes: Dict[str, dict] = field(default_factory=dict)   # filled by later R-030 steps; empty at offset "none"

    def to_dict(self) -> dict:
        return {"mode": self.mode, "offset": self.offset, "seed": self.seed,
                "time_quarters": self.time_quarters, "value_pct": self.value_pct,
                "axes": copy.deepcopy(self.axes)}

    @classmethod
    def from_dict(cls, d: object) -> "WorldSpec":
        """Rebuild a spec from a save. Raises ValueError for any malformed or inconsistent shape."""
        if not isinstance(d, dict):
            raise ValueError("world must be an object")
        mode, offset = d.get("mode"), d.get("offset")
        if mode not in MODES:
            raise ValueError(f"unknown world mode {mode!r}")
        if offset not in LEVELS:
            raise ValueError(f"unknown offset level {offset!r}")
        seed, tq, vp, axes = d.get("seed"), d.get("time_quarters"), d.get("value_pct"), d.get("axes")
        if type(seed) is not int:
            raise ValueError("world.seed must be an integer")
        if type(tq) is not int or tq < 0:
            raise ValueError("world.time_quarters must be a non-negative integer")
        if isinstance(vp, bool) or not isinstance(vp, (int, float)) or vp < 0:
            raise ValueError("world.value_pct must be a non-negative number")
        if not isinstance(axes, dict):
            raise ValueError("world.axes must be an object")
        if offset == "none" and (tq != 0 or vp != 0 or axes):
            raise ValueError("offset 'none' cannot carry shifts")
        if "events" in axes:
            _check_event_axis(axes["events"])
        if "nodes" in axes:
            _check_node_axis(axes["nodes"])
        if "rivals" in axes:
            _check_rival_axis(axes["rivals"], tq)
        if "directory" in axes:
            _check_directory_axis(axes["directory"])
        if "people" in axes:
            _check_people_axis(axes["people"])
        if "economy" in axes:
            _check_economy_axis(axes["economy"], float(vp))
        return cls(mode=mode, offset=offset, seed=seed, time_quarters=tq, value_pct=float(vp),
                   axes=copy.deepcopy(axes))


def make_world(seed: Optional[int] = None, offset: str = DEFAULT_LEVEL, mode: str = DEFAULT_MODE) -> WorldSpec:
    """Create the spec for a new game. Never draws from the engine RNG."""
    if mode not in MODES:
        raise ValueError(f"unknown world mode '{mode}'")
    if offset not in LEVELS:
        raise ValueError(f"unknown offset level '{offset}'")
    if seed is None:
        seed = random.SystemRandom().randrange(2 ** 31)
    lv = _level_table()[offset]
    return WorldSpec(mode=mode, offset=offset, seed=int(seed),
                     time_quarters=int(lv["time_quarters"]), value_pct=float(lv["value_pct"]), axes={})


def axis_rng(world: WorldSpec, axis: str) -> random.Random:
    """An RNG private to one axis of one world: same seed and axis always give the same stream, and
    axes do not disturb each other or the engine RNG."""
    return random.Random(f"world:{world.seed}:{axis}")


# ---------------------------------------------------------------------------------------------------
# Events axis (R-030 step 2)
#
# The axis is generated once, when the game starts and the company is known, and saved whole:
#   axes["events"] = {"fixed":  {event id: [year, quarter]},        # dated events, moved
#                     "window": {event id: [t_min, t_max]}}         # year-window events, moved (quarter indexes)
# Quarter index t = (year - base_year) * 4 + quarter - 1, the same as ``eng.t``.
#
# Rules (PR-016 and its appendix, owner-approved 2026-11-24):
#   * the amount is an integer number of quarters in [-time_quarters, +time_quarters], one independent
#     draw per event from its own RNG ``world:<seed>:events:<id>`` (so adding a company or an event never
#     changes the draw of another event);
#   * only events this company can see are scheduled; events dated before the company starts are history
#     and stay where they are (they never fire); an event in the opening quarter does not move;
#   * every moved time stays inside [company start, game end];
#   * two dated events never share a quarter: the later one is deferred to the next free quarter
#     (nothing is dropped);
#   * the "order" pairs of data/event_links.json keep their order; when a draw breaks one, the event that is
#     not pinned is moved;
#   * events bound to a tech node (node_bound) are pinned until step 3 moves the nodes.
# ---------------------------------------------------------------------------------------------------

LINKS_FILE = "event_links.json"
DATE_TOKEN = "{date}"
_TEXT_FIELDS = ("title", "text")
_QUARTER_ZH = "一二三四"


def load_event_links() -> dict:
    return json.loads((DATA_DIR / LINKS_FILE).read_text(encoding="utf-8"))


def _applies(e: dict, company: str) -> bool:
    if e.get("only_company") and e["only_company"] != company:
        return False
    return company not in e.get("exclude_company", [])


def _span(u: float, lo: int, hi: int) -> int:
    """Map a uniform u in [0, 1) onto the integers lo..hi."""
    return lo + min(int(u * (hi - lo + 1)), hi - lo)


def _event_unit(world: WorldSpec, event_id: str) -> float:
    return random.Random(f"world:{world.seed}:events:{event_id}").random()


def _toposort(nodes: List[str], edges: List[Tuple[str, str]]) -> List[str]:
    """Kahn's algorithm, ties by input order; raises ValueError on a cycle."""
    indeg = {n: 0 for n in nodes}
    out: Dict[str, List[str]] = {n: [] for n in nodes}
    for a, b in edges:
        out[a].append(b)
        indeg[b] += 1
    ready = [n for n in nodes if indeg[n] == 0]
    order: List[str] = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for m in out[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                ready.append(m)
    if len(order) != len(nodes):
        raise ValueError("event order pairs contain a cycle")
    return order


def bound_delta(binding: dict, node_shift: Dict[str, int], rival_shift: Optional[Dict[str, int]] = None) -> int:
    """How far a node-bound event moves: the (rounded) mean shift of the nodes it is bound to, plus the
    individual shift of the rival it is tied to (``"rival"``: the event tells that rival's timeline)."""
    nodes = binding["nodes"]
    delta = round(sum(node_shift.get(n, 0) for n in nodes) / len(nodes))
    if binding.get("rival"):
        delta += (rival_shift or {}).get(binding["rival"], 0)
    return delta


def schedule_events(world: WorldSpec, events: List[dict], links: dict, company: str, start_year: int,
                    base_year: int, end_year: int, node_shift: Optional[Dict[str, int]] = None,
                    rival_shift: Optional[Dict[str, int]] = None,
                    ) -> Tuple[Dict[str, int], Dict[str, Tuple[int, int]], int]:
    """The moved quarter of every dated event and the moved window of every year-window event.

    Returns (fixed, window, fallbacks): ``fixed`` maps event id -> quarter index, ``window`` maps id ->
    (t_min, t_max), ``fallbacks`` counts events that could not be placed by the rules and were put on the
    nearest free quarter instead (a test keeps this at 0 for every seed, level and company).

    ``node_shift`` ({node: quarters}, from the nodes axis) moves each node-bound event with its node(s), and
    ``rival_shift`` ({rival id: quarters}, from the rivals axis) adds the individual shift of the rival a
    bound event is tied to (the GF 7nm events); the total stays within the level. The opening event never moves. Pinned events are placed first (in time order, keeping the order pairs and
    never sharing a quarter), then the free ones are drawn and placed around them.
    """
    node_shift = node_shift or {}
    T = world.time_quarters
    # free (not node-bound) dated and window events move at most history_offset.event_time_quarters[level]
    # (default and upper limit: the level's time_quarters); node-bound events still follow their nodes within T
    TE = min(T, int((_level_table().get("event_time_quarters") or {}).get(world.offset, T)))
    t_start = (start_year - base_year) * 4
    t_end = (end_year - base_year) * 4 + 3
    bound = links.get("node_bound", {})

    t0: Dict[str, int] = {}                     # original quarter of each dated event this company can see
    win0: Dict[str, Tuple[int, int]] = {}
    for e in events:
        if not _applies(e, company):
            continue
        tr = e.get("trigger", {})
        if "year" in tr:
            t = (tr["year"] - base_year) * 4 + tr["quarter"] - 1
            if t >= t_start:                    # earlier ones are history from this company's point of view
                t0[e["id"]] = t
        elif "year_min" in tr or "year_max" in tr:
            win0[e["id"]] = ((tr.get("year_min", base_year) - base_year) * 4,
                             (tr.get("year_max", end_year) - base_year) * 4 + 3)

    # The opening stretch (history_offset.opening_quarters, from the company's first quarter) keeps its real
    # dates: an event there (TSMC's 1988 Intel audit, SMIC's 2000 dot-com peak) moved by up to the level lands
    # before the company can answer it or after the moment it was about, which only adds failures.
    G = max(1, int(_level_table().get("opening_quarters", 1)))
    opening = {i for i, t in t0.items() if t - t_start < G and (t == t_start or i not in bound)}
    pinned = opening | {i for i in t0 if i in bound}                         # opening events, node-bound events
    want = {i: (t0[i] if i in opening else min(max(t0[i] + max(-T, min(T, bound_delta(bound[i], node_shift, rival_shift))), t_start), t_end))
            for i in pinned}                                                 # where each pinned event would like to be
    pairs = [(a, b) for a, b in links.get("order", []) if a in t0 and (b in t0 or b in win0)]
    fx_pairs = [(a, b) for a, b in pairs if b in t0]
    preds: Dict[str, List[str]] = {i: [] for i in list(t0) + list(win0)}
    succs: Dict[str, List[str]] = {i: [] for i in t0}
    for a, b in pairs:
        preds[b].append(a)
        succs[a].append(b)

    topo = _toposort(list(t0), fx_pairs)
    for i in topo:                              # a pinned event never asks for a quarter before a pinned predecessor
        if i in pinned:                         # (a node-bound event moved ahead of an opening event it must follow)
            want[i] = max([want[i]] + [want[p] + 1 for p in preds[i] if p in pinned])
    placed: Dict[str, int] = {}
    occupied: set = set()
    fallbacks = 0
    for i in sorted(pinned, key=lambda k: (want[k], t0[k], k)):        # pinned events first, in time order
        lb = max([want[i]] + [placed[p] + 1 for p in preds[i] if p in placed])
        slot = next((t for t in range(lb, t_end + 1) if t not in occupied), None)
        if slot is None:                        # never expected: no room after it, take the nearest free quarter
            fallbacks += 1
            slot = min((t for t in range(t_start, t_end + 1) if t not in occupied), key=lambda t: (abs(t - want[i]), -t))
        placed[i] = slot
        occupied.add(slot)

    early: Dict[str, int] = {}
    for i in topo:                              # earliest allowed quarter
        early[i] = placed[i] if i in pinned else max([t_start] + [early[p] + 1 for p in preds[i] if p in early])
    late: Dict[str, int] = {}
    for i in reversed(topo):                    # latest allowed quarter
        late[i] = placed[i] if i in pinned else min([t_end] + [late[s] - 1 for s in succs[i] if s in late])

    raw: Dict[str, int] = {}
    for i in t0:
        if i in pinned:
            continue
        lo, hi = max(-TE, t_start - t0[i]), min(TE, t_end - t0[i])
        raw[i] = t0[i] + _span(_event_unit(world, i), lo, hi)

    waiting = [i for i in topo if i not in pinned]
    while waiting:                              # predecessors first; otherwise earliest raw time first
        ready = [i for i in waiting if all(p in placed for p in preds[i] if p in t0)]
        i = min(ready, key=lambda k: (raw[k], t0[k], k))
        waiting.remove(i)
        lb = max([early[i]] + [placed[p] + 1 for p in preds[i] if p in placed])
        ub = late[i]
        slot: Optional[int] = None
        if lb <= ub:
            # the draw already respects the level's limit; a deferral stays inside it too (later first, then earlier)
            target = min(max(raw[i], lb), ub)
            for lo, hi in ((max(lb, t0[i] - TE), min(ub, t0[i] + TE)), (lb, ub)):
                slot = (next((t for t in range(target, hi + 1) if t not in occupied), None)
                        or next((t for t in range(target - 1, lo - 1, -1) if t not in occupied), None))
                if slot is not None:
                    break
        if slot is None:                        # last resort, never expected: nearest free quarter to the original
            fallbacks += 1
            slot = min((t for t in range(t_start, t_end + 1) if t not in occupied),
                       key=lambda t: (abs(t - t0[i]), -t))
        placed[i] = slot
        occupied.add(slot)

    windows: Dict[str, Tuple[int, int]] = {}
    for i, (lo0, hi0) in win0.items():
        d = _span(_event_unit(world, i), -TE, TE)
        lo, hi = max(lo0 + d, t_start), min(hi0 + d, t_end)
        push = max([0] + [placed[p] + 1 - lo for p in preds[i] if p in placed])
        lo, hi = lo + push, min(hi + push, t_end)
        if lo > hi:                             # squeezed out of the game: keep the original window, clipped
            lo, hi = max(lo0, t_start), min(hi0, t_end)
        if lo <= hi:
            windows[i] = (lo, hi)
    return placed, windows, fallbacks


def make_event_axis(world: WorldSpec, events: List[dict], links: dict, company: str, start_year: int,
                    base_year: int, end_year: int, node_shift: Optional[Dict[str, int]] = None,
                    rival_shift: Optional[Dict[str, int]] = None) -> dict:
    """The saved form of ``schedule_events`` (empty at offset "none")."""
    if world.time_quarters <= 0:
        return {}
    placed, windows, _ = schedule_events(world, events, links, company, start_year, base_year, end_year,
                                         node_shift, rival_shift)
    return {"fixed": {i: [base_year + t // 4, t % 4 + 1] for i, t in sorted(placed.items())},
            "window": {i: [lo, hi] for i, (lo, hi) in sorted(windows.items())}}


def with_events(world: WorldSpec, events: List[dict], links: dict, company: str, start_year: int,
                base_year: int, end_year: int) -> WorldSpec:
    """The world with its events axis filled in (the same object at offset "none"). Needs the nodes and rivals
    axes first when the events are node-bound."""
    if world.time_quarters <= 0:
        return world
    node_shift = (world.axes.get("nodes") or {}).get("node", {})
    rival_shift = (world.axes.get("rivals") or {}).get("offset", {})
    axis = make_event_axis(world, events, links, company, start_year, base_year, end_year, node_shift, rival_shift)
    return dataclasses.replace(world, axes={**world.axes, "events": axis})


def _check_event_axis(axis: object) -> None:
    """Shape check for a saved events axis; ValueError when malformed."""
    if not isinstance(axis, dict) or set(axis) - {"fixed", "window"}:
        raise ValueError("world.axes.events must be an object with 'fixed' and 'window'")
    for key, n in (("fixed", 2), ("window", 2)):
        part = axis.get(key, {})
        if not isinstance(part, dict):
            raise ValueError(f"world.axes.events.{key} must be an object")
        for eid, v in part.items():
            if (not isinstance(eid, str) or not isinstance(v, list) or len(v) != n
                    or any(type(x) is not int for x in v)):
                raise ValueError(f"world.axes.events.{key}.{eid}: expected {n} integers")
            if key == "fixed" and not 1 <= v[1] <= 4:
                raise ValueError(f"world.axes.events.fixed.{eid}: quarter must be 1..4")
            if key == "window" and v[0] > v[1]:
                raise ValueError(f"world.axes.events.window.{eid}: t_min is after t_max")


def _date_label(lang: str, year: int, quarter: int) -> str:
    if lang == "zh":
        return f"{year}年第{_QUARTER_ZH[quarter - 1]}季"
    return f"Q{quarter} {year}"


def _window_label(lang: str, y1: int, y2: int) -> str:
    if lang == "zh":
        return f"{y1}年間" if y1 == y2 else f"{y1}至{y2}年間"
    return str(y1) if y1 == y2 else f"{y1}-{y2}"


def apply_events(defs: List[dict], world: WorldSpec, lang: str, base_year: int = 1987) -> List[dict]:
    """Event definitions with the world's moved dates and with every ``{date}`` token in a title or text
    replaced: by the moved date when the event is in the world's events axis, otherwise by the event's own
    ``date_text`` (the original wording, so offset "none" reads exactly as before)."""
    axis = world.axes.get("events") or {}
    fixed, window = axis.get("fixed", {}), axis.get("window", {})
    out = []
    for e in defs:
        eid = e["id"]
        label: Optional[str] = None
        if eid in fixed:
            e = copy.deepcopy(e)
            y, q = fixed[eid]
            e["trigger"]["year"], e["trigger"]["quarter"] = y, q
            label = _date_label(lang, y, q)
        elif eid in window:
            e = copy.deepcopy(e)
            lo, hi = window[eid]
            tr = e["trigger"]
            tr["t_min"], tr["t_max"] = lo, hi
            tr["year_min"], tr["year_max"] = base_year + lo // 4, base_year + hi // 4
            label = _window_label(lang, tr["year_min"], tr["year_max"])
        if any(DATE_TOKEN in e.get(f, "") for f in _TEXT_FIELDS):
            e = copy.copy(e)
            for f in _TEXT_FIELDS:
                if DATE_TOKEN in e.get(f, ""):
                    e[f] = e[f].replace(DATE_TOKEN, label if label is not None else e.get("date_text", {}).get(f, ""))
        out.append(e)
    return out


# ---------------------------------------------------------------------------------------------------
# Nodes axis (R-030 step 3a): process-node and tech years
#
#   axes["nodes"] = {"node": {node name: quarters}, "tech": {tech id: quarters}}     (only the ones that moved)
#
# Each process node moves by a whole number of quarters in [-time_quarters, +time_quarters], one independent
# draw per node from its own RNG ``world:<seed>:nodes:<name>``; the nodes stay in their historical order and at
# least ``node_min_gap_quarters`` apart (a node's draw is limited to within the slack between it and the previous
# node, on both sides, so it can neither overtake the previous node nor drift one way along the ladder).
# Nodes that already exist when the company starts are history and do not move; no node leaves the game
# window. An enabler tech (litho, packaging, ...) moves with the node it is anchored to (the first node that
# needs it, as ``TechTree.anchor`` already defines for R&D cost), clipped into the game window.
# The player's tech years, market sizing, product ages and the node-bound events all read the moved years;
# the rivals' own timelines follow in step 3b.
# ---------------------------------------------------------------------------------------------------


def make_node_axis(world: WorldSpec, node_years: Dict[str, int], tech_years: Dict[str, int],
                   tech_anchor: Dict[str, str], start_year: int, base_year: int, end_year: int,
                   min_gap: Optional[int] = None) -> dict:
    """``node_years`` is {node: original year} in the nodes' historical order; ``tech_years`` and
    ``tech_anchor`` cover every tech in the tree (nodes included)."""
    T = world.time_quarters
    if T <= 0:
        return {}
    table = _level_table()
    # process nodes move at most history_offset.node_time_quarters[level] (default and upper limit: time_quarters)
    T = min(T, int((table.get("node_time_quarters") or {}).get(world.offset, T)))
    gap_min = table.get("node_min_gap_quarters", 2) if min_gap is None else min_gap
    t_start, t_end = (start_year - base_year) * 4, (end_year - base_year) * 4 + 3

    node: Dict[str, int] = {}
    prev_year, prev_shift = None, 0
    for name, year in node_years.items():
        tau = (year - base_year) * 4
        if tau <= t_start:                      # exists when the company starts: history
            shift = 0
        else:
            lo = max(-T, t_start - tau)
            hi = min(T, t_end - tau)
            if prev_year is not None:           # stay in order and apart, and (to keep the mean at zero) no more
                room = (year - prev_year) * 4 - gap_min          # than that closer or farther than before
                lo, hi = max(lo, prev_shift - room), min(hi, prev_shift + room)
            lo = min(lo, hi)
            shift = _span(random.Random(f"world:{world.seed}:nodes:{name}").random(), lo, hi)
        node[name] = shift
        prev_year, prev_shift = year, shift

    tech: Dict[str, int] = {}
    for tid, year in tech_years.items():
        if tid in node:
            continue
        tau = (year - base_year) * 4
        if tau <= t_start:
            continue
        lo, hi = max(-T, t_start - tau), min(T, t_end - tau)
        tech[tid] = min(max(node.get(tech_anchor.get(tid, ""), 0), lo), hi)
    return {"node": {k: v for k, v in node.items() if v}, "tech": {k: v for k, v in sorted(tech.items()) if v}}


def with_nodes(world: WorldSpec, node_years: Dict[str, int], tech_years: Dict[str, int],
               tech_anchor: Dict[str, str], start_year: int, base_year: int, end_year: int) -> WorldSpec:
    """The world with its nodes axis filled in (the same object at offset "none")."""
    if world.time_quarters <= 0:
        return world
    axis = make_node_axis(world, node_years, tech_years, tech_anchor, start_year, base_year, end_year)
    return dataclasses.replace(world, axes={**world.axes, "nodes": axis})


def _check_node_axis(axis: object) -> None:
    """Shape check for a saved nodes axis; ValueError when malformed."""
    if not isinstance(axis, dict) or set(axis) - {"node", "tech"}:
        raise ValueError("world.axes.nodes must be an object with 'node' and 'tech'")
    for key in ("node", "tech"):
        part = axis.get(key, {})
        if not isinstance(part, dict):
            raise ValueError(f"world.axes.nodes.{key} must be an object")
        for name, v in part.items():
            if not isinstance(name, str) or type(v) is not int:
                raise ValueError(f"world.axes.nodes.{key}.{name}: expected an integer number of quarters")


def moved_year(year: int, quarters: int):
    """A year moved by whole quarters: an int when it lands on a whole year, otherwise a quarter fraction."""
    y = year + quarters / 4
    return int(y) if y == int(y) else y


def apply_node_years(world: WorldSpec, node_objs: dict, node_year0: Dict[str, int],
                     tech_defs: dict, tech_year0: Dict[str, int]) -> None:
    """Set the moved years on the engine's own copies of the nodes and techs (their originals stay in
    ``node_year0`` / ``tech_year0``, so this can be applied again after loading a save)."""
    axis = world.axes.get("nodes") or {}
    node, tech = axis.get("node", {}), axis.get("tech", {})
    for name, obj in node_objs.items():
        obj.year = moved_year(node_year0[name], node.get(name, 0))
    for tid, d in tech_defs.items():
        shift = node.get(tid, 0) if d.get("kind") == "node" else tech.get(tid, 0)
        d["year"] = moved_year(tech_year0[tid], shift)


# ---------------------------------------------------------------------------------------------------
# Rivals axis (R-030 step 3b)
#
#   axes["rivals"] = {"offset": {rival id: quarters},   # one extra shift for the rival's whole timeline
#                     "enter":  {rival id: quarters},   # market entry
#                     "exit":   {rival id: quarters}}   # market exit
# (non-zero values only). A rival reaches a node at its original year + the node's shared shift (nodes axis, so the
# player and every rival move together) + its own small ``offset`` (config rival_extra_quarters), the total never
# beyond the level and the rival's nodes never out of order. Entry and exit are drawn on their own, each within the
# level, for rivals that enter / leave after the company starts; a moved rival stays in the market at least
# rival_min_presence_quarters. One RNG per rival and item (``world:<seed>:rivals:<id>:<item>``), drawn for every rival in
# the data whatever company is played, so a GF-bound event moves the same way for everyone who sees it.
# ---------------------------------------------------------------------------------------------------

def make_rival_axis(world: WorldSpec, rivals: List[dict], start_year: int, base_year: int, end_year: int) -> dict:
    """``rivals`` is the competitors.json list ({id, enter_year, exit_year?, timeline})."""
    T = world.time_quarters
    if T <= 0:
        return {}
    table = _level_table()
    extra = table["rival_extra_quarters"][world.offset]
    stay = table.get("rival_min_presence_quarters", 4)
    t_start, t_end = (start_year - base_year) * 4, (end_year - base_year) * 4 + 3

    def draw(rid: str, item: str, lo: int, hi: int) -> int:
        return _span(random.Random(f"world:{world.seed}:rivals:{rid}:{item}").random(), min(lo, hi), hi)

    offset: Dict[str, int] = {}
    enter: Dict[str, int] = {}
    leave: Dict[str, int] = {}
    for r in rivals:
        rid = r["id"]
        offset[rid] = draw(rid, "offset", -extra, extra)
        e0 = (r["enter_year"] - base_year) * 4
        e1 = e0
        # The exit can move only when it falls inside the game (after its first quarter, by its first quarter past the
        # end). Entry and exit are bounded together so the rival stays at least ``need`` quarters: the minimum presence,
        # or its historical presence when that is shorter, so a short-lived rival is never stretched past its data.
        x0 = None if r.get("exit_year") is None else (r["exit_year"] + 1 - base_year) * 4   # first quarter without it
        movable_exit = x0 is not None and t_start + 1 < x0 <= t_end + 1
        need = stay if x0 is None else max(0, min(stay, x0 - e0))
        if e0 > t_start:                                # enters after the company starts: it can move
            hi = min(T, t_end - e0)
            if movable_exit:                            # leave room for the latest possible exit to keep ``need``
                hi = min(hi, x0 + min(T, t_end + 1 - x0) - need - e0)
            enter[rid] = draw(rid, "enter", max(-T, t_start + 1 - e0), hi)
            e1 = e0 + enter[rid]
        if movable_exit:
            lo = max(-T, t_start + 1 - x0, e1 + need - x0)
            leave[rid] = draw(rid, "exit", lo, min(T, t_end + 1 - x0))
    return {"offset": {k: v for k, v in offset.items() if v}, "enter": {k: v for k, v in enter.items() if v},
            "exit": {k: v for k, v in leave.items() if v}}


def with_rivals(world: WorldSpec, rivals: List[dict], start_year: int, base_year: int, end_year: int) -> WorldSpec:
    """The world with its rivals axis filled in (the same object at offset "none")."""
    if world.time_quarters <= 0:
        return world
    return dataclasses.replace(world, axes={**world.axes, "rivals": make_rival_axis(world, rivals, start_year,
                                                                                      base_year, end_year)})


RIVAL_SHIFT_CAP = 200          # quarters (50 years): larger than the whole game, so never a real shift


def _check_rival_axis(axis: object, time_quarters: Optional[int] = None) -> None:
    """Check a saved rivals axis; ValueError when malformed. Every shift must also stay within the save's own level
    (``time_quarters``, saved with the world): the draw never exceeds it, so a save from any earlier balance passes,
    while a hand-edited one cannot move a rival further than its level allows."""
    if not isinstance(axis, dict) or set(axis) - {"offset", "enter", "exit", "frozen"}:
        raise ValueError("world.axes.rivals must be an object with 'offset', 'enter' and 'exit'")
    if "frozen" in axis and axis["frozen"] is not True:
        raise ValueError("world.axes.rivals.frozen can only be true")
    for key in ("offset", "enter", "exit"):
        part = axis.get(key, {})
        if not isinstance(part, dict):
            raise ValueError(f"world.axes.rivals.{key} must be an object")
        for rid, v in part.items():
            if not isinstance(rid, str) or type(v) is not int:
                raise ValueError(f"world.axes.rivals.{key}.{rid}: expected an integer number of quarters")
            if abs(v) > RIVAL_SHIFT_CAP:      # far beyond any game span; also keeps the arithmetic finite
                raise ValueError(f"world.axes.rivals.{key}.{rid}: {v} quarters is out of range")
            if time_quarters is not None and abs(v) > time_quarters:
                raise ValueError(f"world.axes.rivals.{key}.{rid}: {v} quarters is beyond the level's "
                                 f"{time_quarters}")


def check_rival_axis_against(axis: dict, rivals: List[dict], start_year: int, base_year: int, end_year: int) -> None:
    """The checks that need the competitors data (save load, after the shape check): every id is a known rival; an
    ``enter`` shift only for a rival that enters after the company starts, an ``exit`` shift only for one that leaves
    inside the game (the only ones the draw ever moves). The resulting dates must remain in the draw's
    game window, and the moved rival still enters before it leaves."""
    rows = {r["id"]: r for r in rivals}
    unknown = sorted({rid for key in ("offset", "enter", "exit") for rid in axis.get(key, {})} - set(rows))
    if unknown:
        raise ValueError(f"world.axes.rivals names unknown rivals: {unknown}")
    t_start, t_end = (start_year - base_year) * 4, (end_year - base_year) * 4 + 3
    enter, leave = axis.get("enter", {}), axis.get("exit", {})
    for rid in set(enter) | set(leave):
        r = rows[rid]
        e0 = (r["enter_year"] - base_year) * 4
        x0 = None if r.get("exit_year") is None else (r["exit_year"] + 1 - base_year) * 4
        if rid in enter and e0 <= t_start:
            raise ValueError(f"world.axes.rivals.enter.{rid}: this rival is already in the market at the start")
        if rid in leave and not (x0 is not None and t_start + 1 < x0 <= t_end + 1):
            raise ValueError(f"world.axes.rivals.exit.{rid}: this rival does not leave inside the game")
        e1 = e0 + enter.get(rid, 0)
        x1 = None if x0 is None else x0 + leave.get(rid, 0)
        if rid in enter and not (t_start < e1 <= t_end):
            raise ValueError(f"world.axes.rivals.enter.{rid}: moved entry is outside the game window")
        if rid in leave and not (x1 is not None and t_start < x1 <= t_end + 1):
            raise ValueError(f"world.axes.rivals.exit.{rid}: moved exit is outside the game window")
        if x1 is not None and e1 >= x1:
            raise ValueError(f"world.axes.rivals.{rid}: it would leave before it enters")


def apply_rival_years(world: WorldSpec, rivals: list, rival0: Dict[str, dict], start_year: int, base_year: int,
                      end_year: int) -> None:
    """Set the moved timeline, entry and exit on the engine's rivals from their originals in ``rival0``
    ({id: {enter_year, exit_year, timeline}}), so it can be applied again after loading a save. The tsmc rival
    (not in ``rival0``) follows the engine's node years instead."""
    axis = world.axes.get("rivals") or {}
    if axis.get("frozen"):                      # a save made before the rivals axis existed: rivals stay as they were
        for r in rivals:
            orig = rival0.get(r.id)
            if orig is not None:
                r.enter_year, r.exit_year, r.timeline = orig["enter_year"], orig["exit_year"], dict(orig["timeline"])
        return
    node = (world.axes.get("nodes") or {}).get("node", {})
    off, enter, leave = axis.get("offset", {}), axis.get("enter", {}), axis.get("exit", {})
    T = world.time_quarters
    t_start, t_end = (start_year - base_year) * 4, (end_year - base_year) * 4 + 3
    gap = _level_table().get("node_min_gap_quarters", 2)
    for r in rivals:
        orig = rival0.get(r.id)
        if orig is None:
            continue
        r.enter_year = moved_year(orig["enter_year"], enter.get(r.id, 0))
        r.exit_year = orig["exit_year"] if r.id not in leave else moved_year(orig["exit_year"], leave[r.id])
        timeline: Dict[str, float] = {}
        prev = None
        for name, year in orig["timeline"].items():
            tau0 = (year - base_year) * 4
            tau = tau0
            if T > 0 and tau0 > t_start:            # reached after the company starts: shared shift + its own
                shift = max(-T, min(T, node.get(name, 0) + off.get(r.id, 0)))
                tau = max(t_start + 1, min(t_end, tau0 + shift))
            if prev is not None and T > 0 and tau0 > t_start and tau < prev + gap:
                # a moved node stays node_min_gap_quarters after the rival's previous node, like the player's nodes
                # (owner ruling 2026-11-25, review F4); only the game's last quarter can still hold two nodes
                tau = max(prev, min(t_end, prev + gap))
            prev = tau
            timeline[name] = year if tau == tau0 else moved_year(year, tau - tau0)
        r.timeline = timeline


# ---------------------------------------------------------------------------------------------------
# Directory axis (R-030 step 3c): the dates in the company directory (data/directory.json) follow the offset
#
#   axes["directory"] = {company id: {"YYYY": years}}      # only non-zero moves are stored
#
# The directory has years only (no quarters). Every distinct year of one directory company is one dated item:
# its active years, customer-since and foundry-since years, milestone years, best-node years and the years written
# in its texts all share that year's move, so "1995 年轉型純晶圓代工" and "代工起始 1995" stay the same year.
# Rules (HISTORY_MODE_FX 4.1a, owner 2026-11-24: directory milestones follow the offset and the rivals and nodes):
#   * one draw per (company, year) from its own RNG ``world:<seed>:directory:<company>:<year>``: a quarter inside
#     the year q0 in 0..3 and a shift s in [-time_quarters, +time_quarters]; the year moves by floor((q0 + s) / 4);
#   * a best-node year of a game rival follows that rival's moved timeline (the rivals axis), so the directory says
#     what the game plays;
#   * years up to the player's start year are history and do not move; a moved year stays in
#     [start year, end year], and the years of one company keep their order (a later year never lands before an
#     earlier one).
# ---------------------------------------------------------------------------------------------------

DIRECTORY_FILE = "directory.json"
_YEAR_RE = re.compile(r"(?<![0-9])(19[5-9][0-9]|20[0-3][0-9])(?![0-9])")
_DIRECTORY_SHIFT_CAP = 50        # years; any stored move beyond this is a corrupt save


def load_directory() -> List[dict]:
    return json.loads((DATA_DIR / DIRECTORY_FILE).read_text(encoding="utf-8"))


def _directory_years(entry: dict) -> List[int]:
    """Every year that appears in one directory entry (numbers and the years written in its texts)."""
    years: List[int] = []

    def num(v):
        if isinstance(v, int) and not isinstance(v, bool):
            years.append(v)

    def text(v):
        if isinstance(v, str):
            years.extend(int(m) for m in _YEAR_RE.findall(v))

    for y in entry.get("active") or []:
        num(y)
    text(entry.get("relationship_notes_zh"))
    cu, rv = entry.get("as_customer") or {}, entry.get("as_rival") or {}
    num(cu.get("since"))
    for m in cu.get("milestones") or []:
        num(m.get("year"))
        text(m.get("text_zh"))
    num(rv.get("foundry_since"))
    text(rv.get("notes_zh"))
    for item in rv.get("best_node_history") or []:
        if isinstance(item, list) and item:
            num(item[0])
    return sorted(set(years))


def make_directory_axis(world: WorldSpec, directory: List[dict], start_year: int, end_year: int,
                        pins: Optional[Dict[str, Dict[int, int]]] = None) -> Dict[str, Dict[str, int]]:
    """Draw the directory moves. ``pins`` = {company: {year: years}} fixes the move of some years (the best-node
    years of game rivals, from the rivals axis); the others are drawn."""
    T = world.time_quarters
    if T <= 0:
        return {}
    pins = pins or {}
    out: Dict[str, Dict[str, int]] = {}
    for entry in directory:
        cid = entry["id"]
        moves: Dict[str, int] = {}
        years = _directory_years(entry)
        movable = [y for y in years if start_year < y <= end_year]
        fixed = {y: max(start_year, min(end_year, y + pins[cid][y])) for y in movable if y in pins.get(cid, {})}
        prev = None
        for y in years:
            if y not in movable:
                moved = y
            elif y in fixed:
                moved = fixed[y]
            else:
                rng = random.Random(f"world:{world.seed}:directory:{cid}:{y}")
                q0, s = rng.randrange(4), rng.randint(-T, T)
                moved = max(start_year, min(end_year, y + (q0 + s) // 4))
                later = [m for k, m in fixed.items() if k > y]
                if later:                          # never pass a later year that follows a rival
                    moved = min(moved, min(later))
            if prev is not None and moved < prev:
                moved = prev                       # keep the company's years in order
            prev = moved
            if moved != y:
                moves[str(y)] = moved - y
        if moves:
            out[cid] = moves
    return out


def directory_pins(rivals: list, rival0: Dict[str, dict], directory: List[dict]) -> Dict[str, Dict[int, int]]:
    """Years moves of the game rivals' best-node years: the rival's moved timeline year minus the original one."""
    moved = {r.id: r.timeline for r in rivals if r.id in rival0}
    pins: Dict[str, Dict[int, int]] = {}
    for entry in directory:
        cid = entry["id"]
        if cid not in moved:
            continue
        orig = rival0[cid]["timeline"]
        for item in (entry.get("as_rival") or {}).get("best_node_history") or []:
            if not (isinstance(item, list) and len(item) == 2):
                continue
            y, node = item
            if orig.get(node) == y and node in moved[cid]:
                pins.setdefault(cid, {}).setdefault(y, int(moved[cid][node]) - int(orig[node]))
    return pins


def with_directory(world: WorldSpec, directory: List[dict], start_year: int, end_year: int,
                   pins: Optional[Dict[str, Dict[int, int]]] = None) -> WorldSpec:
    if world.time_quarters <= 0:
        return world
    axes = dict(world.axes)
    axes["directory"] = make_directory_axis(world, directory, start_year, end_year, pins)
    return dataclasses.replace(world, axes=axes)


def _check_directory_axis(axis: object) -> None:
    if not isinstance(axis, dict):
        raise ValueError("world.axes.directory must be an object")
    for cid, moves in axis.items():
        if not isinstance(cid, str) or not isinstance(moves, dict):
            raise ValueError("world.axes.directory must map company ids to objects")
        for y, d in moves.items():
            if not (isinstance(y, str) and _YEAR_RE.fullmatch(y)):
                raise ValueError(f"world.axes.directory.{cid}: bad year {y!r}")
            if type(d) is not int or d == 0 or abs(d) > _DIRECTORY_SHIFT_CAP:
                raise ValueError(f"world.axes.directory.{cid}.{y}: bad move {d!r}")


def apply_directory(directory: List[dict], world: WorldSpec) -> List[dict]:
    """The directory with this game's dates: a deep copy with every moved year replaced (numbers and texts).
    With no directory axis (offset "none") the data is returned unchanged."""
    axis = world.axes.get("directory") or {}
    if not axis:
        return directory
    out = copy.deepcopy(directory)
    for entry in out:
        moves = axis.get(entry["id"])
        if not moves:
            continue

        def y(v):
            if isinstance(v, int) and not isinstance(v, bool):
                return v + moves.get(str(v), 0)
            return v

        def t(v):
            if not isinstance(v, str):
                return v
            return _YEAR_RE.sub(lambda m: str(int(m.group(1)) + moves.get(m.group(1), 0)), v)

        if isinstance(entry.get("active"), list):
            entry["active"] = [y(v) for v in entry["active"]]
        if "relationship_notes_zh" in entry:
            entry["relationship_notes_zh"] = t(entry["relationship_notes_zh"])
        cu, rv = entry.get("as_customer"), entry.get("as_rival")
        if cu:
            if "since" in cu:
                cu["since"] = y(cu["since"])
            for m in cu.get("milestones") or []:
                if "year" in m:
                    m["year"] = y(m["year"])
                if "text_zh" in m:
                    m["text_zh"] = t(m["text_zh"])
        if rv:
            if "foundry_since" in rv:
                rv["foundry_since"] = y(rv["foundry_since"])
            if "notes_zh" in rv:
                rv["notes_zh"] = t(rv["notes_zh"])
            rv["best_node_history"] = [[y(i[0])] + list(i[1:]) if isinstance(i, list) and i else i
                                       for i in rv.get("best_node_history") or []]
    return out


# ---------------------------------------------------------------------------------------------------
# People axis (R-030 step 4): executives' tenure years and abilities follow the offset
#
#   axes["people"] = {"tenure":  {executive id: years},                 # one move of the whole tenure
#                     "ability": {executive id: {attribute: points}}}   # only non-zero values are stored
#
# The roster is data/executives.json (fictional executives and the historical founders and start teams; the bankers
# of the loan quiz and the finance negotiation are fictional types without years or abilities, so nothing moves there).
# Rules (HISTORY_MODE_FX 4.1a: "人物在職年份" moves like the other dated items, "人物能力" swings by value_pct):
#   * tenure: one draw per person from ``world:<seed>:people:<id>:tenure``: a quarter in the year q0 in 0..3 and a
#     shift s in [-time_quarters, +time_quarters]; the tenure moves by floor((q0 + s) / 4) years. A tenure that has
#     already begun when the player's company starts keeps its start (the opening roster never changes) and only its
#     end moves; a moved start stays after the start year; an end at or after the game's end stays; a tenure never
#     ends before it begins. The years written in the bios and ``historical.years_at_company`` move with it.
#   * abilities (stamina, operations, research, business): each one is multiplied by 1 + u * value_pct, u uniform in
#     [-1, 1] from ``world:<seed>:people:<id>:<attribute>``, rounded and kept in 0..100. Loyalty and salary are
#     personality and contract terms, not abilities, and do not move.
# ---------------------------------------------------------------------------------------------------

PEOPLE_ABILITIES = ("stamina", "operations", "research", "business")
_PEOPLE_SHIFT_CAP = 50          # years


def make_people_axis(world: WorldSpec, rows: List[dict]) -> dict:
    T, V = world.time_quarters, world.value_pct
    if T <= 0 and V <= 0:
        return {}
    tenure: Dict[str, int] = {}
    ability: Dict[str, Dict[str, int]] = {}
    for r in sorted(rows, key=lambda r: r["id"]):
        pid = r["id"]
        if T > 0:
            rng = random.Random(f"world:{world.seed}:people:{pid}:tenure")
            q0, s = rng.randrange(4), rng.randint(-T, T)
            d = (q0 + s) // 4
            if d:
                tenure[pid] = d
        if V > 0:
            moved = {}
            for a in PEOPLE_ABILITIES:
                v = r.get(a)
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    continue
                u = random.Random(f"world:{world.seed}:people:{pid}:{a}").uniform(-1.0, 1.0)
                delta = int(round(max(0.0, min(100.0, v * (1.0 + u * V))))) - int(v)
                if delta:
                    moved[a] = delta
            if moved:
                ability[pid] = moved
    return {"tenure": tenure, "ability": ability}


def with_people(world: WorldSpec, rows: List[dict]) -> WorldSpec:
    if world.time_quarters <= 0 and world.value_pct <= 0:
        return world
    axes = dict(world.axes)
    axes["people"] = make_people_axis(world, rows)
    return dataclasses.replace(world, axes=axes)


def _check_people_axis(axis: object) -> None:
    if not isinstance(axis, dict) or set(axis) - {"tenure", "ability"}:
        raise ValueError("world.axes.people must be an object with tenure and ability")
    tenure, ability = axis.get("tenure", {}), axis.get("ability", {})
    if not isinstance(tenure, dict) or not isinstance(ability, dict):
        raise ValueError("world.axes.people.tenure and .ability must be objects")
    for pid, d in tenure.items():
        if not isinstance(pid, str) or type(d) is not int or d == 0 or abs(d) > _PEOPLE_SHIFT_CAP:
            raise ValueError(f"world.axes.people.tenure.{pid}: bad move {d!r}")
    for pid, moved in ability.items():
        if not isinstance(pid, str) or not isinstance(moved, dict):
            raise ValueError("world.axes.people.ability must map ids to objects")
        for a, d in moved.items():
            if a not in PEOPLE_ABILITIES or type(d) is not int or d == 0 or abs(d) > 100:
                raise ValueError(f"world.axes.people.ability.{pid}.{a}: bad value {d!r}")


def moved_tenure(available: List[int], d: int, start_year: int, end_year: int) -> List[int]:
    a0, a1 = available
    n0 = a0 if a0 <= start_year else max(start_year + 1, min(end_year, a0 + d))
    n1 = a1 if (a1 <= start_year or a1 >= end_year) else max(start_year + 1, min(end_year, a1 + d))
    return [n0, max(n0, n1)]


def apply_people(rows: List[dict], world: WorldSpec, start_year: int, end_year: int) -> List[dict]:
    """The roster with this game's tenures, abilities and bio years. Without a people axis the rows are returned
    unchanged (offset "none" and saves made before step 4)."""
    axis = world.axes.get("people") or {}
    tenure, ability = axis.get("tenure", {}), axis.get("ability", {})
    if not tenure and not ability:
        return rows
    out = []
    for r in rows:
        pid = r["id"]
        d, moved = tenure.get(pid, 0), ability.get(pid, {})
        if not d and not moved:
            out.append(r)
            continue
        r = copy.deepcopy(r)
        for a, delta in moved.items():
            if a in r:
                r[a] = max(0, min(100, r[a] + delta))
        if d:
            r["available"] = moved_tenure(r["available"], d, start_year, end_year)
            year = lambda y: y if y <= start_year else max(start_year + 1, min(end_year, y + d))
            for k in ("bio_zh", "bio_en"):
                if isinstance(r.get(k), str):
                    r[k] = _YEAR_RE.sub(lambda m: str(year(int(m.group(1)))), r[k])
            hist = r.get("historical")
            if isinstance(hist, dict) and isinstance(hist.get("years_at_company"), list) \
                    and len(hist["years_at_company"]) == 2:
                hist["years_at_company"] = moved_tenure(hist["years_at_company"], d, start_year, end_year)
        out.append(r)
    return out


# ---------------------------------------------------------------------------------------------------
# Economy axis (R-030 step 4b): FX, wafer demand and wafer prices swing around history
#
#   axes["economy"] = {"fx":     {"coef": c, "theta": th, "cap": V},        # monthly log-noise per FX series
#                      "market": {"theta": th, "sigma": s, "cap": V}}       # quarterly demand and price noise
#
# Only the parameters are saved: the series are generated from them and the world seed, so a later rebalance of the
# config cannot change a running game, and the save stays small (nine currencies x 528 months would not).
# Rules (HISTORY_MODE_FX 4.1a, owner 2026-11-24: FX moves by an independent monthly noise whose size is the
# currency's own historical monthly sigma times a coefficient, mean-reverting and capped at the level's value_pct):
#   * FX: x(m+1) = (1 - theta) x(m) + coef * sigma(ccy) * N(0,1) from ``world:<seed>:economy:fx:<ccy>``, |x| at most
#     log(1 + cap); the rate is history (or the generated future) times exp(x). x = 0 up to the company's first month.
#     Applied only when the FX system is on (``fx.enabled``).
#   * market: demand and price each x(t+1) = (1 - theta) x(t) + sigma * N(0,1) from
#     ``world:<seed>:economy:<demand|price>``, |x| at most cap, multiplier 1 + x; x = 0 in the company's first quarter.
# ---------------------------------------------------------------------------------------------------

ECONOMY_SERIES = ("demand", "price")


def make_economy_axis(world: WorldSpec) -> dict:
    V = world.value_pct
    if V <= 0:
        return {}
    t = _level_table()
    return {"fx": {"coef": float(t["fx_noise_coef"][world.offset]), "theta": float(t["fx_noise_theta"]), "cap": V},
            "market": {"theta": float(t["market_noise_theta"]), "sigma": round(float(t["market_noise_sigma_frac"]) * V, 6),
                       "cap": V}}


def with_economy(world: WorldSpec) -> WorldSpec:
    if world.value_pct <= 0:
        return world
    axes = dict(world.axes)
    axes["economy"] = make_economy_axis(world)
    return dataclasses.replace(world, axes=axes)


def _check_economy_axis(axis: object, value_pct: float) -> None:
    def num(v, lo, hi, name):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise ValueError(f"world.axes.economy.{name} out of range: {v!r}")

    if not isinstance(axis, dict) or set(axis) != {"fx", "market"}:
        raise ValueError("world.axes.economy must have fx and market")
    fx, mk = axis["fx"], axis["market"]
    if not isinstance(fx, dict) or set(fx) != {"coef", "theta", "cap"} \
            or not isinstance(mk, dict) or set(mk) != {"theta", "sigma", "cap"}:
        raise ValueError("world.axes.economy has the wrong fields")
    num(fx["coef"], 0, 10, "fx.coef")
    num(fx["theta"], 0, 1, "fx.theta")
    num(mk["theta"], 0, 1, "market.theta")
    num(mk["sigma"], 0, 1, "market.sigma")
    for k, v in (("fx.cap", fx["cap"]), ("market.cap", mk["cap"])):
        num(v, 0, max(0.0, value_pct) + 1e-9, k)              # never larger than the level's value swing


def market_noise(world: WorldSpec, start_t: int, end_t: int) -> Dict[str, List[float]]:
    """{"demand": [...], "price": [...]} multipliers by quarter index 0..end_t (1.0 before start_t and at it)."""
    mk = (world.axes.get("economy") or {}).get("market")
    if not mk:
        return {}
    out: Dict[str, List[float]] = {}
    for name in ECONOMY_SERIES:
        rng = random.Random(f"world:{world.seed}:economy:{name}")
        x, series = 0.0, []
        for t in range(end_t + 1):
            if t > start_t:
                x = (1.0 - mk["theta"]) * x + mk["sigma"] * rng.gauss(0.0, 1.0)
                x = max(-mk["cap"], min(mk["cap"], x))
            series.append(1.0 + x)
        out[name] = series
    return out


def apply_fx_noise(table, world: WorldSpec, start_year: int) -> None:
    """Multiply every FX series of ``table`` (an fx.FxTable) by this world's monthly noise from the company's first
    month on. History and the generated future are both covered, so the curve stays continuous."""
    import math
    fx = (world.axes.get("economy") or {}).get("fx")
    if not fx or fx["coef"] <= 0:
        return
    cap = math.log(1.0 + fx["cap"])
    first = f"{start_year:04d}-01"
    for ccy, hist in table.hist.items():
        months = sorted(hist)
        logs = [math.log(hist[m][0]) for m in months]
        diffs = [b - a for a, b in zip(logs, logs[1:])]
        if len(diffs) < 2:
            continue
        mean = sum(diffs) / len(diffs)
        sigma = math.sqrt(sum((d - mean) ** 2 for d in diffs) / (len(diffs) - 1))
        gen = table.gen.get(ccy, {})
        rng = random.Random(f"world:{world.seed}:economy:fx:{ccy}")
        x = 0.0
        for m in sorted(set(hist) | set(gen)):
            if m <= first:
                continue
            x = (1.0 - fx["theta"]) * x + fx["coef"] * sigma * rng.gauss(0.0, 1.0)
            x = max(-cap, min(cap, x))
            k = math.exp(x)
            for tab in (hist, gen):
                if m in tab:
                    a, e = tab[m]
                    tab[m] = (a * k, e * k)
