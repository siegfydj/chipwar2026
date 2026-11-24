#!/usr/bin/env python3
"""RD sweep A-E tables from real game CSVs; stdlib only. No game rules/config edits."""
import argparse
import csv
import json
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VALUES = ("0", "0.1", "0.15", "0.2", "0.25", "0.3", "0.35")
OFFSETS = ("none", "mid")
PREFIX = "config.rd_early_penalty_per_year="

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def value(r):
    s = r["variant"]
    if not s.startswith(PREFIX):
        raise ValueError("unexpected variant: " + s)
    return f"{float(s[len(PREFIX):]):g}"

def failures(rows):
    return sum(r["outcome"] != "term" for r in rows)

def rate(rows):
    return failures(rows) / len(rows)

def fmt(rows):
    return f"{failures(rows)}/{len(rows)} = {rate(rows):.1%}"

def table(cols, rows):
    print("| " + " | ".join(map(str, cols)) + " |")
    print("| " + " | ".join("---" for _ in cols) + " |")
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")

def check_grid(rows, policy, companies, seeds):
    expected = len(VALUES) * len(companies) * len(OFFSETS) * seeds
    assert len(rows) == expected, f"{policy}: expected {expected} rows, got {len(rows)}"
    seen = set()
    for r in rows:
        assert r["policy"] == policy
        v = value(r)
        k = (v, r["company"], r["offset"], int(r["seed"]))
        assert v in VALUES and r["company"] in companies and r["offset"] in OFFSETS
        assert 1 <= int(r["seed"]) <= seeds
        assert k not in seen, f"duplicate: {k}"
        seen.add(k)

def groups(rows):
    d = defaultdict(list)
    for r in rows:
        d[value(r), r["company"], r["offset"]].append(r)
    return d

