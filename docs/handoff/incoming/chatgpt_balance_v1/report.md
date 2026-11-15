# chipwar2026 — Balance Pass Report

## Scope

Changed only:
- `chipwar/data/config.json`
- `chipwar/data/tech_nodes.json`

No `.py` files were modified. Units follow `chipwar/models.py`: money 億, capacity K wafers/month, wafer price 萬/wafer.

## Results

### 50-seed summary

| Metric | Original | Tuned |
|---|---:|---:|
| Bankruptcies | 0/50 | 5/50 (10%) |
| Median market cap | 341,531 | 270,941 |
| Final-node set | `['2nm']` | `['0.13um', '10nm', '16nm', '28nm', '2nm']` |
| Median final cash | Not recorded in original baseline run | 46,969 億 |
| Maximum final cash | Not recorded in original baseline run | 96,364 億 |
| Median first profitable year | 1989 (seed 3 baseline) | 1989 (50-seed median) |

**Measurement caveat:** the original `python tools/simulate.py --runs 50` completed and produced the original result above. With the tuned data, the same command currently aborts because of an existing bot/event edge case (details below). Tuned 50-seed results were therefore collected using the same heuristic bot policy with one test-harness-only safeguard: if an event has no affordable choices, the harness skips that event rather than selecting an invalid choice. No project source file was changed for this measurement.

### Bot milestones

Years below are calendar years of the quarter in which the node became the bot's current node (not the following year after Q4 rollover).

| Milestone | Original, seed 3 | Tuned, seed 3 | Tuned 50-seed median |
|---|---:|---:|---:|
| 0.18µm | 1997 | 2001 | 2000 |
| 28nm | 2007 | 2014 | 2012 |
| 7nm | 2014 | 2020 | 2018 |

Seed 3's first profitable full calendar year moved from 1989 to 1990. Across the tuned 50 seeds, the median first profitable year was 1989 (distribution: 1987: 11 runs; 1988: 5; 1989: 21; 1990: 13).

Seed 3 year-end cash (億) in the late game:

| Year | Cash |
|---|---:|
| 2025 | 989 |
| 2026 | 3,459 |
| 2027 | 3,609 |
| 2028 | 9,685 |
| 2029 | 6,727 |
| 2030 | 15,500 |

## What changed and why

### `config.json`

- Starting cash reduced from 150 to 125 億 to make the opening materially tighter.
- `opex_rate` raised from 0.02 to 0.032 to put pressure on early operations and reduce late-game free cash accumulation.
- `spot_fill` set to 0.55 and `spot_discount` to 0.68. This limits easy spot-market monetization while leaving the business viable; a more aggressive reduction caused near-universal bankruptcies in the test batch.
- `rd_early_penalty_per_year` increased from 0.30 to 0.35, making research ahead of the historical year more expensive.

### `tech_nodes.json`

- Baseline R&D costs were increased by 35% overall to slow the overly fast technology ladder.
- R&D costs for 16nm and 10nm use a lower multiplier (0.7 × the 1.35 baseline), and 7nm uses 0.35 × the 1.35 baseline. This compensates for the late-node cash/research bottleneck and places the 7nm milestone in the target window without making the whole ladder too fast.
- 7nm fab cost changed from 3,500 to 3,000 億, exactly 30× the 1987 2µm fab cost of 100 億.
- Wafer prices from 16nm onward were reshaped to keep leading-edge prices believable rather than allowing later nodes to compound without limit: 7nm is 110.88 萬/wafer (15.84× the 2µm starting price); 5nm, 3nm and 2nm are held around 18–20× the 2µm price.

## Test results and code suggestions

- `python -m pytest -q`: **14 passed**.
- `python tools/simulate.py --seed 3`: with tuned JSON, aborts at the existing event-selection bug.
- `python tools/simulate.py --runs 50`: with tuned JSON, aborts at the same bug; tuned summary above uses the test-harness safeguard described earlier.

### Suggested code fix for Claude

In `tools/simulate.py`, `bot_turn()` currently does:

```python
ok = ev.available_choices(g, g.pending_event)
g.resolve_event(ok.index(True) if True in ok else 0)
```

When `ok == [False, False]`, the fallback `0` is still invalid and `resolve_event()` raises `ActionError`. Recommended fix: add a deliberate no-op/decline path for events with no affordable choices (ideally a proper event-dismiss action or a no-cost fallback choice); at minimum, make the simulation bot skip such an event safely. This is a bot/event-handling robustness issue, not a balance-data issue.

## Conclusion

The tuned data reaches the target 7nm timing (50-seed median 2018; seed 3 in 2020), produces a 10% bankruptcy rate in the adjusted test harness, and moves the opening profitability window to approximately 1989–1990. Late-game cash is materially lower than the original seed-3 baseline (15,500 億 vs 80,005 億 in 2030). The remaining blocker to reproducing the 50-seed result with the exact CLI command is the event-selection edge case above.
