"""Normalize an AI-produced events batch and merge it into chipwar/data/events.json.

    python tools/merge_events.py docs/handoff/incoming/gemini_events_v1.json \
        --drop-existing intel_audit_1988 ... --drop-incoming ipo_decision --patches patches.json

Automatic fixes (each is printed):
  * effects on read-only paths are removed
  * market.sentiment 'add' v  ->  'mul' (1 + v/100)
  * market effects without duration get duration 4
  * a choice's existing cash requirement is raised to its actual cash cost
    (choices without requirements are forced fallbacks and may push cash negative)
  * if every choice has requirements, the cheapest one loses them (no soft-lock)
Then the result is linted; the merge is written only if there are no errors.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chipwar.lint import CONDITION_ONLY, MARKET, _choice_cost, _required_cash, lint  # noqa: E402

EVENTS = ROOT / "chipwar" / "data" / "events.json"
DEFAULT_DURATION = 4


def normalize(e: dict, log) -> dict:
    eid = e["id"]

    def fix_effects(effs, where):
        out = []
        for f in effs:
            p = f["path"]
            if p in CONDITION_ONLY:
                log(f"{eid} {where}: removed write to read-only {p}")
                continue
            if p == "market.sentiment" and f["op"] == "add":
                nv = round(1 + f["value"] / 100, 2)
                log(f"{eid} {where}: sentiment add {f['value']} -> mul {nv}")
                f = {**f, "op": "mul", "value": nv}
            if p in MARKET and not f.get("duration"):
                f = {**f, "duration": DEFAULT_DURATION}
                log(f"{eid} {where}: {p} given duration {DEFAULT_DURATION}")
            out.append(f)
        return out

    e = dict(e)
    e["effects"] = fix_effects(e.get("effects", []), "effects")
    if not e["effects"]:
        e.pop("effects")
    choices = []
    for k, ch in enumerate(e.get("choices", [])):
        ch = dict(ch)
        ch["effects"] = fix_effects(ch.get("effects", []), f"choice {k + 1}")
        cost = _choice_cost(ch)
        if ch.get("requires") and cost > _required_cash(ch):
            reqs = [r for r in ch.get("requires", []) if r["path"] != "company.cash"]
            ch["requires"] = reqs + [{"path": "company.cash", "op": ">=", "value": cost}]
            log(f"{eid} choice {k + 1}: requires cash >= {cost:g}")
        choices.append(ch)
    if choices and all(ch.get("requires") for ch in choices):
        cheapest = min(choices, key=_choice_cost)
        cheapest.pop("requires")
        log(f"{eid}: removed requirements from cheapest choice '{cheapest['label']}' (no soft-lock)")
    if choices:
        e["choices"] = choices
    return e


def deep_update(dst: dict, src: dict):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            deep_update(dst[k], v)
        else:
            dst[k] = v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("incoming")
    ap.add_argument("--drop-existing", nargs="*", default=[])
    ap.add_argument("--drop-incoming", nargs="*", default=[])
    ap.add_argument("--patches", help="JSON {id: partial event} applied after normalizing")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    existing = json.loads(EVENTS.read_text(encoding="utf-8"))
    incoming = json.loads(Path(a.incoming).read_text(encoding="utf-8"))
    patches = json.loads(Path(a.patches).read_text(encoding="utf-8")) if a.patches else {}

    merged = [e for e in existing if e["id"] not in a.drop_existing] + \
             [e for e in incoming if e["id"] not in a.drop_incoming]
    out = []
    for e in merged:
        e = normalize(e, print)
        if e["id"] in patches:
            orig_id, patch = e["id"], patches[e["id"]]
            deep_update(e, patch)
            print(f"{orig_id}: patched {list(patch)}")
        out.append(e)
    out.sort(key=lambda e: (e["trigger"].get("year", e["trigger"].get("year_min", 9999)),
                            e["trigger"].get("quarter", 0)))

    errors, warnings = lint(out)
    for w in warnings:
        print("WARN ", w)
    for err in errors:
        print("ERROR", err)
    print(f"{len(out)} events, {len(errors)} errors, {len(warnings)} warnings")
    if errors or a.dry_run:
        return 1 if errors else 0
    EVENTS.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {EVENTS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
