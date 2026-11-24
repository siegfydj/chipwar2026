# 2026-11-24 night RD early-penalty sweep — partial execution report

**Status:** PARTIAL / measurements not executed. **Do not use this report as game-balance evidence.**

## Provenance and execution

- Repository: `siegfydj/chipwar2026`.
- Tested source revision intended for the sweep: `4061c34d8971b44f4ae8364d308aca2e52eb2797` on `ai/codex-night-batch` (read from GitHub branch metadata).
- Expected grid: 7 values of `rd_early_penalty_per_year` (0.00, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35), eight companies, offsets `none,mid`; competent seeds 1–100 and spam seeds 1–50.
- Expected total: competent = 7 × 8 × 2 × 100 = **11,200** games; spam = 7 × 8 × 2 × 50 = **5,600** games; **16,800** total.
- Actual tests: **NOT RUN** (`python -m pytest -q tests/test_night_tools.py` could not run against the project).
- Actual game simulations: **0**. Elapsed time for simulations: **N/A**.
- Baseline 0.35 consistency check: **NOT RUN**.
- Original outputs `files/competent.csv`, `files/spam.csv`, `files/summary.md`: **NOT PRODUCED**.

## Blocker

The connected GitHub API can read and write repository files, but the available execution container does not contain a checkout of this private repository and cannot resolve `github.com` for `git clone` (`fatal: unable to access ... Could not resolve host: github.com`). The existing Actions workflows do not provide a sweep runner. No game outcomes were inferred or fabricated. **No existing repository files, including `chipwar/data/config.json`, were modified.**

## A. TSMC competent failure rate (none and mid)

**NOT MEASURED.** Each coefficient requires 100 samples for each offset. Formula: `failures / 100`, where `failures = count(outcome != 'term')`.

## B. Other seven companies' competent failure-rate delta

**NOT MEASURED.** For each coefficient and company: `delta_pp = 100 * (mid_failures/100 - none_failures/100)`. The largest absolute delta and all ties must be reported, based on actual CSVs.

## C. Spam failure rates (none and mid)

**NOT MEASURED.** For each coefficient and offset, the pooled eight-company rate is `failures / 400` (50 seeds × 8 companies).

## D. Three target comparisons

**UNDETERMINED — actual CSV is required.**

- TSMC competent mid: `5% <= mid_failures/100 <= 15%`.
- Each of the other seven companies: `abs(100 * (mid_failures/100 - none_failures/100)) <= 10 pp`.
- Spam still experiences failures: check `none_failures > 0` and `mid_failures > 0` across the eight companies. The design document gives no numerical spam failure-rate cutoff; this interpretation needs review.

## E. Median failure year (competent / mid / each company)

**NOT MEASURED.** Median of the calendar years among `outcome != 'term'` cases; report failure sample count; when there are no failures, mark N/A.

## Observations

No measured observations can be stated until the two game CSVs exist. No coefficient value is recommended or selected.

## Reproduction support (new files only)

- `run.sh`: exact two sweeps with `--workers 0`, test gate, and original Markdown summary; writes all outputs into `files/`.
- `analyze.py`: validates the complete 16,800-row grid, compares coefficient 0.35 with a baseline CSV (or one direct `simulate.run` when baseline absent), and prints tables A–E and four strictly data-derived observations to `files/tables.md`.
- `analyze.py` was syntax checked and exercised with **synthetic** CSV input to check parsing, counts and aggregation only. Synthetic rows are not included as experiment evidence.

To reproduce from a genuine repository checkout, run `bash ai/inbox/2026-11-24-night-rd-penalty-sweep/run.sh`. Only measured outputs from that checkout should replace this incomplete report.
