"""Validate a T14 portrait parts draft (docs/handoff/incoming/portraits_draft.json) and assignments.

    python tools/check_portraits_draft.py portraits_draft.json [portrait_assignments_draft.json] [--gender executive_portrait_gender.json]

Checks the contract in docs/handoff/WORKORDER_CHATGPT_ART.md: box sizes, characters, minimum counts,
palette/sets, the seam rules and (when given) the 48 assignments. Exit code 1 on any error.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MIN_COUNT = {"top": 14, "eyes": 14, "nose": 8, "lower": 10, "mouth": 10, "attire": 8}
BOXES = {"attire": (0, 56, 64, 24), "lower": (0, 36, 64, 34), "top": (0, 0, 64, 38),
         "nose": (24, 40, 16, 12), "eyes": (12, 28, 40, 12), "mouth": (22, 52, 20, 8)}
SKIN = set("123")
FACE = set("1234567890abcdef")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
KEYS = ("top", "eyes", "nose", "lower", "mouth")


def skin_columns(row: str, x0: int) -> set:
    return {x0 + i for i, ch in enumerate(row) if ch in SKIN}


def check_parts(doc: dict) -> list:
    errs = []
    if doc.get("canvas") != {"w": 64, "h": 80}:
        errs.append("canvas must be {w:64,h:80}")
    for k, box in BOXES.items():
        if tuple(doc.get("boxes", {}).get(k, ())) != box:
            errs.append(f"boxes.{k} must be {list(box)}")
    pal = doc.get("palette", [])
    if len(pal) != 16 or not all(HEX.match(c) for c in pal):
        errs.append("palette must be 16 hex colours (#rrggbb)")
    for name, size in (("skin_sets", (6, 3)), ("hair_sets", (8, 3)), ("attire_sets", (8, 4))):
        sets = doc.get(name, [])
        if len(sets) < size[0] or any(len(s) < size[1] or not all(HEX.match(c) for c in s) for s in sets):
            errs.append(f"{name}: need >= {size[0]} sets of >= {size[1]} hex colours")
    parts = doc.get("parts", {})
    ids = set()
    for cat, minimum in MIN_COUNT.items():
        lst = parts.get(cat, [])
        if len(lst) < minimum:
            errs.append(f"parts.{cat}: {len(lst)} < minimum {minimum}")
        x0, y0, w, h = BOXES[cat]
        for p in lst:
            pid = p.get("id", "?")
            if pid in ids:
                errs.append(f"{pid}: duplicate id")
            ids.add(pid)
            if not str(pid).startswith(cat + "_"):
                errs.append(f"{pid}: id must start with '{cat}_'")
            rows = p.get("rows", [])
            if len(rows) != h:
                errs.append(f"{pid}: {len(rows)} rows, expected {h}")
            for i, r in enumerate(rows):
                if len(r) != w:
                    errs.append(f"{pid}: row {i} has {len(r)} chars, expected {w}")
                elif not set(r) <= FACE | {"."}:
                    errs.append(f"{pid}: row {i} has characters outside . and 0-9a-f")
            if cat in ("eyes", "nose", "mouth"):
                for i, r in enumerate(rows):
                    if len(r) == w and any(not 16 <= c <= 47 for c in skin_columns(r, x0)):
                        errs.append(f"{pid}: skin pixel outside x 16..47 on row {i}")
                        break
            if cat == "top" and rows and len(rows[-1]) == w and skin_columns(rows[-1], x0) != set(range(16, 48)):
                errs.append(f"{pid}: last row skin must be exactly x 16..47 (seam)")
            if cat == "lower" and rows and len(rows[0]) == w and skin_columns(rows[0], x0) != set(range(16, 48)):
                errs.append(f"{pid}: first row skin must be exactly x 16..47 (seam)")
            if cat == "lower" and len(rows) >= 34:
                neck = skin_columns(rows[33], x0)           # y = 69
                if neck and not set(range(26, 38)) >= neck:
                    errs.append(f"{pid}: neck skin must stay within x 26..37")
    return errs


def check_distinct(doc: dict) -> list:
    """Identical parts are errors; near-identical ones (< 1.5% of the box differs) are reported as errors too."""
    import itertools
    errs = []
    for cat, lst in doc.get("parts", {}).items():
        for p, q in itertools.combinations(lst, 2):
            rows_p, rows_q = p.get("rows", []), q.get("rows", [])
            if rows_p == rows_q:
                errs.append(f"{p['id']} and {q['id']} are identical (a duplicate adds no variety)")
                continue
            total = sum(len(r) for r in rows_p) or 1
            diff = sum(1 for r1, r2 in zip(rows_p, rows_q) for c1, c2 in zip(r1, r2) if c1 != c2)
            if cat not in ("lower",) and diff / total < 0.015:
                errs.append(f"{p['id']} and {q['id']} differ in only {diff} pixels ({diff / total:.1%}) - too similar")
    return errs


def check_gender(doc: dict, asg: dict, presentation: dict) -> list:
    """Portraits must not contradict the executive's name-based presentation (executive_portrait_gender.json)."""
    errs = []
    tops = {p["id"]: p.get("tags", {}).get("gender_presentation", "any") for p in doc["parts"]["top"]}
    lowers = {p["id"]: p.get("tags", {}).get("gender_presentation", "any") for p in doc["parts"]["lower"]}
    allowed = {"f": {"f", "neutral", "any"}, "m": {"m", "neutral", "any"}, "neutral": {"f", "m", "neutral", "any"}}
    for eid, a in asg.items():
        want = presentation.get(eid)
        if want is None:
            continue
        for label, table in (("top", tops), ("lower", lowers)):
            have = table.get(a.get(label), "any")
            if have not in allowed[want]:
                errs.append(f"{eid} ({want}): {label} {a.get(label)} is tagged '{have}'")
    need = {"f": 0, "m": 0}
    for p in doc["parts"]["top"]:
        t = p.get("tags", {}).get("gender_presentation")
        if t in ("f", "neutral"):
            need["f"] += 1
        if t in ("m", "neutral"):
            need["m"] += 1
    if need["f"] < 7 or need["m"] < 7:
        errs.append(f"top parts usable for f/m presentation: {need['f']}/{need['m']} (need >= 7 each, counting neutral)")
    return errs


