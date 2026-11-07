# chipwar2026 · 晶圓戰爭

A turn-based foundry management game in the spirit of 90s KOEI corporate sims (*Top Management II*),
grounded in real semiconductor history: 1987 → 2030, from 2µm to 2nm.

You run a pure-play foundry. Each quarter you sign wafer contracts, fund R&D for the next node,
build fabs, and raise money from banks, bond markets and the stock exchange, all while
historical shocks hit you (Asian crisis, 921 earthquake, dot-com bust, 2008, the pandemic chip shortage).

## Play

**Browser:** [play online](https://claude.ai/artifact/F6JqmSp6FFnM8tznDJL9tv) (private artifact; the owner shares it), or locally:

```bash
python3 -m http.server 8000          # from the repo root, then open http://localhost:8000/web/
```

The web version runs the same Python engine in the browser via Pyodide. It autosaves in the browser; 存檔 shows a
save code to copy, 讀檔 accepts a pasted code or a `.json` save file. `python3 tools/build_web.py` writes a single-file
`dist/chipwar.html` (Python sources and data inlined) that any static host can serve.

**Terminal:**

```bash
python3 -m chipwar                   # random seed
python3 -m chipwar 42 --lang en      # fixed seed, English event text
python3 -m chipwar --difficulty hard --company umc # easy | normal | hard
python3 -m chipwar --load chipwar_save.json
```

In the menu, 6 saves and 7 loads (default file `chipwar_save.json`). Saves are JSON and work in both versions.

## Develop

```bash
pip install pytest && python3 -m pytest -q     # tests
python3 tools/simulate.py --seed 3             # bot plays one full game, yearly KPIs
python3 tools/simulate.py --runs 50            # balance summary over 50 seeds
python3 tools/simulate.py --runs 50 --policy spam --difficulty hard   # "just build fabs" bot, other presets
```

## Layout

| Path | What |
|---|---|
| `chipwar/engine.py` | turn loop, actions, production, P&L |
| `chipwar/market.py` | bounded market: demand per node, oversupply pricing, overbooking risk |
| `chipwar/finance.py` | loans, bonds, IPO, secondary offerings, valuation |
| `chipwar/events.py` | data-driven event system (schema documented in the file) |
| `chipwar/models.py` | dataclasses + **unit conventions** |
| `chipwar/data/*.json` | **all content & balance numbers**: edit these, not code |
| `chipwar/cli.py` | text UI for playtesting |
| `chipwar/save.py` | save / load (JSON, includes RNG state) |
| `chipwar/webapi.py`, `web/index.html` | browser UI (Pyodide bridge + page) |
| `tools/build_web.py` | single-file web build |
| `tools/simulate.py` | heuristic bot for balance testing |
| `docs/` | design doc, roadmap, AI-collaboration handoffs |

See [Design & Roadmap](docs/DESIGN.md) · Player manuals: [繁體中文](docs/MANUAL.md) / [English](docs/MANUAL.en.md).
