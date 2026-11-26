"""Aggregate verified cloud shards without mixing simulation source versions."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

SOURCE = "4061c34d8971b44f4ae8364d308aca2e52eb2797"
COMPANIES = ("tsmc", "umc", "chartered", "samsung", "globalfoundries", "smic", "intel_foundry", "startup")
OFFSETS = ("none", "small", "mid", "big")
POLICIES = ("competent", "spam")
OUTCOMES = {"term", "bankruptcy", "delisting", "acquisition"}
RATES = ("0", "0.1", "0.15", "0.2", "0.25", "0.3", "0.35")
RDFIELD = "config.rd_early_penalty_per_year="
COUNTS = {"baseline": 1600, "ablation": 6700, "rd": 1120, "poc": 134}

def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def key(row):
    return (row["variant"], row["company"], row["offset"], row["policy"], int(row["seed"]))

def failures(rows):
    return [r for r in rows if r["outcome"] != "term"]

def rate(rows):
    return 100 * len(failures(rows)) / len(rows)

def wilson(k, n):
    z = 1.959963984540054
    p = k/n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return f"{100*(c-h):.2f}–{100*(c+h):.2f}%"

def table(headers, data):
    return ["| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *("| " + " | ".join(map(str, r)) + " |" for r in data), ""]

def year(row):
    return int(row["year"].split()[0])

def failure_profile(rows):
    f = failures(rows)
    ys = sorted(map(year, f))
    if not ys:
        return ["—"] * 8
    q = statistics.quantiles(ys, n=4, method="inclusive") if len(ys)>1 else [ys[0]]*3
    c = Counter(r["outcome"] for r in f)
    return [ys[0], q[0], q[1], q[2], ys[-1],
            *(f"{c[o]}/{len(f)} ({100*c[o]/len(f):.1f}%)" for o in ("bankruptcy", "delisting", "acquisition"))]

def verify(path, m):
    mode, company = m["mode"], m["company"]
    if m["status"] != "PASS" or m["source_sha"] != SOURCE or company not in COMPANIES:
        raise ValueError(f"Bad provenance: {path}")
    p = path.parent / m["file"]
    if p.parent != path.parent or p.name != m["file"]:
        raise ValueError("Bad CSV filename")
    if hashlib.sha256(p.read_bytes()).hexdigest() != m["sha256"]:
        raise ValueError(f"Checksum mismatch: {p}")
    rows = read_rows(p)
    keys = set(map(key, rows))
    if len(rows) != COUNTS[mode] or len(keys) != len(rows) or m["rows"] != len(rows):
        raise ValueError(f"Bad counts/duplicates: {p}")
    if any(r["outcome"] not in OUTCOMES for r in rows):
        raise ValueError(f"Invalid outcome: {p}")
    if mode == "baseline":
        expected = {("base",company,o,b,s) for o in OFFSETS for b in POLICIES for s in range(1,201)}
    elif mode == "rd":
        expected = {(RDFIELD+v,company,o,"competent",s) for v in RATES for o in ("none","mid") for s in range(21,101)}
        if company == "tsmc": raise ValueError("Unexpected TSMC RD continuation")
    else:
        variants = {k[0] for k in keys}
        if company not in ("tsmc","umc","startup") or len(variants)!=67 or not {"__none__","__all__"} <= variants or sum(v.startswith("fixed:") for v in variants)!=43 or sum(v.startswith("window:") for v in variants)!=22:
            raise ValueError(f"Bad event variants: {p}")
        expected = {(v,company,"mid","competent",s) for v in variants for s in range(1,3 if mode=="poc" else 101)}
    if keys != expected:
        raise ValueError(f"Missing/unexpected keys: {p}")
    if mode=="baseline":
        replay = read_rows(path.parent/"repro_check.csv")
        target = {key(r):r for r in rows if r["offset"]=="mid" and int(r["seed"])<=5}
        if len(replay)!=10 or len(target)!=10 or {key(r):r for r in replay}!=target:
            raise ValueError(f"Baseline replay mismatch: {p}")
    return rows

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence", type=Path)
    ap.add_argument("--out",type=Path,required=True)
    a = ap.parse_args()
    shards = {}
    errors=[]
    manifests = sorted(a.evidence.rglob("manifest.json"))
    for p in manifests:
        try:
            m=json.loads(p.read_text())
            k=(m["mode"],m["company"])
            if k in shards: raise ValueError(f"Duplicate shard {k}")
            shards[k]=verify(p,m)
        except (OSError, ValueError, KeyError, TypeError) as e:
            errors.append(f"{p}: {e}")
    lines=["# Central night measurements — original engine (V1)", "",
           f"Source SHA: `{SOURCE}`. Failure = outcome != term. All rates are observed, not parameter recommendations.", "",
           "## Verified shard coverage", ""]
    lines+=table(["Mode","Company","Rows"],[(m,c,len(r)) for (m,c),r in sorted(shards.items())])
    if errors:
        lines+=["## Evidence errors","",*("- "+e for e in errors),""]
    lines+=["## Baseline matrix","", "Wilson 95% CI uses z=1.959963984540054; n=200 per cell. Failure-year quartiles use inclusive interpolation. Repro checks compare 10 rows per company, all fields.",""]
    for c in COMPANIES:
        rows=shards.get(("baseline",c))
        if not rows:
            lines+=[f"### {c} — missing",""];continue
        g={(o,b):[r for r in rows if r["offset"]==o and r["policy"]==b] for o in OFFSETS for b in POLICIES}
        lines+=[f"### {c}",""]
        lines+=table(["Offset","Policy","n","Failures","Rate","Wilson 95% CI"],[(o,b,len(rs),len(failures(rs)),f"{rate(rs):.2f}%",wilson(len(failures(rs)),len(rs))) for (o,b),rs in g.items()])
        base=rate(g["none","competent"])
        lines+=table(["Competent offset","Delta vs none (pp)"],[(o,f"{rate(g[o,'competent'])-base:+.2f}") for o in OFFSETS[1:]])
        lines+=table(["Competent offset","Failure n","Min","Q1","Median","Q3","Max","Bankruptcy","Delisting","Acquisition"],[(o,len(failures(g[o,"competent"])),*failure_profile(g[o,"competent"])) for o in OFFSETS])
    lines+=["### Baseline target checks",""]
    lines+=table(["Company","Competent mid rate","Mid-none pp","Target","Spam failed / 800"],[(c,f"{rate([r for r in shards['baseline',c] if r['offset']=='mid' and r['policy']=='competent']):.2f}%",f"{rate([r for r in shards['baseline',c] if r['offset']=='mid' and r['policy']=='competent'])-rate([r for r in shards['baseline',c] if r['offset']=='none' and r['policy']=='competent']):+.2f}","5–15% mid" if c=="tsmc" else "±10pp vs none",sum(r["outcome"]!="term" for r in shards["baseline",c] if r["policy"]=="spam")) for c in COMPANIES if ("baseline",c) in shards])
    lines+=["## Event ablation","", "n=100 per variant. Single-event delta >=10pp is a descriptive threshold, not a formal significance test; single-proportion standard error is at most 5pp for n=100.",""]
    strong={}
    for c in ("tsmc","umc","startup"):
        rows=shards.get(("ablation",c))
        if not rows: lines+=[f"### {c} — missing",""];continue
        groups={v:[r for r in rows if r["variant"]==v] for v in {r["variant"] for r in rows}}
        base=rate(groups["__none__"]); delta={v:rate(rs)-base for v,rs in groups.items()}
        strong[c]={v for v in delta if not v.startswith("__") and delta[v]>=10-1e-9}
        singles=sum(d for v,d in delta.items() if not v.startswith("__"))
        lines+=[f"### {c}","",f"All: {rate(groups['__all__']):.1f}%; none: {base:.1f}%; all-none: {delta['__all__']:+.1f}pp. Sum of single-event deltas: {singles:+.1f}pp; difference vs all-none: {singles-delta['__all__']:+.1f}pp.",""]
        lines+=table(["Variant","n","Failures","Rate","Delta pp","Flag"],[(v,len(groups[v]),len(failures(groups[v])),f"{rate(groups[v]):.1f}%",f"{delta[v]:+.1f}",">=10pp" if v in strong[c] else "") for v in sorted(groups,key=lambda v:(-delta[v],v))])
        lines+=["intel_audit: "+", ".join(f"{v} {delta[v]:+.1f}pp" for v in delta if v.split(":")[-1]=="intel_audit"),""]
    if len(strong)==3:
        union=set.union(*strong.values())
        lines+=["### Cross-company threshold comparison","",
                "All three: "+(", ".join(sorted(set.intersection(*strong.values()))) or "none"),""]
        lines+=table(["Only one company","Events"],[(c,", ".join(sorted(v for v in union if sum(v in s for s in strong.values())==1 and v in vs)) or "none") for c,vs in strong.items()])
    lines+=["## RD continuation coverage","", "These are only the seed 21–100 shards. Full RD report requires the original 8,960-row checkpoint and independently verified merge; never treat the continuation as the complete sweep.",""]
    lines+=table(["Company","Verified new rows"],[(c,len(shards["rd",c])) for c in COMPANIES if ("rd",c) in shards])
    counts={m:sum(len(r) for (mode,c),r in shards.items() if mode==m) for m in COUNTS}
    complete=counts["baseline"]==12800 and counts["ablation"]==20100 and counts["rd"]==7840 and not errors
    lines+=["## Status","",f"Cloud coverage: {counts['baseline']}/12800 baseline, {counts['ablation']}/20100 ablation, {counts['rd']}/7840 RD continuation. Cloud shards complete: {complete}. Original RD merge is a separate gate.",""]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"counts":counts,"complete":complete,"errors":errors}))
    return 0 if complete else 1

if __name__=="__main__":
    raise SystemExit(main())
