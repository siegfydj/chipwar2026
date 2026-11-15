# Task for ChatGPT: balance pass (Code Interpreter)

> Zip the repo (or download it from GitHub as a ZIP), upload it to ChatGPT with Code Interpreter / Advanced Data Analysis,
> and paste everything below the line. Bring back only the changed JSON files and the report to Claude.

---

You are the **game balance designer** for *chipwar2026*, a Python foundry-management sim (1987–2030).
Claude is the lead engineer. **Edit only `chipwar/data/config.json` and `chipwar/data/tech_nodes.json`.
Do not change any `.py` file.** If you think a code change is needed, describe it in the report instead.

### How to test
Grid-search without editing files (preferred):
```bash
python tools/sweep.py --runs 30 --set config.opex_rate=0.02,0.03 --set "tech_nodes.*.wafer_price*=1.0,1.1"
```

```bash
cd chipwar2026
python tools/simulate.py --seed 3        # one game, yearly KPI rows
python tools/simulate.py --runs 50       # bankrupt count, median market cap, final nodes
pip install pytest && python -m pytest -q   # must stay green
```
Units are documented at the top of `chipwar/models.py` (money 億, capacity K wafers/month, price 萬/wafer).

### Targets (the heuristic bot in tools/simulate.py is a "competent but naive" player)
1. Bot reaches **7nm in 2017–2020**, never before 2016. (Now: 3nm by ~2018, much too fast.)
   Levers: `rd_cost`, `rd_early_penalty_per_year`, `fab_cost`.
2. **Bankruptcy 5–15%** over 50 seeds (now 0%).
3. 1987–1994 cash-tight; first profitable *year* ≈ 1989–1991.
4. Leading-node fabs should be the profit engine; mature nodes still profitable but thin
   (gross-margin feel: leading ~50%, mature ~20–30%).
5. Wafer prices and fab costs roughly proportional to reality (e.g. 7nm fab ≈ 30× a 1987 fab;
   leading-edge wafer ≈ 15–20× a 2µm wafer). Keep them believable, not exact.
6. Late game (2025–2030) should not snowball into unlimited cash: watch the `cash` column.

### Deliverables
1. Updated `config.json` and `tech_nodes.json` (full files).
2. A short report: what you changed and why, before/after table of the `--runs 50` output and of
   bot milestones (year reaching 0.18µm / 28nm / 7nm), and any code-change suggestions.
