#!/usr/bin/env python3
"""Run the 2026-11-24 baseline handoff without editing existing project files.

Invoke from a checkout containing the original tools, e.g.:
  python ai/inbox/2026-11-24-night-baseline-matrix/run_baseline.py

Only the specified ai/inbox task folder is written. Requires the project's existing
Python environment (including pytest); no packages are installed by this script.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

TASK = '2026-11-24-night-baseline-matrix'
SOURCE_SHA = '4061c34d8971b44f4ae8364d308aca2e52eb2797'
OUTPUT = Path(__file__).resolve().parent
FILES = OUTPUT / 'files'
ROOT = OUTPUT.parents[2]
OFFSETS = ('none', 'small', 'mid', 'big')
POLICIES = ('competent', 'spam')
FAILURES = ('bankruptcy', 'delisting', 'acquisition')
SEEDS = set(range(1, 201))
Z = 1.959963984540054


def git(*args: str) -> str:
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def companies() -> list[str]:
    raw = json.loads((ROOT / 'chipwar/data/companies.json').read_text(encoding='utf-8'))
    return [r['id'] for r in (raw if isinstance(raw, list) else raw['companies'])]


def command(args: list[str], logfile: Path, *, stdout_file: Path | None = None) -> float:
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    started = time.perf_counter()
    with logfile.open('w', encoding='utf-8') as log:
        log.write('$ ' + ' '.join(args) + '\n')
        log.flush()
        if stdout_file is None:
            proc = subprocess.run(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env,
                                  check=False)
        else:
            with stdout_file.open('w', encoding='utf-8', newline='') as out:
                proc = subprocess.run(args, cwd=ROOT, stdout=out, stderr=log, env=env, check=False)
        elapsed = time.perf_counter() - started
        log.write(f'\nexit_code={proc.returncode} elapsed_s={elapsed:.3f}\n')
    if proc.returncode:
        raise RuntimeError(f'command failed (exit {proc.returncode}); see {logfile.relative_to(OUTPUT)}')
    return elapsed


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding='utf-8', newline='') as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def validate_matrix(rows: list[dict[str, str]], ids: list[str]) -> None:
    expected = len(ids) * len(OFFSETS) * len(POLICIES) * len(SEEDS)
    if len(ids) != 8:
        raise ValueError(f'expected 8 companies; found {len(ids)}: {ids}')
    if len(rows) != expected:
        raise ValueError(f'expected {expected} rows; found {len(rows)}')
    keys = set()
    for i, r in enumerate(rows, 2):
        key = (r['variant'], r['company'], r['offset'], r['policy'], int(r['seed']))
        if (r['variant'] != 'base' or r['company'] not in ids or r['offset'] not in OFFSETS
                or r['policy'] not in POLICIES or int(r['seed']) not in SEEDS):
            raise ValueError(f'unexpected job at CSV line {i}: {key!r}')
        if r['outcome'] not in (*FAILURES, 'term'):
            raise ValueError(f'unknown outcome at CSV line {i}: {r["outcome"]!r}')
        if key in keys:
            raise ValueError(f'duplicate job at CSV line {i}: {key!r}')
        keys.add(key)


def compare_repro(cols: list[str], rows: list[dict[str, str]], repro_path: Path) -> int:
    repro_cols, again = read_csv(repro_path)
    if cols != repro_cols:
        raise ValueError('reproduction CSV has different columns')
    expected = {(r['company'], r['offset'], r['policy'], r['seed']): r
                for r in rows if r['company'] == 'tsmc' and r['offset'] == 'mid'
                and 1 <= int(r['seed']) <= 5}
    if len(expected) != 10 or len(again) != 10:
        raise ValueError(f'reproduction expects 10 rows, got baseline={len(expected)}, rerun={len(again)}')
    for r in again:
        key = (r['company'], r['offset'], r['policy'], r['seed'])
        if key not in expected:
            raise ValueError(f'extra reproduction row {key!r}')
        for col in cols:
            if r[col] != expected[key][col]:
                raise ValueError(f'reproduction mismatch key={key!r}, column={col!r},'
                                 f' rerun={r[col]!r}, baseline={expected[key][col]!r}')
    return len(again)


def wilson(k: int, n: int) -> tuple[float, float]:
    if n <= 0:
        raise ValueError('Wilson interval requires n > 0')
    p = k / n
    den = 1 + Z * Z / n
    center = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return max(0, center - half), min(1, center + half)


def percent(x: float) -> str:
    return f'{100 * x:.2f}%'


def frac_pct(k: int, n: int) -> str:
    return f'{k}/{n} ({percent(k / n)})' if n else '-'


def year_of(row: dict[str, str]) -> int:
    return int(row['year'].split()[0])


def quartiles(items: list[int]) -> list[str]:
    if not items:
        return ['-'] * 5
    q1, _, q3 = statistics.quantiles(items, n=4, method='inclusive') if len(items) > 1 else (items[0], items[0], items[0])
    return [str(min(items)), f'{q1:.2f}', f'{statistics.median(items):.2f}', f'{q3:.2f}', str(max(items))]


def analysis(rows: list[dict[str, str]], ids: list[str], sha: str, branch: str,
             elapsed: dict[str, float], repro_count: int) -> str:
    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        grouped[(r['company'], r['offset'], r['policy'])].append(r)

    def failures(company: str, offset: str, policy: str) -> int:
        return sum(r['outcome'] != 'term' for r in grouped[(company, offset, policy)])

    total_elapsed = sum(elapsed.values())
    lines = [f'# {TASK} — Baseline Matrix 測量報告', '',
             f'- 原始基準工具分支：`ai/codex-night-batch`；交接時 SHA：`{SOURCE_SHA}`',
             f'- 實際執行 `git rev-parse HEAD`：`{sha}`；當下分支：`{branch}`',
             f'- UTC 完成時間：`{datetime.now(timezone.utc).isoformat(timespec="seconds")}`',
             '- 指令：`python -m pytest -q tests/test_night_tools.py -p no:cacheprovider`；'
             '`python tools/night_matrix.py run --out ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv '
             '--seeds 1-200 --companies all --offsets none,small,mid,big --policies competent,spam --workers 0`；'
             '`python tools/night_matrix.py summarize ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv`',
             f'- 局數：{len(rows):,}；每組 200 個 seed；公司 {len(ids)} × 偏移 {len(OFFSETS)} ×'
             f'機器人 {len(POLICIES)} × seed 200。',
             f'- 耗時（wall clock）：測試 {elapsed["tests"]:.2f}s、矩陣 {elapsed["matrix"]:.2f}s、'
             f'內建彙整 {elapsed["summary"]:.2f}s、重現 {elapsed["repro"]:.2f}s；'
             f'合計 {total_elapsed:.2f}s（不含報表生成）。',
             '- 失敗：`outcome != term`；三種失敗為 `bankruptcy`、`delisting`、`acquisition`。',
             '', '## A. 各公司 × 偏移 × 機器人的失敗率與 Wilson 95% CI', '',
             '算式：`p = k/n`；`d = 1 + z²/n`；`center = (p + z²/(2n))/d`；'
             '`half = z·sqrt[p(1−p)/n + z²/(4n²)]/d`；'
             '`CI = [center−half, center+half]`，`z = 1.9599639845`。'
             ' 其中 `k = 非 term 局數`，`n = 該組總局數 (200)`。', '',
             '| 公司 | 偏移 | 機器人 | 失敗 k/n | 失敗率 | Wilson 95% CI |',
             '|---|---|---|---:|---:|---|']
    for company in ids:
        for offset in OFFSETS:
            for policy in POLICIES:
                rs = grouped[(company, offset, policy)]
                k, n = failures(company, offset, policy), len(rs)
                lo, hi = wilson(k, n)
                lines.append(f'| {company} | {offset} | {policy} | {k}/{n} | {percent(k/n)} | '
                             f'[{percent(lo)}, {percent(hi)}] |')
    lines += ['', '## B. 稱職機器人相對 none 的失敗率差（百分點）', '',
              '算式：`Δ(X) = 100 × [k(X)/n(X) − k(none)/n(none)] pp`；'
              '每組 n(X) = n(none) = 200；`X = small, mid, big`。', '',
              '| 公司 | 偏移 X | X 失敗 | none 失敗 | Δ (pp) |',
              '|---|---|---:|---:|---:|']
    for company in ids:
        kn = failures(company, 'none', 'competent')
        for off in OFFSETS[1:]:
            kx = failures(company, off, 'competent')
            delta = 100 * (kx / 200 - kn / 200)
            lines.append(f'| {company} | {off} | {kx}/200 | {kn}/200 | {delta:+.2f} |')

    lines += ['', '## C. 目標對照（是／否與算式，不作調參結論）', '',
              '| 檢查對象 | 算式／樣本數 | 是否符合 |', '|---|---|:---:|']
    tmid = failures('tsmc', 'mid', 'competent')
    lines.append(f'| tsmc，competent，mid 失敗率在 5%～15% | '
                 f'{tmid}/200 = {percent(tmid/200)}；`5 ≤ 100×{tmid}/200 ≤ 15` | '
                 f'{"是" if 5 <= 100*tmid/200 <= 15 else "否"} |')
    for company in ids:
        if company == 'tsmc':
            continue
        mid, none = failures(company, 'mid', 'competent'), failures(company, 'none', 'competent')
        delta = 100 * (mid / 200 - none / 200)
        lines.append(f'| {company}，competent，mid−none 在 ±10pp 內 | '
                     f'`100×({mid}/200−{none}/200)={delta:+.2f}pp`；`abs(Δ)≤10` | '
                     f'{"是" if abs(delta) <= 10 + 1e-10 else "否"} |')
    for company in ids:
        for off in OFFSETS:
            k = failures(company, off, 'spam')
            lines.append(f'| {company}，spam，{off} 仍有失敗 | `{k}/200 > 0` | '
                         f'{"是" if k > 0 else "否"} |')

    lines += ['', '## D. 稱職機器人失敗年份與三種失敗類型', '',
              '只納入 `policy=competent` 且 `outcome!=term` 的局；年份取 `year` 的西元年，'
              'Q1/Q3 使用 `statistics.quantiles(n=4, method="inclusive")`（含端點線性插值），'
              '中位用 `statistics.median`。類型占比以同組失敗局數 `f` 為分母，`占比 = 類型局數/f`；'
              '沒有失敗局時四分位與占比顯示 `-`。', '',
              '| 範圍 | 偏移 | 失敗局數 f | 最小 | Q1 | 中位 | Q3 | 最大 | 破產 | 下市 | 併購 |',
              '|---|---|---:|---:|---:|---:|---:|---:|---|---|---|']
    for company in (None, *ids):
        for off in OFFSETS:
            if company is None:
                selection = [r for cid in ids for r in grouped[(cid, off, 'competent')]
                             if r['outcome'] != 'term']
                title = '全部 8 家合併'
            else:
                selection = [r for r in grouped[(company, off, 'competent')] if r['outcome'] != 'term']
                title = company
            f = len(selection)
            qs = quartiles([year_of(r) for r in selection])
            cnt = Counter(r['outcome'] for r in selection)
            share = [frac_pct(cnt[x], f) for x in FAILURES]
            lines.append('| ' + ' | '.join([title, off, str(f), *qs, *share]) + ' |')

    all_competent = [r for r in rows if r['policy'] == 'competent']
    all_spam = [r for r in rows if r['policy'] == 'spam']
    nf = sum(r['outcome'] != 'term' for r in all_competent)
    sf = sum(r['outcome'] != 'term' for r in all_spam)
    offset_counts = [(o, sum(r['outcome'] != 'term' and r['offset'] == o for r in all_competent))
                     for o in OFFSETS]
    max_off, max_f = max(offset_counts, key=lambda x: x[1])
    delta_list = [(cid, 100 * (failures(cid, 'mid', 'competent') - failures(cid, 'none', 'competent')) / 200)
                  for cid in ids if cid != 'tsmc']
    farthest, max_delta = max(delta_list, key=lambda x: abs(x[1]))
    end_kinds = Counter(r['outcome'] for r in rows)
    lines += ['', '## 重現性檢查', '',
              f'- 台積電 `tsmc`，`mid`，seed 1～5，`competent` 與 `spam`：'
              f'{repro_count}/{repro_count} 列逐欄一致，差異 0 欄。',
              '- 逐欄比較範圍：`variant,company,offset,policy,seed,outcome,end,year,node,mcap,cash,first_profit,0.18um,28nm,7nm`。',
              '', '## 觀察到的事實（數據描述）', '',
              f'1. 稱職機器人全體失敗 {nf}/{len(all_competent)}（{percent(nf/len(all_competent))}）；'
              f'擺爛機器人全體失敗 {sf}/{len(all_spam)}（{percent(sf/len(all_spam))}）。',
              f'2. 台積電 `mid`、稱職機器人失敗 {tmid}/200（{percent(tmid/200)}）。',
              f'3. 其餘七家公司中，`mid−none` 絕對差距最大的是 {farthest}，'
              f'差距 {max_delta:+.2f}pp（單組 n=200）。',
              f'4. 四種偏移合併 8 家公司的稱職機器人中，失敗局數最多的偏移是 {max_off}，'
              f'{max_f}/1600。',
              '5. 全矩陣結局計數：' + '；'.join(f'{k}={end_kinds[k]}' for k in ('term', *FAILURES)) + '。',
              '', '## 原始檔與核對', '',
              '- `files/matrix.csv`：12,800 局原始 CSV（含標頭）。',
              '- `files/summary.md`：原工具 `summarize` 的輸出。',
              '- `files/repro_check.csv`：台積電 mid、seed 1～5、兩種機器人重跑證據。',
              '- `files/test_night_tools.log`、`files/matrix_run.log`、`files/summary_run.log`、'
              '`files/repro_run.log`：各命令與結束碼、耗時。', '']
    return '\n'.join(lines)


def print_report_header(status: str, completed: list[str], missing: list[str], attachments: list[str]) -> str:
    return '\n'.join(['=== 回報 ===', f'任務: {TASK}', '代理: codex', '回合: 1', f'狀態: {status}',
                      '完成項目: ' + ('；'.join(completed) if completed else '無'),
                      '未完成或不確定: ' + ('；'.join(missing) if missing else '無'),
                      '需要審查的地方: 原始 CSV 完整性、算式與重現性、來源 SHA 是否符合審查版本',
                      '來源數: 0',
                      '附檔: ' + ('、'.join(attachments) if attachments else '無'),
                      '=== 回報結束 ===', ''])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analyze-only', action='store_true',
                        help='only validate and summarize already-generated CSV files (no simulation)')
    args = parser.parse_args()
    if not (ROOT / 'tools/night_matrix.py').is_file():
        raise SystemExit(f'missing repository tools in {ROOT}; run this script inside the repository')
    FILES.mkdir(parents=True, exist_ok=True)
    elapsed: dict[str, float] = {}
    completed: list[str] = []
    sha, branch = git('rev-parse', 'HEAD'), git('branch', '--show-current')
    csv_path = FILES / 'matrix.csv'
    repro_path = FILES / 'repro_check.csv'
    try:
        if not args.analyze_only:
            elapsed['tests'] = command([sys.executable, '-m', 'pytest', '-q', 'tests/test_night_tools.py',
                                        '-p', 'no:cacheprovider'], FILES / 'test_night_tools.log')
            completed.append('night_tools pytest 前置檢查通過')
            elapsed['matrix'] = command([sys.executable, 'tools/night_matrix.py', 'run', '--out',
                                         str(csv_path.relative_to(ROOT)), '--seeds', '1-200',
                                         '--companies', 'all', '--offsets', ','.join(OFFSETS),
                                         '--policies', ','.join(POLICIES), '--workers', '0'],
                                        FILES / 'matrix_run.log')
            completed.append('完成 --workers 0 全矩陣')
            elapsed['summary'] = command([sys.executable, 'tools/night_matrix.py', 'summarize',
                                          str(csv_path.relative_to(ROOT))], FILES / 'summary_run.log',
                                         stdout_file=FILES / 'summary.md')
            completed.append('原生工具彙整 summary.md')
            elapsed['repro'] = command([sys.executable, 'tools/night_matrix.py', 'run', '--out',
                                        str(repro_path.relative_to(ROOT)), '--seeds', '1-5',
                                        '--companies', 'tsmc', '--offsets', 'mid',
                                        '--policies', ','.join(POLICIES), '--workers', '0'],
                                       FILES / 'repro_run.log')
        else:
            elapsed = dict.fromkeys(('tests', 'matrix', 'summary', 'repro'), 0.0)
        cols, rows = read_csv(csv_path)
        ids = companies()
        validate_matrix(rows, ids)
        completed.append(f'CSV {len(rows)} 列有效且無重複')
        check_count = compare_repro(cols, rows, repro_path)
        completed.append(f'重現性 {check_count}/{check_count} 列、逐欄相同')
        body = analysis(rows, ids, sha, branch, elapsed, check_count)
        attachments = ['report.md', 'files/matrix.csv', 'files/summary.md', 'files/repro_check.csv']
        preface = print_report_header('完成', completed, [], attachments)
        report_path = OUTPUT / 'report.md'
        if report_path.exists():
            raise FileExistsError('refuse to overwrite existing report.md')
        report_path.write_text(preface + '\n' + body, encoding='utf-8')
        print('Report:', report_path, 'rows:', len(rows), 'sha:', sha)
        return 0
    except Exception as ex:
        # Do not fabricate or overwrite the requested report/data on a failed run.
        print(f'INCOMPLETE: {type(ex).__name__}: {ex}', file=sys.stderr)
        note = OUTPUT / 'run-failed.txt'
        if not note.exists():
            note.write_text(f'commit={sha}\nbranch={branch}\nerror={type(ex).__name__}: {ex}\n'
                            f'completed={completed}\n', encoding='utf-8')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())