def check_baseline(c_rows, s_rows, baseline):
    actual = [r for r in c_rows + s_rows if value(r) == "0.35"]
    if baseline.is_file():
        expected = {}
        for r in read_csv(baseline):
            if r["variant"] == "base" and r["offset"] in OFFSETS:
                expected[r["company"], r["offset"], r["policy"], r["seed"]] = r
        mismatches, matched = [], 0
        for r in actual:
            k = (r["company"], r["offset"], r["policy"], r["seed"])
            other = expected.get(k)
            if other is None:
                mismatches.append((k, "missing"))
                continue
            matched += 1
            for field in r.keys() - {"variant"}:
                if r.get(field) != other.get(field):
                    mismatches.append((k, field))
        return f"{'MATCH' if not mismatches else 'MISMATCH'}: {matched}/{len(actual)} rows compared, mismatches={len(mismatches)}; first five: {mismatches[:5]}"
    sys.path.insert(0, str(ROOT / "tools"))
    from simulate import run
    direct = run(1, False, "competent", "normal", "tsmc", "none")
    candidates = [r for r in actual if r["company"] == "tsmc" and r["offset"] == "none" and r["policy"] == "competent" and r["seed"] == "1"]
    assert len(candidates) == 1
    r = candidates[0]
    def normalize(field, x):
        if field in ("mcap", "cash"):
            return f"{float(x):.2f}"
        return "" if x is None else str(x)
    cols = ("outcome", "end", "year", "node", "mcap", "cash", "first_profit", "0.18um", "28nm", "7nm")
    diffs = [k for k in cols if normalize(k, r.get(k)) != normalize(k, direct.get(k))]
    return f"{'MATCH' if not diffs else 'MISMATCH'}: coefficient 0.35 TSMC/none/competent/seed1 vs direct simulate; fields={diffs}"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--competent", required=True, type=Path)
    p.add_argument("--spam", required=True, type=Path)
    p.add_argument("--baseline", type=Path, default=ROOT / "ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv")
    args = p.parse_args()
    raw = json.loads((ROOT / "chipwar/data/companies.json").read_text(encoding="utf-8"))
    companies = [r["id"] for r in (raw if isinstance(raw, list) else raw["companies"])]
    assert len(companies) == 8 and "tsmc" in companies
    others = [c for c in companies if c != "tsmc"]
    competent, spam = read_csv(args.competent), read_csv(args.spam)
    check_grid(competent, "competent", companies, 100)
    check_grid(spam, "spam", companies, 50)
    cg, sg = groups(competent), groups(spam)

    print("# RD early-penalty sweep: calculated results\n")
    print("Source SHA:", subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    print(f"Input rows: competent={len(competent)}, spam={len(spam)}, total={len(competent)+len(spam)}")
    print("Failure: outcome != term")
    print("Baseline verification:", check_baseline(competent, spam, args.baseline))

    print("\n## A. TSMC competent failure rates (100 seeds per cell)")
    table(["coefficient", "none", "mid"],
          [[v, fmt(cg[v, "tsmc", "none"]), fmt(cg[v, "tsmc", "mid"])] for v in VALUES])

    print("\n## B. Other companies: competent mid minus none, percentage points")
    b = []
    deltas_by_value = {}
    for v in VALUES:
        ds = {c: 100 * (rate(cg[v, c, "mid"]) - rate(cg[v, c, "none"])) for c in others}
        deltas_by_value[v] = ds
        peak = max(abs(x) for x in ds.values())
        peak_cos = ",".join(c for c in others if abs(abs(ds[c])-peak) < 1e-9)
        b.append([v] + [f"{ds[c]:+.1f}" for c in others] + [f"{peak_cos}: {peak:.1f}"])
    table(["coefficient", *others, "max absolute pp (company)"], b)
    print("Formula: 100*(mid_failed/100 - none_failed/100).")

    print("\n## C. Spam failure rates (8 companies combined, 400 games per offset)")
    table(["coefficient", "offset", "failures / n"],
          [[v, offset, fmt([r for c in companies for r in sg[v, c, offset]])]
           for v in VALUES for offset in OFFSETS])

    print("\n## D. Target checks, formulas, no coefficient recommendation")
    d = []
    for v in VALUES:
        t = cg[v, "tsmc", "mid"]
        a = .05 <= rate(t) <= .15
        peak = max(abs(x) for x in deltas_by_value[v].values())
        b_ok = peak <= 10 + 1e-9
        sf = [sum(failures(sg[v,c,o]) for c in companies) for o in OFFSETS]
        c_ok = all(n > 0 for n in sf)
        d.append([v,
                  f"{'Yes' if a else 'No'}: {failures(t)}/100={rate(t):.1%} within 5-15%",
                  f"{'Yes' if b_ok else 'No'}: max abs delta={peak:.1f}pp <=10pp",
                  f"{'Yes' if c_ok else 'No'}: none={sf[0]}/400>0, mid={sf[1]}/400>0"])
    table(["coefficient","TSMC mid","other 7","spam failures"], d)
    print("Spam check operationalized as >0 failures in each offset pooled over 8 companies; design has no numeric spam threshold.")

    print("\n## E. Median failure year, competent / mid, by company")
    years_by_company = {}
    for v in VALUES:
        for c in companies:
            years_by_company[v,c] = [int(r["year"].split()[0]) for r in cg[v,c,"mid"] if r["outcome"] != "term"]
    table(["coefficient", *companies],
          [[v]+[f"{statistics.median(years_by_company[v,c]):g} (n={len(years_by_company[v,c])})" if years_by_company[v,c] else "N/A (n=0)" for c in companies] for v in VALUES])

    print("\n## Observed facts (data only)")
    rates = [rate(cg[v,"tsmc","mid"]) for v in VALUES]
    print(f"- TSMC competent/mid rate range: {min(rates):.1%}–{max(rates):.1%} across seven variants.")
    print(f"- Largest absolute delta among the other companies: {max(abs(x) for d in deltas_by_value.values() for x in d.values()):.1f}pp.")
    print(f"- Spam failures: {failures(spam)}/{len(spam)} games.")
    print("- Competent outcome counts:", dict(sorted(Counter(r["outcome"] for r in competent).items())))

if __name__ == "__main__":
    main()
