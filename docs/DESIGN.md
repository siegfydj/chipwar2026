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
| 7 | ~~Tech tree + playable companies~~ done (Gemini round 5 data, Claude-curated): `chipwar/techtree.py`, `data/tech_tree.json`, `data/companies.json` | Gemini → Claude |

### Tech tree (Gemini round 5)
48 techs in a DAG: the 19 process nodes (`kind: node`, same ids as `tech_nodes.json`, whose years and costs they use)
plus 29 enablers (milestones, process modules, lithography, wafer sizes, packaging). A tech can be researched once all its
`requires` are done; several are usually open at once and the player picks one. Cost = node `rd_cost × 0.95`, or
enabler `rd_cost_rel × rd_cost(anchor node) × 0.8` (anchor = earliest node that needs it), times the usual
ahead/behind-history multiplier. Effects: `yield_bonus` (new fabs), `price_mult` (leading node, capped ×1.1),
`fab_cost_mult`, `capacity_mult`, `trust_bonus`. `python -m chipwar.lint` checks the DAG (no cycles, ids exist, all nodes
present, enabler years ≤ the nodes needing them). Claude fixes to Gemini's data: node years from `tech_nodes.json`;
7nm requires 10nm + double patterning (N7 was DUV), EUV 2019 after 7nm and required by 5nm/3nm; CoWoS 2012 after 28nm;
InFO 2016; 90nm also requires 12-inch wafers; wafer `capacity_mult` → gate only (fab capacities already grow per node).

### Playable companies
`data/companies.json`: TSMC, UMC, Chartered, Samsung, GlobalFoundries, SMIC, Intel Foundry and a fictional startup.
Each sets start year, cash (億), trust, starting techs (closure stored), starting fabs, listing status and one bonus.
The chosen company leaves the rival list; for any company but TSMC, TSMC joins as a rival on the historical node years.
Events marked `only_company: tsmc` (founding, founder handover/return, early fabs, Intel audit) are skipped for others;
events on a rival that is the player's own company are ignored. Non-TSMC companies get a generic opening order.

### Company traits (historical handicaps)
`chipwar/traits.py`, data in `companies.json` → `"traits": [...]`; events can add more with `{"add_trait": {...}}`.
Types: `tech_ban`, `client_ban`, `client_wary`, `price_mult`, `share_mult`, `trust_gain_mult`, `opex_mult`,
`rd_cost_mult` (techs from `min_tech_year`), `cash_shock`, `start_debt`; each can be limited with `from_year` / `until_year`.
Events can be scoped with `only_company` or `exclude_company` (rival-specific events never fire for that company);
the date-collision lint is company-aware.

| Company | Traits |
|---|---|
| UMC | share ×0.75; R&D ×2.1 for techs from 2005; 2018 Q2 decision: keep investing below 12nm (−800) or stop (ban 10nm+) |
| Samsung | share ×0.5; Apple/Qualcomm/NVIDIA/AMD/Google offers survive 55%; trust gain ×0.6; memory-cycle cash shock (18%/quarter, −45%…+5%); R&D ×2.3 from 2008; start cash 500 |
| GlobalFoundries | share ×0.6; 1500 bond debt at start; opex ×1.35 until 2014; R&D ×2 from 2008; 2018 Q3 decision: continue 7nm (−1500) or abandon (ban 7nm+) |
| SMIC | share ×0.6; R&D ×1.75; no EUV from 2019; US leading clients gone from 2021; price ×0.9 from 2021 |
| Intel Foundry | share ×0.45; opex ×2; 3000 bond debt; all offers survive 60% until 2026; trust gain ×0.6; R&D ×1.6 from 2015; start cash 1500 |

| Company (normal, 50 seeds) | Start | Bankrupt | Median mcap | 28nm / 7nm |
|---|---|---|---|---|
| TSMC | 1987 | 8% | 579k | 2011 / 2017 |
| UMC | 1990 | 28% | 4.5k | 2012 / 2019 |
| Chartered | 1987 | 52% | 2k | 2012 / 2018 |
| Samsung | 2005 | 4% | 146k | 2012 / 2021 |
| GlobalFoundries | 2009 | 24% | 18k | 2011 / — |
| SMIC | 2000 | 24% | 45k | 2013 / 2021 |
| Intel Foundry | 2021 | 0% | 380k | — (starts at 5nm) |
| Startup | 1987 | 68% | 0.6k | 2014 / 2020 |