def check_assignments(doc: dict, asg: dict) -> list:
    errs = []
    have = {c: {p["id"] for p in doc.get("parts", {}).get(c, [])} for c in MIN_COUNT}
    expected = {f"exec_{i:03d}" for i in range(1, 49)}
    if set(asg) != expected:
        errs.append(f"assignments must cover exactly exec_001..exec_048 (missing {sorted(expected - set(asg))[:3]}, extra {sorted(set(asg) - expected)[:3]})")
    combos = {}
    for eid, a in asg.items():
        for c in MIN_COUNT:
            if a.get(c) not in have[c]:
                errs.append(f"{eid}: unknown {c} {a.get(c)!r}")
        for key, size in (("skin", len(doc.get("skin_sets", []))), ("hair", len(doc.get("hair_sets", []))),
                          ("attire_set", len(doc.get("attire_sets", [])))):
            if not isinstance(a.get(key), int) or not 0 <= a[key] < size:
                errs.append(f"{eid}: {key} out of range")
        combos.setdefault(tuple(a.get(k) for k in KEYS), []).append(eid)
    for combo, who in combos.items():
        if len(who) > 1:
            errs.append(f"identical five-part combination: {who}")
    return errs


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    doc = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    gender_path = None
    if "--gender" in argv:
        i = argv.index("--gender")
        gender_path = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    errs = check_parts(doc) + check_distinct(doc)
    if len(argv) > 1:
        asg = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        errs += check_assignments(doc, asg)
        if gender_path:
            pres = json.loads(Path(gender_path).read_text(encoding="utf-8"))["presentation"]
            errs += check_gender(doc, asg, pres)
    for e in errs:
        print("ERROR", e)
    print(f"portraits draft: {len(errs)} errors")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
