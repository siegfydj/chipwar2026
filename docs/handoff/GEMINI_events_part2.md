# Task for Gemini: events part 2 (continuation)

> Paste everything below the line into the **same Gemini conversation** as part 1.
> Bring the JSON + table back to Claude.

---

Thanks. Batch 1 is merged (40 events in the game now). Your output was **cut off** in the middle of `ai_cowos_boom`,
so please continue. To keep it short enough to finish this time, output **only these new events**:

1. `ai_cowos_boom`: 2023 Q2, AI chips & advanced packaging (CoWoS) capacity crunch
2. `japan_germany_fabs`: 2023–2024, overseas JV fabs (Kumamoto / Dresden)
3. `taiwan_quake_2024`: 2024 Q2, Hualien earthquake (April 2024)
4. `us_tariffs_2025`: 2025, US semiconductor tariffs / Section 232
5. `2nm_mass_production`: 2025 Q4, GAA nanosheet ramp
6. Six **speculative** events for 2026–2030 with `"speculative": true` (e.g. High-NA EUV, backside power, Taiwan Strait tension, AI capex bust, CPO/silicon photonics, China mature-node price war). Use `year_min`/`year_max` + `chance` for these, not exact dates.

Then a **fact-check table for these 11 new events** (`id | real date | basis | confidence`).

### New: rival foundries
The game now has competitors (`chipwar/data/competitors.json`). Events may target them with
`rival.<id>.strength` (mul), `rival.<id>.price_aggr` (mul) or `rival.<id>.lag_offset` (add, in years; +0.5 = falls half a year behind).
ids: `umc`, `chartered`, `samsung`, `globalfoundries`, `smic`, `intel_foundry`. Always give a `duration`.
Good uses: Samsung 3nm GAA yield trouble (2022–23), SMIC 7nm under export controls, Intel 18A, UMC/GF abandon 7nm (2018).
Rival events may also be added for earlier years (e.g. GF stops 7nm in 2018Q3, an untaken date).

### Hard rules (batch 1 broke these; Claude's linter rejects them)
- **Never write** `company.debt`, `company.listed`, `company.stake`: they are condition-only. Debt and IPO happen through game mechanics.
- `market.sentiment`, `market.demand_mult`, `market.price_mult` are **multipliers around 1.0**: always `"op": "mul"`, value 0.4–1.6 (e.g. −15% → `0.85`). Never `add`.
- **Every `market.*` effect needs `"duration"`** (2–8 quarters), otherwise the shock is permanent and stacks forever.
- If a choice has a cash `requires`, it must be ≥ that choice's total cash cost.
- At least **one choice per event must have no `requires`** (the fallback for a broke player).
- No two events with an exact date in the **same year+quarter** (taken dates: 1987Q1, 1988Q2, 1989Q4, 1990Q3, 1991Q2, 1994Q1, 1995Q3, 1996Q2, 1997Q3, 1998Q2, 1998Q4, 1999Q3, 2000Q1, 2000Q2, 2001Q3, 2002Q4, 2003Q2, 2004Q4, 2005Q2, 2005Q3, 2008Q4, 2009Q2, 2009Q3, 2010Q3, 2011Q1, 2012Q3, 2013Q3, 2014Q3, 2015Q3, 2016Q4, 2017Q3, 2018Q4, 2019Q2, 2020Q2, 2020Q4, 2021Q1, 2022Q3, 2022Q4).
- Cash scale: late-game costs of 300–1500 億 are fine for 2023+.

Schema is unchanged from part 1.

### Fact-check corrections Claude already applied to batch 1 (for your table)
- founding → 1987 Q1 (Feb 1987)
- "first fab" → Fab 2 (Fab 1 came from ITRI)
- RCA tech-transfer claim removed (RCA → ITRI was 1976)
- founder steps down as CEO → 2005 Q2 (not 2006)
- 40nm yield problems → 2009 Q3 (not 2007)
- EUV customer co-investment → 2012 Q3; drought → 2021 Q1; CHIPS Act → 2022 Q3
- `ipo_decision` dropped (IPO is a player action in the finance menu)