Samsung and Intel rarely go bankrupt but end far below TSMC's market cap; the bot never takes the expensive branch of
the UMC/GF 2018 decisions when it would cost more than 30% of its cash.

### Competitors
Rivals master node N in the year given by their researched `timeline` (Gemini round 3; e.g. Samsung 16nm 2015, GF stops at 16nm), shifted by `lag_offset` from events.
Offer win chance = P / (P + Σ rival strength on that node), P = 5.0 × trust/50; being the only foundry on a node wins everything,
and if a rival is ahead of your best node, leading-edge clients discount you (×0.6). Each rival on a node cuts its wafer price ~2.3%.
`competitors.json` is the final difficulty knob: after ChatGPT's config pass, re-tune it to land in the bankruptcy band.

### Market model v3: bounded market (Phase 1, alpha feedback "just keep building fabs and you win")
`chipwar/market.py`, numbers in `data/market.json`.
- **Demand per node** (K wafers/quarter, all foundries) = `peak_fab_equiv × growth^(node year − 1987) × one fab's
  output × lifecycle(age)` × event `demand_mult` × difficulty. Lifecycle: 0.3 before the historical year,
  ramps to 1.0 over 3 years, holds to year 6, then −8%/year down to a 0.35 tail.
- **Rivals take their share** of each node (`competitors.share`; a rival's weight ramps up over 1.5 years after it
  reaches the node). Your addressable demand = demand × your share.
- **Offers** cover the contract part (70%) of your addressable demand not yet under contract; rivals win some of them
  (shown each quarter as 訂單爭奪). Fab count no longer creates orders.
- **Spot market** only buys what is left of your addressable demand. **Oversupply** (capacity > addressable demand)
  cuts spot and new-offer prices by (capacity/demand)^−0.6, floor 0.5. Overbuilding = idle fabs + low prices.
- **Overbooking** is allowed but flagged: `engine.offer_risk(i)` forecasts shortfall quarters and penalty
  (fabs under construction count from completion); the web UI asks for confirmation.
- **Client relationships** (0–100, start 50): +2 per delivered quarter, −12 × shortfall ratio. Two short quarters on
  one contract → the client cancels the rest and does not order for 8 quarters. Offers favour clients you treat well.
  Global trust is kept as before (reputation: drives your competitive strength).
- **Difficulty** (`data/difficulty.json`): multipliers on the base data, chosen at new game and stored in saves.

### Balance status (competent bot, 50 seeds per row)
| Difficulty | Competent: bankrupt | 28nm / 7nm (median) | Spam bot ("just build"): bankrupt |
|---|---|---|---|
| easy | 0% | 2008 / 2015 | 100% |
| **normal** | **12%** ✅ | **2010 / 2018** ✅ | **100%** ✅ |
| hard | 36% | 2012 / 2019 | 100% |

`python tools/simulate.py --runs 50 --policy spam|competent --difficulty easy|normal|hard`;
`tests/test_balance.py` guards that spam play stays far worse than competent play.

### Balance targets
- A competent bot reaches 7nm around 2017–2020, **not before 2016**
- Bankruptcy rate over 50 seeds: 5–15% for the competent bot on normal
- The "build a fab whenever affordable" bot must do clearly worse than the competent bot
- 1987–1994 should feel cash-tight: first profitable year ~1989–1991
- Final market cap spread should depend on decisions, not just seed

## AI content intake workflow

1. Save the raw AI output verbatim to `docs/handoff/incoming/<source>_<what>_v<N>.json`.
2. Put Claude's fact-check corrections in `..._patches.json` next to it (auditable).
3. `python tools/merge_events.py <raw> --drop-existing … --drop-incoming … --patches <patches> --dry-run`.
   The normalizer auto-fixes the common mistakes; the linter (`python -m chipwar.lint`) blocks the rest.
4. Re-run without `--dry-run`, then `pytest` + `tools/simulate.py --runs 30`.

### T5 historical market, TSMC fab and lithography reference data

