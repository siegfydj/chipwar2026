# Task for Gemini: research round 3 (data realism)

> Paste everything below the line into Gemini (a new chat is fine) and attach these 3 files from the repo:
> `chipwar/data/competitors.json`, `chipwar/data/clients.json`, `chipwar/data/events.json`.
> Answer in three parts. If the output is long, do **one part per message** and wait for "continue" between parts.

---

You are the research lead for *chipwar2026*, a foundry-management strategy game (1987–2030). Claude is the lead engineer.
Accuracy matters more than volume. When unsure, say so in a confidence column; don't invent.

## Part A: rival technology timelines (`competitors.json`)
For each rival (`umc`, `chartered`, `samsung`, `globalfoundries`, `smic`, `intel_foundry`), give the **year it reached volume
production** of each node in our tree: 2um, 1.5um, 1um, 0.8um, 0.5um, 0.35um, 0.25um, 0.18um, 0.13um, 90nm, 65nm, 40nm, 28nm,
16nm (= 14/16nm class), 10nm, 7nm, 5nm, 3nm, 2nm (2nm class incl. Intel 18A). Use "-" if never.
Output as a table: `rival | node | year | source/basis | confidence`.
Also list foundry **entry/exit years** (e.g. UMC pure-play 1995, Chartered merged into GF 2010, Intel IFS 2021).
Claude will convert this into lag schedules. Do not edit the JSON yourself.

## Part B: clients (`clients.json`)
Return a **complete replacement JSON array** of 20–30 historical foundry customers, same schema:
```json
{"name": "NVIDIA", "from": 1998, "to": 2030, "tier": "leading", "vol_min": 0.2, "vol_max": 0.6, "price_mult": 1.1}
```
- `from`/`to`: years the company was a meaningful foundry customer (`to` 2030 if still active)
- `tier`: `leading` (wants the newest node) or `mature` (older nodes)
- `vol_min`/`vol_max`: order size as a fraction of one standard fab (0.1–1.0). Big customers are bigger.
- `price_mult` (optional, 0.9–1.2): premium customers pay more
- Include fabless pioneers (Altera, Xilinx, Lattice, S3, Trident), PC/graphics (NVIDIA, ATI, VIA, SiS), comms (Broadcom,
  Qualcomm, Marvell, MediaTek), IDMs that outsourced (TI, Intel, Philips/NXP, Motorola/Freescale, AMD after 2009), and
  the modern era (Apple, HiSilicon until 2020, Google, Amazon, cryptocurrency-ASIC makers 2017–2022, AI accelerators).
- HiSilicon must end in 2020 (export controls).

## Part C: fact-check table for all events in `events.json`
`id | in-game date | real date | correct? (Y/N) | correction | confidence`.
Skip events marked `"speculative": true`. Flag anything where the in-game effect contradicts history
(e.g. an event that says "competitor exits" for a competitor who actually grew).
