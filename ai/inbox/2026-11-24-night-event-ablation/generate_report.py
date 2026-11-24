"""Render the handoff's event-ablation tables from validated raw CSVs (stdlib only).

Run after all three ablation_mid_*.csv files exist. No game settings are changed.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
from collections import defaultdict
from pathlib import Path

COMPANIES = ("tsmc", "umc", "startup")
SEEDS = set(range(1, 101))
REQUIRED = {"__all__", "__none__"}


def load_company(path: Path, company: str) -> dict[str, dict[str, int]]:
    if not path.is_file():
        raise ValueError(f"missing CSV: {path}")
    samples: dict[str, dict[int, bool]] = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required_fields = {"variant", "company", "offset", "policy", "seed", "outcome", "year"}
        if not required_fields.issubset(set(reader.fieldnames or ())):
            raise ValueError(f"missing CSV fields: {path}")
        for rownum, row in enumerate(reader, start=2):
            if row["company"] != company or row["offset"] != "mid" or row["policy"] != "competent":
                raise ValueError(f"unexpected parameters at {path}:{rownum}")
            variant = row["variant"]
            try:
                seed = int(row["seed"])
            except (ValueError, TypeError):
                raise ValueError(f"bad seed at {path}:{rownum}") from None
            if seed not in SEEDS or seed in samples[variant]:
                raise ValueError(f"duplicate/out-of-range seed at {path}:{rownum}")
            samples[variant][seed] = row["outcome"] != "term"
    variants = set(samples)
    fixed = {v for v in variants if v.startswith("fixed:")}
    window = {v for v in variants if v.startswith("window:")}
    if len(variants) != 67 or len(fixed) != 43 or len(window) != 22 or variants != REQUIRED | fixed | window:
        raise ValueError(f"unexpected variant grid in {path}: total={len(variants)}, fixed={len(fixed)}, window={len(window)}")
    bad = [v for v, by_seed in samples.items() if set(by_seed) != SEEDS]
    if bad:
        raise ValueError(f"incomplete seeds in {path}: {bad[:5]}")
    return {v: {"n": len(by_seed), "fail": sum(by_seed.values())} for v, by_seed in samples.items()}


def source_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown (no local git checkout)"


def fmt_signed(n: int) -> str:
    return f"{n:+d}"


def make_report(data: dict[str, dict[str, dict[str, int]]], sha: str, elapsed: str) -> str:
    first = set(data[COMPANIES[0]])
    if any(set(data[c]) != first for c in COMPANIES):
        raise ValueError("variant identifiers differ across companies")
    events = sorted(v for v in first if v not in REQUIRED)
    bases = {c: data[c]["__none__"]["fail"] for c in COMPANIES}
    increases = {c: {v for v in events if data[c][v]["fail"] - bases[c] >= 10} for c in COMPANIES}
    common = sorted(set.intersection(*(increases[c] for c in COMPANIES)))
    unique = {c: sorted(v for v in increases[c] if sum(v in increases[k] for k in COMPANIES) == 1) for c in COMPANIES}
    lines = [
        "# 2026-11-24 night event ablation — 實測報告", "",
        f"- 來源 commit SHA：`{sha}`", f"- 總耗時：{elapsed}",
        "- 條件：`--offset mid --policy competent --seeds 1-100 --workers 0`；節點軸關閉", 
        "- 每家公司 67 × 100 = 6,700 局；三家公司總共 20,100 局（均已通過完整性檢查）",
        "- 失敗：`outcome != term`；`pp` 為百分點，相對 `__none__`", 
        "- 門檻：增加 **≥ 10 pp**。當 n=100，單一失敗率標準誤約 5 pp；10 pp 約為兩個標準誤，僅作標記門檻。", "",
    ]
    for c in COMPANIES:
        rows = data[c]
        base = bases[c]
        ranked = sorted(rows, key=lambda v: (-(rows[v]["fail"] - base), v))
        lines += [f"## {c}：67 變體排名（含 `__all__`、`__none__`）", "",
                  "| 排名 | 變體 | n | 失敗數 | 失敗率 | vs `__none__` (pp) | ≥ 10 pp |",
                  "|---:|---|---:|---:|---:|---:|:---:|"]
        for rank, v in enumerate(ranked, start=1):
            n = rows[v]["n"]
            fail = rows[v]["fail"]
            delta = fail - base
            mark = "**是**" if v in increases[c] else "—"
            lines.append(f"| {rank} | `{v}` | {n} | {fail} | {fail/n*100:.0f}% | {fmt_signed(delta)} | {mark} |")
        lines.append("")

    lines += ["## 跨公司 ≥ 10 pp 的事件", "",
              "**三家公司皆達門檻**", "",
              "| 事件 | tsmc (pp) | umc (pp) | startup (pp) |",
              "|---|---:|---:|---:|"]
    for v in common:
        lines.append(f"| `{v}` | {fmt_signed(data['tsmc'][v]['fail']-bases['tsmc'])} | "
                     f"{fmt_signed(data['umc'][v]['fail']-bases['umc'])} | "
                     f"{fmt_signed(data['startup'][v]['fail']-bases['startup'])} |")
    if not common:
        lines.append("| （無） | — | — | — |")
    lines += ["", "**僅一家達門檻**", "", "| 公司 | 事件 | 失敗率增加 (pp) |", "|---|---|---:|"]
    found = 0
    for c in COMPANIES:
        for v in unique[c]:
            found += 1
            lines.append(f"| {c} | `{v}` | {fmt_signed(data[c][v]['fail'] - bases[c])} |")
    if not found:
        lines.append("| （無） | — | — |")
    lines += ["", "## `__all__` / `__none__` / 單一事件增加量總和", "",
              "| 公司 | `__none__` 失敗率 | `__all__` 失敗率 | `__all__ - __none__` (pp) | 單一事件增加量總和 (pp) | 總和 − (`__all__ - __none__`) (pp) |",
              "|---|---:|---:|---:|---:|---:|"]
    for c in COMPANIES:
        all_f = data[c]["__all__"]["fail"]
        base = bases[c]
        delta = all_f - base
        combined = sum(data[c][v]["fail"] - base for v in events)
        lines.append(f"| {c} | {base}% | {all_f}% | {fmt_signed(delta)} | {fmt_signed(combined)} | {fmt_signed(combined-delta)} |")
    lines += ["", "## `intel_audit`", "",
              "| 公司 | 變體 | n | 失敗數 | 失敗率 | 相對 `__none__` (pp) |",
              "|---|---|---:|---:|---:|---:|"]
    suspects = sorted(v for v in events if v.split(":", 1)[-1] == "intel_audit")
    for c in COMPANIES:
        for v in suspects:
            row = data[c][v]
            lines.append(f"| {c} | `{v}` | {row['n']} | {row['fail']} | {row['fail']}% | {fmt_signed(row['fail']-bases[c])} |")
    if not suspects:
        lines.append("| （輸入變體中無 `intel_audit`） | — | — | — | — | — |")
    lines += ["", "## 數據觀察（僅數字）", "",
              "| 公司 | ≥ 10 pp 事件數 | 最大單一事件增加 (pp) | 最小單一事件增加 (pp) |",
              "|---|---:|---:|---:|"]
    for c in COMPANIES:
        deltas = [data[c][v]["fail"] - bases[c] for v in events]
        lines.append(f"| {c} | {len(increases[c])} | {fmt_signed(max(deltas))} | {fmt_signed(min(deltas))} |")
    lines += ["", "**來源檔案**：`files/ablation_mid_tsmc.csv`、`files/ablation_mid_umc.csv`、`files/ablation_mid_startup.csv`，以及各自 `summary_*.md`。", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", type=Path, default=Path(__file__).resolve().parent / "files")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "report.md")
    parser.add_argument("--sha", default=None)
    parser.add_argument("--elapsed", default="not supplied")
    args = parser.parse_args()
    data = {c: load_company(args.files / f"ablation_mid_{c}.csv", c) for c in COMPANIES}
    text = make_report(data, args.sha or source_sha(), args.elapsed)
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote validated report: {args.out}")


if __name__ == "__main__":
    main()

