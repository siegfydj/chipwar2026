"""Static checks for events.json. Run: python -m chipwar.lint [file]

Errors break the game or the design rules; warnings are style/balance hints.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import List, Tuple

from .competitors import RIVAL_WRITABLE
from .events import OPS, READ_ONLY

_COMP = json.loads((Path(__file__).parent / "data" / "competitors.json").read_text(encoding="utf-8"))
RIVAL_PATHS = {f"rival.{r['id']}.{a}" for r in _COMP["rivals"] for a in RIVAL_WRITABLE}

WRITABLE = {"company.cash", "company.trust", "company.yield_all",
            "market.base_rate", "market.demand_mult", "market.price_mult", "market.sentiment"} | RIVAL_PATHS
CONDITION_ONLY = READ_ONLY
MULTIPLIERS = {"market.demand_mult", "market.price_mult", "market.sentiment"}
MARKET = MULTIPLIERS | {"market.base_rate"}


def cash_scale(year: int) -> float:
    """Rough size of a 'big' cash decision in a given year (億)."""
    return 30 * 1.17 ** max(0, year - 1987)


def _choice_cost(ch: dict) -> float:
    return -sum(e["value"] for e in ch.get("effects", [])
                if e.get("path") == "company.cash" and e.get("op") == "add" and e["value"] < 0)


def _required_cash(ch: dict) -> float:
    return max([c["value"] for c in ch.get("requires", [])
                if c.get("path") == "company.cash" and c.get("op") == ">="] or [0])


def lint(events: List[dict]) -> Tuple[List[str], List[str]]:
    errors, warnings = [], []
    ids = Counter(e.get("id") for e in events)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"{i}: duplicate id")
    dated = Counter((e["trigger"]["year"], e["trigger"].get("quarter"))
                    for e in events if "year" in e.get("trigger", {}))
    for (y, q), n in dated.items():
        if n > 1:
            errors.append(f"{y} Q{q}: {n} dated events collide (only one fires per quarter)")

    for e in events:
        eid = e.get("id", "?")
        for key in ("id", "title", "text", "trigger"):
            if key not in e:
                errors.append(f"{eid}: missing '{key}'")
        if len(e.get("title", "")) > 12:
            warnings.append(f"{eid}: title > 12 chars")
        if len(e.get("text", "")) > 60:
            warnings.append(f"{eid}: text > 60 chars")
        t = e.get("trigger", {})
        for c in t.get("conditions", []):
            if c.get("path") not in WRITABLE | CONDITION_ONLY:
                errors.append(f"{eid}: unknown condition path {c.get('path')}")
            if c.get("op") not in OPS:
                errors.append(f"{eid}: bad condition op {c.get('op')}")
        year = t.get("year", t.get("year_min", 2000))

        groups = [("effects", e.get("effects", []))] + \
                 [(f"choice {k + 1}", ch.get("effects", [])) for k, ch in enumerate(e.get("choices", []))]
        for where, effs in groups:
            for f in effs:
                p, op = f.get("path"), f.get("op")
                if p in CONDITION_ONLY:
                    errors.append(f"{eid} {where}: {p} is read-only (use the game mechanic instead)")
                elif p not in WRITABLE:
                    errors.append(f"{eid} {where}: unknown path {p}")
                if op not in ("add", "mul", "set"):
                    errors.append(f"{eid} {where}: bad op {op}")
                if p in MULTIPLIERS and op != "mul":
                    errors.append(f"{eid} {where}: {p} is a multiplier around 1.0, use op 'mul'")
                if p in MULTIPLIERS and op == "mul" and not 0.4 <= f["value"] <= 1.6:
                    errors.append(f"{eid} {where}: {p} × {f['value']} out of range 0.4–1.6")
                if p in MARKET and not f.get("duration"):
                    errors.append(f"{eid} {where}: market effect {p} needs a 'duration' (else permanent)")
                if p == "company.cash" and abs(f.get("value", 0)) > 2.5 * cash_scale(year):
                    warnings.append(f"{eid} {where}: cash {f['value']} large for {year} "
                                    f"(scale ≈ {cash_scale(year):.0f})")

        for f in e.get("effects", []):
            if f.get("path") == "company.cash" and f.get("op") == "add" and f.get("value", 0) < 0:
                errors.append(f"{eid} effects: unconditional cash cost {f['value']} "
                              f"(put costs into choices so the player decides)")

        choices = e.get("choices", [])
        for k, ch in enumerate(choices):
            cost = _choice_cost(ch)
            # a choice with no requirements is a forced fallback (may push cash negative)
            if ch.get("requires") and cost > _required_cash(ch) + 1e-9:
                errors.append(f"{eid} choice {k + 1}: costs {cost:g} but requires cash >= {_required_cash(ch):g}")
        import re
        for k, ch in enumerate(choices):
            m = re.search(r"-(\d+(?:\.\d+)?)\s*億", ch.get("label", ""))
            cost = _choice_cost(ch)
            if m and abs(float(m.group(1)) - cost) > 1e-6:
                errors.append(f"{eid} choice {k + 1}: label says -{m.group(1)}億, real cost {cost:g}億")
            elif not m and cost > 0:
                warnings.append(f"{eid} choice {k + 1}: costs {cost:g}億 but label doesn't say so")
        if choices and all(ch.get("requires") for ch in choices):
            errors.append(f"{eid}: every choice has requirements, a poor player gets stuck")
        if len(choices) == 1:
            warnings.append(f"{eid}: single choice is not a decision")
    return errors, warnings


def _cost_yi(ch: dict) -> float:
    return _choice_cost(ch)


def lint_translation(events: List[dict], tr: dict) -> Tuple[List[str], List[str]]:
    """Errors: unknown ids, choice-count mismatch, NT$ cost in an English label that
    disagrees with the real cost (1 億 = NT$0.1B). Warnings: untranslated events."""
    import re
    errors, warnings = [], []
    by_id = {e["id"]: e for e in events}
    for tid, t in tr.items():
        e = by_id.get(tid)
        if e is None:
            errors.append(f"translation for unknown event id '{tid}'")
            continue
        chs, tchs = e.get("choices", []), t.get("choices", [])
        if len(chs) != len(tchs):
            errors.append(f"{tid}: {len(tchs)} translated choices, event has {len(chs)}")
            continue
        for k, (ch, tc) in enumerate(zip(chs, tchs)):
            m = re.search(r"-NT\$([\d.]+)B", tc.get("label", ""))
            real = _cost_yi(ch) / 10
            if m and abs(float(m.group(1)) - real) > 0.05:
                errors.append(f"{tid} choice {k + 1}: label says -NT${m.group(1)}B, real cost NT${real:g}B")
    for eid in by_id:
        if eid not in tr:
            warnings.append(f"{eid}: not translated")
    return errors, warnings


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    path = Path(argv[0]) if argv else Path(__file__).parent / "data" / "events.json"
    errors, warnings = lint(json.loads(path.read_text(encoding="utf-8")))
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{path.name}: {len(errors)} errors, {len(warnings)} warnings")
    events = json.loads(path.read_text(encoding="utf-8"))
    for tr_path in sorted(path.parent.glob("events_*.json")):
        te, tw = lint_translation(events, json.loads(tr_path.read_text(encoding="utf-8")))
        for e in te:
            print("ERROR", f"[{tr_path.name}]", e)
        print(f"{tr_path.name}: {len(te)} errors, {len(tw)} untranslated")
        errors += te
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
