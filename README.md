# chipwar2026 · 晶圓戰爭

A turn-based foundry management game in the spirit of 90s KOEI corporate sims (*Top Management II*),
grounded in real semiconductor history: 1987 → 2030, from 2µm to 2nm.

You run a pure-play foundry. Each quarter you sign wafer contracts, fund R&D for the next node,
build fabs, and raise money from banks, bond markets and the stock exchange, all while
historical shocks hit you (Asian crisis, 921 earthquake, dot-com bust, 2008, the pandemic chip shortage).

## Play

```bash
python3 -m chipwar          # random seed
python3 -m chipwar 42       # fixed seed
```

## Develop

```bash
pip install pytest && python3 -m pytest -q     # tests
python3 tools/simulate.py --seed 3             # bot plays one full game, yearly KPIs
python3 tools/simulate.py --runs 50            # balance summary over 50 seeds
```

## Layout

| Path | What |
|---|---|
| `chipwar/engine.py` | turn loop, actions, production, P&L |
| `chipwar/finance.py` | loans, bonds, IPO, secondary offerings, valuation |
| `chipwar/events.py` | data-driven event system (schema documented in the file) |
| `chipwar/models.py` | dataclasses + **unit conventions** |
| `chipwar/data/*.json` | **all content & balance numbers**: edit these, not code |
| `chipwar/cli.py` | text UI for playtesting |
| `tools/simulate.py` | heuristic bot for balance testing |
| `docs/` | design doc, roadmap, AI-collaboration handoffs |

See [docs/DESIGN.md](docs/DESIGN.md) · 玩家手冊：[docs/MANUAL.md](docs/MANUAL.md).
