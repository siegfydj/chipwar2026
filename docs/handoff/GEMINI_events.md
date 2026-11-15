# Task for Gemini: expand & fact-check historical events

> Paste everything below the line into Gemini, then attach or paste `chipwar/data/events.json`.
> Bring Gemini's JSON output back to Claude for review and merge.

---

You are the **historical research lead** for *chipwar2026*, a foundry-management strategy game
(1987–2030, player runs a TSMC-like pure-play foundry). Claude is the lead engineer. Your job is content, not code.

**Deliverable:** one JSON array (no commentary inside it) that **extends** the attached `events.json`
to about **40 events** total, plus a short fact-check table afterwards.

### Requirements
1. Cover 1987–2025 evenly (≈1 event/year), plus 4–6 *speculative* events for 2026–2030 clearly marked `"speculative": true`.
   Suggested topics (verify dates): 1988 Intel audit, 1990s DRAM cycles, 1995–96 UMC spins into foundry,
   2000 UMC five-in-one merger, 1997 Asian crisis, 1999 921 quake, 2001 bust, 0.13µm copper/low-k (IBM),
   2004 immersion lithography choice, 2008 GFC, 2009 founder returns as CEO, 2010 28nm gate-first vs gate-last,
   2011 Tōhoku quake, 2014 Apple A8, 2015 InFO packaging, 2017 EUV adoption, 2019 Huawei export controls,
   2020 Arizona fab, 2020–21 chip shortage & drought (water rationing), 2022 CHIPS Act / Japan & Germany fabs,
   2022–23 inventory correction, 2023+ AI/CoWoS boom, 2025 tariffs.
2. **Decisions matter more than news.** At least 60% of events should have 2–3 `choices` with real trade-offs
   (cash now vs trust/demand later). Choices with a cost must have a `requires` cash check.
3. Keep effect sizes in line with the existing events (cash effects mostly −5…−150 億 early, scale up after 2010;
   trust ±3…15; multipliers 0.6…1.4; durations 2…8 quarters).
4. Real companies may appear as clients/competitors; **do not use real people's names** in event text
   (write "創辦人", "執行長", "美國商務部"). Text in **Traditional Chinese**, concise (title ≤ 12 chars, text ≤ 60 chars).
5. Keep existing ids; you may improve their text/dates if you find errors (list corrections in the fact-check table).

### Schema (must match exactly)
```json
{
  "id": "snake_case_unique",
  "title": "…", "text": "…",
  "once": true,
  "speculative": false,
  "trigger": {"year": 1999, "quarter": 3}
         // or {"year_min": 2000, "year_max": 2003, "chance": 0.5,
         //     "conditions": [{"path": "company.best_node_year", "op": ">=", "value": 2000}]},
  "effects": [{"path": "market.demand_mult", "op": "mul", "value": 0.8, "duration": 4}],
  "choices": [
    {"label": "…（-10 億）", "requires": [{"path": "company.cash", "op": ">=", "value": 10}],
     "effects": [ … ], "result": "…"}
  ]
}
```
Allowed `path` values only:
- writable: `company.cash`, `company.trust`, `company.yield_all`, `market.base_rate`, `market.demand_mult`, `market.price_mult`, `market.sentiment`
- conditions only: `company.best_node_year`, `company.fab_count`, `company.debt`, `company.stake`, `company.listed`

`op` for effects: `add` | `mul` | `set`; for conditions: `<` `<=` `>` `>=` `==` `!=`.
`duration` (quarters) makes an effect temporary. Omit it for permanent.

### After the JSON
A table: `id | real date | source/basis | confidence (high/med/low)`.
