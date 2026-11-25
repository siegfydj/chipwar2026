"""R-030 data checks for event dates: the order pairs / node bindings in data/event_links.json, and the
``{date}`` tokens in event texts (no original year may stay in a title or text, or a moved event would
still show its historical date). Run through ``python -m chipwar.lint``.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

from .scenario import DATE_TOKEN, LINKS_FILE, _toposort

BASE_YEAR = 1987
YEAR_RE = re.compile(r"(?<!\d)(19[89]\d|20[0-3]\d)(?!\d)")
DATE_CODES = ("921",)                                   # date shorthand that names a day (921 earthquake)
FIELDS = ("title", "text")
KINDS = ("narrative", "numeric")


def _load(data: Path, name: str):
    return json.loads((data / name).read_text(encoding="utf-8"))


def lint_event_links(data: Path) -> List[str]:
    errors: List[str] = []
    events = {e["id"]: e for e in _load(data, "events.json")}
    nodes = {n["name"] for n in _load(data, "tech_nodes.json")}
    rival_ids = {r["id"] for r in _load(data, "competitors.json")["rivals"]}
    links = _load(data, LINKS_FILE)

    def q(eid):                                            # original quarter index of a dated event
        tr = events[eid]["trigger"]
        return (tr["year"] - BASE_YEAR) * 4 + tr["quarter"] - 1

    seen, edges = set(), []
    for pair in links.get("order", []):
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) for x in pair)):
            errors.append(f"{LINKS_FILE}: order entry {pair!r} must be [first, second]")
            continue
        a, b = pair
        if tuple(pair) in seen:
            errors.append(f"{LINKS_FILE}: duplicate order pair {a} -> {b}")
        seen.add(tuple(pair))
        missing = [x for x in pair if x not in events]
        if missing:
            errors.append(f"{LINKS_FILE}: unknown event id {missing[0]!r} in order pair {a} -> {b}")
            continue
        ta, tb = events[a]["trigger"], events[b]["trigger"]
        if "year" not in ta or "quarter" not in ta:
            errors.append(f"{LINKS_FILE}: {a} must be a dated (year + quarter) event to come first")
            continue
        if "year" in tb and "quarter" in tb:
            if q(a) >= q(b):
                errors.append(f"{LINKS_FILE}: {a} -> {b}: the original dates are not in that order")
            edges.append((a, b))
        elif "year_min" in tb:
            if (tb["year_min"] - BASE_YEAR) * 4 <= q(a):
                errors.append(f"{LINKS_FILE}: {a} -> {b}: the window of {b} starts before {a}")
        else:
            errors.append(f"{LINKS_FILE}: {b} must be a dated or windowed event to come second")
    try:
        _toposort(sorted({x for e in edges for x in e}), edges)
    except ValueError as e:
        errors.append(f"{LINKS_FILE}: {e}")

    for eid, b in links.get("node_bound", {}).items():
        if eid not in events:
            errors.append(f"{LINKS_FILE}: node_bound has unknown event id {eid!r}")
            continue
        if "year" not in events[eid]["trigger"]:
            errors.append(f"{LINKS_FILE}: node_bound {eid} must be a dated event")
        ns = b.get("nodes") if isinstance(b, dict) else None
        if not (isinstance(ns, list) and ns and len(set(ns)) == len(ns)):
            errors.append(f"{LINKS_FILE}: node_bound {eid}: 'nodes' must be a non-empty list of distinct nodes")
        else:
            for n in ns:
                if n not in nodes:
                    errors.append(f"{LINKS_FILE}: node_bound {eid}: unknown node {n!r}")
        if not isinstance(b, dict) or b.get("kind") not in KINDS:
            errors.append(f"{LINKS_FILE}: node_bound {eid}: 'kind' must be one of {KINDS}")
        if isinstance(b, dict) and b.get("rival") is not None and b["rival"] not in rival_ids:
            errors.append(f"{LINKS_FILE}: node_bound {eid}: unknown rival {b['rival']!r}")

    errors += _lint_date_tokens(data, "events.json", _load(data, "events.json"), as_list=True)
    for path in sorted(data.glob("events_*.json")):
        errors += _lint_date_tokens(data, path.name, _load(data, path.name), as_list=False)
    return errors


def _strings(e: dict):
    """(where, text) for every player-visible string of one event or one translation."""
    for f in FIELDS:
        if isinstance(e.get(f), str):
            yield f, e[f]
    for k, ch in enumerate(e.get("choices", [])):
        for f in ("label", "result"):
            if isinstance(ch.get(f), str):
                yield f"choice {k + 1} {f}", ch[f]


def _lint_date_tokens(data: Path, name: str, content, as_list: bool) -> List[str]:
    errors: List[str] = []
    items = ((e["id"], e) for e in content) if as_list else content.items()
    dated = {e["id"] for e in _load(data, "events.json")
             if "year" in e["trigger"] or "year_min" in e["trigger"] or "year_max" in e["trigger"]}
    for eid, e in items:
        dt = e.get("date_text", {})
        if not isinstance(dt, dict) or set(dt) - set(FIELDS):
            errors.append(f"{name} {eid}: date_text must be an object keyed by title/text")
            continue
        for where, s in _strings(e):
            if where in FIELDS and DATE_TOKEN in s:
                if eid not in dated:
                    errors.append(f"{name} {eid}: {where} has {DATE_TOKEN} but the event has no date to follow")
                if not isinstance(dt.get(where), str) or not dt[where]:
                    errors.append(f"{name} {eid}: {where} has {DATE_TOKEN} but date_text.{where} is missing")
                if s.count(DATE_TOKEN) != 1:
                    errors.append(f"{name} {eid}: {where} must contain {DATE_TOKEN} exactly once")
            elif DATE_TOKEN in s:
                errors.append(f"{name} {eid}: {DATE_TOKEN} is only allowed in title or text ({where})")
            bare = s.replace(DATE_TOKEN, "")
            if YEAR_RE.search(bare) or any(c in bare for c in DATE_CODES):
                errors.append(f"{name} {eid}: {where} names a fixed date ({bare!r}); use {DATE_TOKEN} + date_text")
        for f in dt:
            if DATE_TOKEN not in e.get(f, ""):
                errors.append(f"{name} {eid}: date_text.{f} given but {f} has no {DATE_TOKEN}")
    return errors
