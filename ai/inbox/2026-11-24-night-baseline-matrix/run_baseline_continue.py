#!/usr/bin/env python3
"""Continuation runner for the original 12,800-game handoff.

The first draft PR already includes report.md, which must not be overwritten.
This continuation creates only NEW files in the task's files/ folder plus a new
report_completed.md. It rejects every would-overwrite path before starting.

Run in a fresh checkout of the draft-PR branch, from repository root:
    python ai/inbox/2026-11-24-night-baseline-matrix/run_baseline_continue.py

Requires only the repository's existing Python runtime + pytest (no installs).
All game executions use the original tools/night_matrix.py with --workers 0.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import run_baseline as baseline

ROOT = baseline.ROOT
OUTPUT = baseline.OUTPUT
FILES = OUTPUT / 'files'
SOURCE_SHA = baseline.SOURCE_SHA
REPORT = OUTPUT / 'report_completed.md'
LOGS = {
    'tests': FILES / 'test_night_tools.log',
    'matrix': FILES / 'matrix_run.log',
    'summary': FILES / 'summary_run.log',
    'repro': FILES / 'repro_run.log',
}
MATRIX = FILES / 'matrix.csv'
SUMMARY = FILES / 'summary.md'
REPRO = FILES / 'repro_check.csv'
INCOMPLETE = OUTPUT / 'run_incomplete_continue.md'


def ensure_new_paths() -> None:
    # GitHub PR #118 already has report.md: do not modify it.
    to_create = [REPORT, INCOMPLETE, MATRIX, SUMMARY, REPRO, *LOGS.values()]
    existing = [str(p.relative_to(ROOT)) for p in to_create if p.exists()]
    if existing:
        raise FileExistsError('The following files already exist. Refusing to overwrite: '
                              + ', '.join(existing))
    if not (ROOT / 'tests/test_night_tools.py').is_file():
        raise FileNotFoundError('checkout is missing tests/test_night_tools.py')
    if not (ROOT / 'tools/night_matrix.py').is_file():
        raise FileNotFoundError('checkout is missing tools/night_matrix.py')
    if not (ROOT / 'chipwar/data/companies.json').is_file():
        raise FileNotFoundError('checkout is missing chipwar/data/companies.json')


def verified_sha() -> tuple[str, str]:
    sha, branch = baseline.git('rev-parse', 'HEAD'), baseline.git('branch', '--show-current')
    if not branch:
        raise RuntimeError('detached HEAD, please checkout the intended branch first')
    rc = subprocess.run(['git', 'merge-base', '--is-ancestor', SOURCE_SHA, 'HEAD'],
                        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if rc.returncode:
        raise RuntimeError('HEAD does not descend from original handoff SHA ' + SOURCE_SHA)
    # Check that the source files did not change after the source SHA; a docs-only
    # branch update is acceptable, but changed simulation inputs are not.
    paths = ['chipwar', 'tools/night_matrix.py', 'tools/simulate.py', 'tools/sweep.py',
             'tests/test_night_tools.py']
    diff = subprocess.check_output(['git', 'diff', '--name-only', SOURCE_SHA, 'HEAD', '--', *paths],
                                   cwd=ROOT, text=True).strip()
    if diff:
        raise RuntimeError('source/game files changed since original handoff: ' + diff)
    dirty = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no', '--',
                                     *paths], cwd=ROOT, text=True).strip()
    if dirty:
        raise RuntimeError('working tree has modifications to simulation inputs: ' + dirty)
    return sha, branch


def run_new(command: list[str], log: Path, *, out: Path | None = None) -> float:
    started = time.monotonic()
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    # Exclusive creation for logs. Game program itself writes CSV under FILES,
    # preflight verified it did not exist, and no other task shares this output.
    with log.open('x', encoding='utf-8') as err:
        err.write('$ ' + ' '.join(command) + '\n')
        err.flush()
        if out is None:
            proc = subprocess.run(command, cwd=ROOT, env=env, stdout=err,
                                  stderr=subprocess.STDOUT, check=False)
        else:
            with out.open('x', encoding='utf-8', newline='') as stream:
                proc = subprocess.run(command, cwd=ROOT, env=env, stdout=stream,
                                      stderr=err, check=False)
        elapsed = time.monotonic() - started
        err.write(f'\nexit_code={proc.returncode} elapsed_s={elapsed:.3f}\n')
        err.flush()
    if proc.returncode:
        raise RuntimeError(f'command returned {proc.returncode}; log={log.relative_to(ROOT)}')
    return elapsed


def compare_strict(columns: list[str], original: list[dict[str, str]]) -> int:
    repro_cols, rerun = baseline.read_csv(REPRO)
    if columns != repro_cols:
        raise RuntimeError('reproduction has different CSV headers')
    keys = [(row['company'], row['offset'], row['policy'], row['seed']) for row in rerun]
    if len(keys) != len(set(keys)):
        raise RuntimeError('reproduction contains duplicate game keys')
    return baseline.compare_repro(columns, original, REPRO)


def main() -> int:
    try:
        ensure_new_paths()
        sha, branch = verified_sha()
    except Exception as ex:
        print(f'PRECHECK BLOCKED: {type(ex).__name__}: {ex}', file=sys.stderr)
        return 1

    FILES.mkdir(parents=True, exist_ok=True)
    durations: dict[str, float] = {}
    completed: list[str] = []
    started = time.monotonic()
    print('Source HEAD:', sha, '| branch:', branch, '| CPUs:', os.cpu_count(), flush=True)
    print('Only creating new paths under', OUTPUT, flush=True)
    try:
        durations['tests'] = run_new([sys.executable, '-m', 'pytest', '-q',
                                      'tests/test_night_tools.py', '-p', 'no:cacheprovider'],
                                     LOGS['tests'])
        completed.append('前置測試通過')
        durations['matrix'] = run_new([sys.executable, 'tools/night_matrix.py', 'run',
                                       '--out', str(MATRIX.relative_to(ROOT)),
                                       '--seeds', '1-200', '--companies', 'all',
                                       '--offsets', 'none,small,mid,big',
                                       '--policies', 'competent,spam', '--workers', '0'],
                                      LOGS['matrix'])
        completed.append('12,800 局矩陣已執行')
        durations['summary'] = run_new([sys.executable, 'tools/night_matrix.py', 'summarize',
                                        str(MATRIX.relative_to(ROOT))], LOGS['summary'], out=SUMMARY)
        completed.append('內建工具的彙整已產生')
        durations['repro'] = run_new([sys.executable, 'tools/night_matrix.py', 'run',
                                      '--out', str(REPRO.relative_to(ROOT)), '--seeds', '1-5',
                                      '--companies', 'tsmc', '--offsets', 'mid',
                                      '--policies', 'competent,spam', '--workers', '0'], LOGS['repro'])
        columns, rows = baseline.read_csv(MATRIX)
        company_ids = baseline.companies()
        baseline.validate_matrix(rows, company_ids)
        completed.append(f'{len(rows)} 列格式、鍵值及結局通過檢核')
        if not SUMMARY.read_text(encoding='utf-8').strip():
            raise ValueError('summary.md is empty')
        summary_rows = [line for line in SUMMARY.read_text(encoding='utf-8').splitlines()
                        if line.startswith('| base |')]
        if len(summary_rows) != 64:
            raise ValueError(f'expected 64 summary groups, found {len(summary_rows)}')
        count = compare_strict(columns, rows)
        completed.append(f'重現性逐欄一致 {count}/{count} 列')
        if baseline.git('rev-parse', 'HEAD') != sha:
            raise RuntimeError('HEAD changed during run')
        # Non-checkout, transient Python cache is disabled. Assert no tracked
        # game implementation file has changed during the measurement.
        dirty = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no',
                                         '--', 'chipwar', 'tests', 'tools', 'docs', 'REQUIREMENTS.md',
                                         'web'], cwd=ROOT, text=True).strip()
        if dirty:
            raise RuntimeError('tracked code/data changed during measurement: ' + dirty)
        body = baseline.analysis(rows, company_ids, sha, branch, durations, count)
        elapsed = time.monotonic() - started
        header = baseline.print_report_header('完成', completed, [],
                                              ['report_completed.md', 'files/matrix.csv',
                                               'files/summary.md', 'files/repro_check.csv'])
        details = f'\n- 執行器：run_baseline_continue.py；CPU 數：{os.cpu_count()}；整體時間：約 {elapsed:.2f}s。\n'
        with REPORT.open('x', encoding='utf-8') as out:
            out.write(header + '\n' + body + details)
        print('COMPLETE:', REPORT, 'rows=', len(rows), 'elapsed_s=', round(elapsed, 3), flush=True)
        return 0
    except Exception as ex:
        detail = f'執行 HEAD: `{sha}`；branch: `{branch}`\n'
        detail += f'已完成: {completed}\n未完成原因: {type(ex).__name__}: {ex}\n'
        try:
            with INCOMPLETE.open('x', encoding='utf-8') as out:
                out.write('# 夜間矩陣執行未完成（不可當成統計結果）\n\n' + detail)
        except FileExistsError:
            pass
        print('INCOMPLETE:', detail, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
