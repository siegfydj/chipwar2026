"""R-030 world specification: which version of history a game runs on.

A ``WorldSpec`` is generated once when a game starts, from the game seed and the chosen offset level,
and is stored whole in the save file (it is never regenerated on load, so a later rebalance of the
level table cannot change a running game). It is frozen: the mode and level are locked for the life
of the game.

Step 1 was plumbing only (``axes`` empty). Step 2 fills the ``events`` axis: when the offset is not
"none" every dated event is moved in time (see ``make_event_axis``), and the date phrases in event
texts follow the moved date (``apply_events``). The rival-entry / tech-node, people and economy axes
are filled in by later R-030 steps. At offset "none" the spec is the unshifted historical data, so a
game is bit-identical to one played without this module. Everything here draws from its own RNG,
never from ``eng.rng`` (see HISTORY_MODE_FX.md section 4.3 and PR-016).
"""
from __future__ import annotations

import copy
import dataclasses
import json
import random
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


def schedule_events(world: WorldSpec, events: List[dict], links: dict, company: str, start_year: int,
                    base_year: int, end_year: int) -> Tuple[Dict[str, int], Dict[str, Tuple[int, int]], int]:
    """The moved quarter of every dated event and the moved window of every year-window event.

    Returns (fixed, window, fallbacks): ``fixed`` maps event id -> quarter index, ``window`` maps id ->
    (t_min, t_max), ``fallbacks`` counts events that could not be placed by the rules and were put on the
    nearest free quarter instead (a test keeps this at 0 for every seed, level and company).
    """
    T = world.time_quarters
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

    pinned = {i for i, t in t0.items() if t == t_start or i in bound}        # opening event, node-bound events
    pairs = [(a, b) for a, b in links.get("order", []) if a in t0 and (b in t0 or b in win0)]
    fx_pairs = [(a, b) for a, b in pairs if b in t0]
    preds: Dict[str, List[str]] = {i: [] for i in list(t0) + list(win0)}
    succs: Dict[str, List[str]] = {i: [] for i in t0}
    for a, b in pairs:
        preds[b].append(a)
        succs[a].append(b)

    topo = _toposort(list(t0), fx_pairs)
    early: Dict[str, int] = {}
    for i in topo:                              # earliest allowed quarter
        early[i] = t0[i] if i in pinned else max([t_start] + [early[p] + 1 for p in preds[i] if p in early])
    late: Dict[str, int] = {}
    for i in reversed(topo):                    # latest allowed quarter
        late[i] = t0[i] if i in pinned else min([t_end] + [late[s] - 1 for s in succs[i] if s in late])

    raw: Dict[str, int] = {}
    for i in t0:
        if i in pinned:
            continue
        lo, hi = max(-T, t_start - t0[i]), min(T, t_end - t0[i])
        raw[i] = t0[i] + _span(_event_unit(world, i), lo, hi)

    placed: Dict[str, int] = {i: t0[i] for i in pinned}
    occupied = set(placed.values())
    fallbacks = 0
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
            for lo, hi in ((max(lb, t0[i] - T), min(ub, t0[i] + T)), (lb, ub)):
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
        d = _span(_event_unit(world, i), -T, T)
        lo, hi = max(lo0 + d, t_start), min(hi0 + d, t_end)
        push = max([0] + [placed[p] + 1 - lo for p in preds[i] if p in placed])
        lo, hi = lo + push, min(hi + push, t_end)
        if lo > hi:                             # squeezed out of the game: keep the original window, clipped
            lo, hi = max(lo0, t_start), min(hi0, t_end)
        if lo <= hi:
            windows[i] = (lo, hi)
    return placed, windows, fallbacks


def make_event_axis(world: WorldSpec, events: List[dict], links: dict, company: str, start_year: int,
                    base_year: int, end_year: int) -> dict:
    """The saved form of ``schedule_events`` (empty at offset "none")."""
    if world.time_quarters <= 0:
        return {}
    placed, windows, _ = schedule_events(world, events, links, company, start_year, base_year, end_year)
    return {"fixed": {i: [base_year + t // 4, t % 4 + 1] for i, t in sorted(placed.items())},
            "window": {i: [lo, hi] for i, (lo, hi) in sorted(windows.items())}}


def with_events(world: WorldSpec, events: List[dict], links: dict, company: str, start_year: int,
                base_year: int, end_year: int) -> WorldSpec:
    """The world with its events axis filled in (the same object at offset "none")."""
    if world.time_quarters <= 0:
        return world
    axis = make_event_axis(world, events, links, company, start_year, base_year, end_year)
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
