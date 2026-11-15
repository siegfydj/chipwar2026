# Task for Gemini: content round 4 (four independent jobs)

> Can run in parallel with round 3 (use a **separate chat**). Attach `chipwar/data/events.json` for jobs 2 and 3.
> Do **one job per message**, then wait for "continue". Bring each output back to Claude as-is.

---

You are the content lead for *chipwar2026*, a 1987–2030 foundry-management strategy game in the style of 90s KOEI
business sims. Claude is the lead engineer and will validate everything with a linter. Follow the schemas exactly.

## Job 1: random business events (15 events, JSON array)
Events that are **not tied to one date**, so every playthrough differs. Examples: key customer goes bankrupt,
equipment delivery delay, rival poaches engineers, typhoon / power outage, chemical supply shortage, patent lawsuit,
union / overtime dispute, government subsidy offer, star engineer asks for a raise, wafer-price spike, customer
double-orders (later cancels), audit finds quality escape.

Same schema and **hard rules** as the historical events:
- trigger uses `year_min`/`year_max` + `chance` (0.02–0.08 per quarter) and optional `conditions`; set `"once": false`
  for events that may repeat
- writable paths only: `company.cash`, `company.trust`, `company.yield_all`, `market.base_rate`, `market.demand_mult`,
  `market.price_mult`, `market.sentiment`, `rival.<id>.<strength|price_aggr|lag_offset>`
  (ids: umc, chartered, samsung, globalfoundries, smic, intel_foundry)
- condition-only paths: `company.best_node_year`, `company.fab_count`, `company.debt`, `company.stake`, `company.listed`
- `market.*` and `rival.*` effects: always `"duration"` 2–8; multipliers use `"op": "mul"` 0.4–1.6
- **no negative cash in top-level `effects`**, costs belong in choices; cash `requires` ≥ the choice's cost
- every event needs ≥1 choice **without** `requires`
- cash scale must fit any era. Prefer conditions such as `company.fab_count >= 5` for bigger costs, or keep costs
  modest (5–80 億)
- ids prefixed `rand_`; Traditional Chinese; title ≤ 12 chars, text ≤ 60 chars

## Job 2: English localisation (JSON object)
For **every** event in the attached `events.json`, return
```json
{"<event id>": {"title": "...", "text": "...", "choices": [{"label": "...", "result": "..."}]}}
```
Choices in the same order as the Chinese. Concise, game-UI English (title ≤ 30 chars, text ≤ 120 chars).
Keep money as "NT$10B" style: 1 億 = NT$100M, so "-300億" → "-NT$30B".

## Job 3: Chinese copy polish (JSON object)
Same events. Return **only events you changed**:
```json
{"<event id>": {"title": "...", "text": "...", "choices": [{"label": "...", "result": "..."}]}}
```
Goals: consistent Traditional Chinese (fix simplified characters such as 获/准/线), consistent cost format
`（-300億）`, title ≤ 12 chars, text ≤ 60 chars, punchy 90s-strategy-game tone. **Do not change numbers or meaning.**

## Job 4: player manual (Markdown, Traditional Chinese)
`操作手冊`, about 1,500 字, in the voice of a 90s KOEI game manual. Sections:
遊戲目標, 每季流程, 接單與信任度, 研發與建廠 (mention researching ahead of history costs more), 財務（銀行、公司債、IPO、增資）,
競爭對手, 歷史事件, 破產條件, 經營心得 (5 tips). Base it only on these facts:
- quarterly turns from 1987 to 2030; score = market cap at the end
- contracts are served first; shortfalls cost penalties and trust; spare capacity sells on the spot market at a discount
- each new node needs R&D, then a fab (4–8 quarters to build); wafer prices on old nodes fall over time
- bank loans need no listing; bonds and secondary offerings require an IPO; IPO needs 3 profitable quarters out of the last 4
- six rival foundries follow history with a delay; if you are the only one on a node you win all its orders;
  each rival on a node lowers its price
- cash below zero triggers an emergency loan; if the bank refuses for 2 quarters, the company goes bankrupt
