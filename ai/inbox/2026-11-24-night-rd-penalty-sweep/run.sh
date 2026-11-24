#!/usr/bin/env bash
# Reproduction only: run from a real checkout; do not edit existing source files.
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
TASK="ai/inbox/2026-11-24-night-rd-penalty-sweep"
D="$TASK/files"
mkdir -p "$D"
git rev-parse HEAD > "$D/source.sha"
SECONDS=0
python -m pytest -q tests/test_night_tools.py 2>&1 | tee "$D/pytest.log"
python tools/night_matrix.py run --out "$D/competent.csv" --seeds 1-100 --companies all --offsets none,mid --policies competent --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35 --workers 0
python tools/night_matrix.py run --out "$D/spam.csv" --seeds 1-50 --companies all --offsets none,mid --policies spam --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35 --workers 0
python tools/night_matrix.py summarize "$D/competent.csv" "$D/spam.csv" > "$D/summary.md"
python "$TASK/analyze.py" --competent "$D/competent.csv" --spam "$D/spam.csv" > "$D/tables.md"
printf 'Elapsed wall seconds: %s\n' "$SECONDS" | tee "$D/elapsed.txt"
