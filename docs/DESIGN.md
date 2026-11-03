# Design & Roadmap

## Core loop (one quarter)

1. **Begin quarter**: generate contract offers (count scales with customer trust and market demand),
   possibly fire one historical/random event (may require a choice).
2. **Player actions** (any order, any number):
   accept offers · invest R&D in the next node · build a fab · bank loan · bond · IPO / secondary offering.
3. **Step**:
   - fabs under construction progress
   - production per node = Σ capacity × 3 × yield; contracts are served first (shortfall → penalty + trust loss),
     idle capacity sells on the spot market at a discount
   - costs: fab opex, payroll, interest, R&D (expensed), depreciation (non-cash, 20 quarters)
   - debt service (bank loans amortize, bonds are bullet)
   - yield learning curve toward a cap (95%)
   - cash < 0 → emergency loan if credit allows, otherwise distress; 2 distress quarters = bankruptcy
   - valuation update, temporary modifiers tick down

## Key mechanics

| System | Rule |
|---|---|
| Wafer price | launch price × (1 − erosion)^age_quarters, floored. Old nodes get cheap, so you have to keep advancing |
| R&D | sequential nodes. Researching **before** the historical year costs +30%/year; **after**, −5%/year (floor 50%) |
| Trust | +1/quarter per fully delivered contract (founder bonus ×1.2), −6 × shortfall ratio |
| Bank credit | limit = max(50, 0.8 × book equity); rate = base + 1% + 3% × leverage |
| Bonds | listed companies only; ≤ 1.0 × equity; 0.5% cheaper than bank |
| IPO | ≥3 of last 4 quarters profitable; up to 30% new shares; 10% discount; +15% sentiment for 4Q |
| Secondary | ≤15%, 4-quarter cooldown, −5% sentiment for 2Q |
| Valuation | (equity × P/B 1.0 + TTM profit × P/E 15) × sentiment |
| Events | `data/events.json`; dated or conditional/random; effects can be temporary (auto-revert) |

## Status: v0.2 (this commit)

- [x] Refactor Gemini's single-file prototype into a package with data-driven content
- [x] Fixed: revenue counted full fab output once **per contract** (contract volume ignored)
- [x] Event & decision system + 16 seed events
- [x] Capital markets: bank loans, bonds, IPO, secondary offerings, valuation, bankruptcy
- [x] R&D and fab construction (fabs could not be built or upgraded before)
- [x] 19-node tech tree (2µm → 2nm), 12 historical clients
- [x] Text CLI, balance bot, 14 tests

## Roadmap

| # | Item | Owner |
|---|---|---|
| 1 | ~~Events batch 1~~ merged (40 events). Part 2: 2023–2030 + speculative → `docs/handoff/GEMINI_events_part2.md` | **Gemini** → Claude review |
| 2 | ~~Balance pass v1~~ merged (ChatGPT config + Claude-smoothed tech tree + competitor tuning) | ChatGPT → Claude |
| 2b | ~~Market model v2~~ done: size-scaled offers + dividends | Claude |
| 3 | ~~Competitor AI~~ done: 6 rivals follow history with a lag, steal offers, press prices (`competitors.py`) | Claude |
| 4 | More key figures (hire/fire, bonuses), dividends, share buybacks | Claude |
| 5 | ~~Save/load + web UI~~ done: `chipwar/save.py`, `web/index.html` (Pyodide), `tools/build_web.py` | Claude |
| 6 | Chinese copywriting polish, EN localisation | ChatGPT |

### Competitors
Rivals master node N in the year given by their researched `timeline` (Gemini round 3; e.g. Samsung 16nm 2015, GF stops at 16nm), shifted by `lag_offset` from events.
Offer win chance = P / (P + Σ rival strength on that node), P = 5.0 × trust/50; being the only foundry on a node wins everything,
and if a rival is ahead of your best node, leading-edge clients discount you (×0.6). Each rival on a node cuts its wafer price ~2.3%.
`competitors.json` is the final difficulty knob: after ChatGPT's config pass, re-tune it to land in the bankruptcy band.

### Balance status (real rival timelines + 24 historical clients, competent bot, 50 seeds)
| Target | Now |
|---|---|
| Bankruptcy 5–15% | **10%** ✅ |
| 7nm reached 2017–2020 | **2018** ✅ (28nm: 2011; both match history) |
| No late-game cash snowball | survivors' median cash ~37k 億 ✅ |
| First profitable year 1989–91 | 1987 ❌ (low priority) |

**Market model v2:** offer count and offer size each scale with (operational fabs)^0.35, so a growing foundry
gets more and bigger orders sub-linearly, and listed companies pay 40% of quarterly profit as dividends.
This replaced the old fixed ~4 offers/quarter that made the economy all-or-nothing. Price sensitivity is now
gradual (wafer price ×0.82 → 67% bankrupt, ×0.86 → 33%, ×0.88 → 14%, ×0.90 → 0%), though still steep near the edge.

### Balance targets
- A competent bot reaches 7nm around 2017–2020, **not before 2016** (currently 3nm by 2018: too fast)
- Bankruptcy rate over 50 seeds: 5–15% for the naive bot (currently 0%: too forgiving)
- 1987–1994 should feel cash-tight: first profitable year ~1989–1991
- Final market cap spread should depend on decisions, not just seed

## AI content intake workflow

1. Save the raw AI output verbatim to `docs/handoff/incoming/<source>_<what>_v<N>.json`.
2. Put Claude's fact-check corrections in `..._patches.json` next to it (auditable).
3. `python tools/merge_events.py <raw> --drop-existing … --drop-incoming … --patches <patches> --dry-run`.
   The normalizer auto-fixes the common mistakes; the linter (`python -m chipwar.lint`) blocks the rest.
4. Re-run without `--dry-run`, then `pytest` + `tools/simulate.py --runs 30`.
