# Gemini round 5: Claude curation notes

Raw: `gemini_round5_tech_tree.json`, `gemini_round5_companies.json` (from Google Doc "chipwar2026_tech_tree_and_companies").
Curated: `chipwar/data/tech_tree.json`, `chipwar/data/companies.json`.

Tech tree
- Node years taken from `tech_nodes.json` (calibrated; Gemini had e.g. 1.5um 1988, 16nm 2014); node entries carry no costs.
- Enabler years clamped to ≤ the earliest node that needs them.
- 7nm requires 10nm + double_patterning (TSMC N7 2018 was DUV); euv_litho moved to 2019, requires 7nm; 5nm/3nm require EUV.
- cowos_pkg 2012, requires 28nm (CoWoS launched 2012); info_pkg 2016 (Apple A10).
- 90nm additionally requires wafer_12inch.
- Wafer `capacity_mult` effects → `none` (fab capacities in tech_nodes already grow by node).
- `confidence` fields dropped from game data (kept in the raw file).

Companies
- Cash rescaled to the game's money: cash/150 × 1.25 × first fab cost, then balance-tuned
  (UMC 110, Chartered 140, Samsung 1300, GF 1200, SMIC 250, Intel 6000, startup 125/trust 40).
- TSMC trust 50 and bonus trust +5 (Gemini: 60 + 15) to keep the calibrated TSMC game in its target band.
- Added `starting_fabs` (existing fabs for late entrants) and `listed` (UMC, Samsung, Intel listed at start).
- starting_techs stored as the prerequisite closure of Gemini's list + fab nodes.
- Staff: real founder name removed from game data (`創辦人`); other companies get a generic management team.
