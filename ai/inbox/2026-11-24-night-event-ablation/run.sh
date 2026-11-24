#!/usr/bin/env bash
# Run from any directory, in a normal chipwar2026 checkout; only create files in this task's inbox.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
D="$ROOT/ai/inbox/2026-11-24-night-event-ablation/files"
mkdir -p "$D"
cd "$ROOT"
if [[ -e "$ROOT/ai/inbox/2026-11-24-night-event-ablation/report_generated.md" ]]; then
  echo "Generated report exists: refusing to overwrite." >&2
  exit 1
fi
for c in tsmc umc startup; do
  if [[ -e "$D/ablation_mid_${c}.csv" || -e "$D/summary_${c}.md" ]]; then
    echo "Existing output for $c: refusing to overwrite. Clean or move outputs explicitly before retrying." >&2
    exit 1
  fi
done
python -m pytest -q tests/test_night_tools.py
SHA="$(git rev-parse HEAD)"
START="$(date +%s)"
for c in tsmc umc startup; do
  python tools/night_event_ablation.py run --out "$D/ablation_mid_${c}.csv" --offset mid --company "$c" --seeds 1-100 --workers 0
  python tools/night_event_ablation.py summarize "$D/ablation_mid_${c}.csv" > "$D/summary_${c}.md"
done
END="$(date +%s)"
python ai/inbox/2026-11-24-night-event-ablation/generate_report.py \
  --files "$D" --out ai/inbox/2026-11-24-night-event-ablation/report_generated.md \
  --sha "$SHA" --elapsed "$((END-START)) seconds (three company runs)"

