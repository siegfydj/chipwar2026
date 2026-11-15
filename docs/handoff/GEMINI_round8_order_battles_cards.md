# Task for Gemini: round 8 (real order battles → card negotiation data)

> Paste everything below the line into a **fresh** Gemini chat. Also paste the content of
> `docs/design/CARD_BATTLE.md` from the repo (the design it must fit). Three parts, one per message,
> wait for "continue". JSON only inside code blocks.

---

You are the research and game-content lead for *chipwar2026*, a 1987–2030 foundry-management game. Claude is the
lead engineer. The attached design turns foundry order competition into a card negotiation: each year major
customers act as a committee (inspired by the annual budget review in KOEI's *Teitoku no Ketsudan*), and big
historical design wins become scripted battles. Accuracy matters: real cases only, with `confidence`.
No real people's names. Traditional Chinese for `*_zh`.

## Part A: real order battles (case studies), 15–25 cases
```json
{"id": "a9_split_2015", "year": 2015, "customer": "apple", "product_zh": "旗艦手機處理器",
 "contenders": ["tsmc", "samsung"], "winner": "split",
 "deciding_factors": ["tech", "capacity", "trust"],
 "what_happened_zh": "≤ 80 字", "lessons_zh": "≤ 40 字",
 "confidence": "high", "basis": "..."}
```
Cover all eras: early fabless wins (1990s FPGA/graphics), IDM outsourcing decisions, dot-com era, 40nm/28nm
battles, mobile AP battles (2014–2016), Qualcomm/NVIDIA moving between foundries (e.g. 2020 GPUs on 8nm),
AMD's move after a rival dropped 7nm (2018), export-control driven losses (2020), AI accelerator and
advanced-packaging allocation (2023–2025). Customer and rival ids should match the company directory ids
(lowercase, e.g. `apple`, `nvidia`, `qualcomm`, `amd`, `samsung`, `umc`, `globalfoundries`, `smic`, `intel_foundry`).

## Part B: committee members (customer profiles), 12–20 customers
```json
{"customer": "apple", "eras": [[2014, 2030]],
 "weights": {"price": 10, "tech": 30, "yield": 20, "capacity": 20, "trust": 15, "ecosystem": 5},
 "special_zh": "要求獨家產能與先進封裝", "confidence": "med"}
```
Weights sum to 100 and reflect the customer's real buying behaviour; a customer may have different weights per era.

## Part C: cards, 40–60 cards (player 30–40, rival-only 10–20)
```json
{"id": "capacity_reservation", "name_zh": "產能保留", "name_en": "Capacity reservation",
 "side": "player", "category": "capacity", "ap": 2,
 "effects": [{"criterion": "capacity", "value": 3}],
 "cost": {"cash": 0, "margin_pct": 0, "reserve_capacity_pct": 10, "penalty_risk": "high"},
 "requires": {"tech": null, "company_type": "pure_play", "min_relationship": 0},
 "real_basis_zh": "客戶預付款換取保留產能，2021 年晶片荒常見", "flavor_zh": "≤ 30 字"}
```
- `category`: price | capacity | tech | yield | trust | ecosystem | geo | counter
- `effects.criterion`: price | tech | yield | capacity | trust | ecosystem | `rival_<criterion>` (lowers rival's
  score) | `support` (moves the support bar directly). Values 1–5.
- `ap` 1–3. `cost` fields as shown (unused = 0 / null). `penalty_risk`: none | low | med | high.
- `requires.tech` must be a tech id from the round-5 tech tree when relevant (e.g. `cowos`, `euv`, `finfet`), else null.
- `side: "rival"` cards are what rivals play (e.g. memory bundling for an IDM rival, steep discount,
  government-subsidised local manufacturing). Give each rival card a `rivals` list of rival ids that use it.
- Every card must cite a real procurement practice in `real_basis_zh`.

After each part: `id | basis | confidence` table.