- `chipwar/data/market_history.json`: one row per year, 1987–2030. Every metric carries field-level confidence and a data-status/basis note. Historical publisher coverage changes between pure-play, top-foundry and major-foundry series; `market_scope` records those breaks. 2012–2018 estimates are calculated from the four-major-foundry sample in the 2024 Journal of Industrial Ecology study divided by its representativeness including Samsung Foundry. Missing global wafer shipment and leading-two-node market-share values remain `null` / `待查`. 2026–2030 revenue is a clearly marked 10% nominal-CAGR scenario, not an external forecast.
- `chipwar/data/fab_history.json`: TSMC annual fab count, 8-inch-equivalent monthly capacity, capex and revenue for 1987–2025. Fab counts are populated only for supported official snapshots; unknown years stay `待查`. Capacity interpolation is marked low confidence, while each metric has its own `basis_by_field`. Fab-site openings, ten typical new-fab node classes and Hsinchu/Taichung/Tainan/Kaohsiung infrastructure constraints are kept as separate reference sections. Typical construction costs, scanner counts and node-level capacity ranges are planning estimates, not company disclosures.
- `chipwar/data/litho.json`: ASML, Nikon and Canon, source-specific market-share observations (revenue vs units), seven lithography generations from g-line to High-NA EUV, recent system shipments and milestones. The 2004 immersion model is XT:1250i; first High-NA EXE shipment went to Intel in 2023 and integration followed in Oregon in 2024. Undisclosed shares and shipment data remain `待查`; named-vendor shares are not forced to sum to 100% because other suppliers and source scopes exist.
- `python -m chipwar.lint` validates T5 schemas and uncertainty markers; `tests/test_t5_data_lint.py` guards year coverage, confidence, known corrections and missing-data handling. These files are reference data only: no engine, market model or balance values are changed by T5.

### Balance decisions (user, 2026-11-05)
- Samsung (4% bankrupt) and Intel Foundry (0%) stay as designed: "safe but can't grow like TSMC" (much lower market cap).
- Chartered stays at ~52% bankrupt (hard).
- UMC 2018 / GlobalFoundries 2018 "keep investing in leading edge" branches: **pending manual playtest** by the user.


### T5 leading-node revenue share: estimated global proxy (2026-11-12)

The first T5 draft left the 1987–2030 global newest-two-node revenue share blank. That was too conservative: no single source publishes a consistent worldwide annual node mix, but public company disclosures and third-party market-share reports support useful anchors. The field is now populated for all years with a range, confidence, method, node-pair labels and explanatory notes.

**Definition:** estimated share of global foundry-services revenue from the two newest commercially relevant node cohorts in volume production or meaningful ramp that year. Node labels are historical cohorts and are not perfectly comparable between suppliers.

**Weighted-anchor formula:** `global newest-two-node share ≈ TSMC newest-two-node wafer-revenue mix × TSMC global foundry share + peer contribution`.

TSMC technology mix comes from annual reports or quarterly presentations. TSMC global share uses company annual reports or independent analyst estimates (Gartner, Digitimes, Counterpoint). A peer-contribution term accounts for Samsung/Intel/other foundries producing those same leading cohorts. The peer term is a clearly identified low-confidence modelling adjustment, not an observed statistic.

Anchors include 2005 (130/90nm), 2006 (90/130nm), 2010 (40/65nm), 2012 (28/40nm), 2014 (20/28nm), 2015 (16/20 and 28nm), 2016 (ramping 10/16nm), 2017–18 (10/16nm then 7/10nm), 2020–22 (7/5nm), 2023–24 (3/5nm), and 2025 (2/3nm, with 2nm only entering high-volume production in Q4). Non-anchor years are interpolated. 1987–2004 is a low-confidence historical scaffold. 2026–2030 are scenarios, not published forecasts.

`leading_node_share_range` is an analyst judgement band (normally ±5pp for medium-confidence proxy anchors, ±7pp for low-confidence interpolation/anchors and ±8pp for future scenarios), **not** a statistical confidence interval. Denominator changes between total-foundry and pure-play-foundry sources are flagged, especially in 2025. Use the values as game-design references, not audited industry facts.

**Design intent:** history provides the framework; it does not prohibit speculative gameplay. Missing facts can be represented by explicitly labelled low-confidence estimates and fictional scenarios.
