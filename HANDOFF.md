# Global AI Handoff — chipwar2026

> **Purpose:** This is the repository-wide continuity document for any AI agent or human taking over work on this project. Read this file before acting. It is the current operational handoff, not a historical chat transcript.
>
> **Language:** Communicate with the user in Traditional Chinese unless they request otherwise. Keep code, identifiers, and commit messages in English.
>
> **Last updated:** 2026-11-17 (Asia/Taipei)
> **Active branch:** `main` (PR #57 merged; no active T2b implementation branch)
> **Repository:** `siegfydj/chipwar2026` (PRIVATE)
> **Default branch:** `main`

---

## 0. Mandatory takeover protocol

Every incoming agent (ChatGPT, Claude, Gemini, Codex, or another tool) must:

1. Read this entire `HANDOFF.md` first.
2. Read `README.md`, `docs/DESIGN.md`, and any task-specific docs/files before changing code.
3. Check the live GitHub state: default branch, open PRs, latest relevant Actions runs, and current working branch. This file is a handoff snapshot and may become stale.
4. Identify the user's latest explicit request and any pending approval. Do not infer approval from silence.
5. Continue from the current branch/PR where appropriate. Do not recreate work already committed.
6. Make changes on a feature branch, run the required checks, and open a PR. **Never push directly to `main`.**
7. Update this file whenever a material project state, deployment status, open decision, or handoff instruction changes.
8. Report only verified outcomes. Distinguish clearly between code committed, CI passed, PR merged, deployment completed, and production URL verified.

If repository access is unavailable, ask the user for a fresh repository archive or the relevant files. Do not invent repository contents or claim that changes were made.

## 1. Project overview

**Chipwar2026 / 晶圓戰爭** is a turn-based semiconductor foundry management game covering 1987–2030. It models technology nodes, wafer contracts, fabs, R&D, finance, historical events, competitors, and playable foundry companies.

Key files:

| Path | Purpose |
|---|---|
| `chipwar/engine.py` | Active game engine / quarterly turn loop |
| `chipwar/market.py` | Demand, offers, market share, oversupply |
| `chipwar/finance.py` | Loans, bonds, IPO, valuation |
| `chipwar/events.py` | Historical and conditional events |
| `chipwar/models.py` | Dataclasses and unit conventions |
| `chipwar/data/*.json` | Game content and balance values |
| `chipwar/techtree.py` | Technology dependency graph |
| `chipwar/traits.py` | Company traits and historical handicaps |
| `chipwar/webapi.py` | Browser/Pyodide bridge |
| `web/index.html` | Browser UI and Python module manifest |
| `tools/build_web.py` | Produces a self-contained browser build |
| `tests/` | Automated tests |
| `docs/DESIGN.md` | Design, roadmap, mechanics, balance decisions |
| `docs/MANUAL.md`, `docs/MANUAL.en.md` | Player manuals |

The active game engine is the root module `chipwar/engine.py`.

## 2. User requirements and project guardrails

- Preserve the repository as **Private**. Do not make it public as a deployment workaround.
- Do not introduce secrets, API tokens, credentials, or personal data into committed files.
- Do not change game balance or pending user manual-playtest decisions without explicit approval.
- In particular, UMC 2018 and GlobalFoundries 2018 leading-edge R&D decision branches remain pending the user's manual playtest. Do not silently choose or rebalance them.
- Avoid unrelated refactors during deployment work.
- Keep the game build reproducible and testable.
- **Global UI visual direction (owner decision 2026-11-16): BeOS-first.** Use BeOS's responsive, lightweight workstation spirit: clear windows, yellow active tabs, matte grey surfaces, Tracker-like browsing and Deskbar-like navigation. NeXTSTEP is not a co-equal visual direction. Avoid generic SaaS dashboards, cyberpunk/neon, glassmorphism and militaristic HUDs. All assets must be original. See `docs/design/BEOS_VISUAL_DIRECTION.md`.
- **Company directory follow-up (T2b):** the directory list is an identity/navigation index (logo + company name only); deeper facts belong in a company dossier and are progressively disclosed by intelligence level. Do not start final logo art until company data and display names are finalized.
- The user prefers autonomous continuation; proceed with reversible, low-risk work. Stop and ask only when an external account authorization, payment, public exposure, irreversible action, or a genuine product decision is required.

### 2a. Acceptance stop rule (owner rule, applies to every agent and every phase)

- Run the prescribed balance acceptance against the approved target values. Never invent, relax or reinterpret a target.
- **If any required acceptance target is not met, STOP immediately and report.** Do not change other balance values, company traits, difficulty, starting resources, event probabilities, weights or bot behaviour to force a pass, and do not run balancing experiments without explicit owner direction.
- Preserve the failed output, logs, seeds, configuration, measured values, target values and the exact reproduction steps, and report them.
- Count ANY run whose outcome is not "term" (bankruptcy, delisting, acquisition) as a failure; always show those columns.
- Claude is the designated reviewer. A PR that is marked Draft or "validation" must not be merged before Claude has reviewed it and reported; no agent may self-approve.
- This rule survives the shelving of the fixed R&D time Phase B (PR-006 Option C) and applies to B2b, T18 licensing and every later phase.

## 3. Required validation commands

Run from the repository root using Python 3.12:

```bash
python -m pip install --upgrade pip pytest
python -m chipwar.lint
python -m pytest -q
python tools/build_web.py --out dist/chipwar.html
cp dist/chipwar.html dist/index.html
```

The final two commands produce the static website in `dist/`. The web build inlines Python source and JSON data into `chipwar.html`; `index.html` is the hosting entry point.

The builder checks the `const FILES = [...]` manifest in `web/index.html`. If it reports missing Python module names, add the required collected module filenames to that manifest without removing existing JSON entries.

## 4. Deployment decision and current target

### Why GitHub Pages was abandoned

The repository is Private and the user's current GitHub plan does not allow Pages for this private repository. GitHub Settings → Pages explicitly displays:

> Upgrade or make this repository public to enable Pages

The GitHub Actions attempt to create a Pages site also failed with `Resource not accessible by integration`. Do not retry GitHub Pages or ask the user to make the repository public.

### Chosen target: Cloudflare Pages

The user explicitly selected **Option 3: Cloudflare Pages**, keeping the GitHub repository Private.

Cloudflare setup values:

| Setting | Value |
|---|---|
| Git repository | `siegfydj/chipwar2026` |
| Production branch | `main` |
| Framework preset | None |
| Build output directory | `dist` |
| Python version | `3.12` via root `.python-version` |

Build command:

```bash
python -m pip install --upgrade pip pytest && python -m chipwar.lint && python -m pytest -q && python tools/build_web.py --out dist/chipwar.html && cp dist/chipwar.html dist/index.html
```

Cloudflare Git integration should be used so commits to `main` deploy production and pull requests can receive preview deployments. Do not commit Cloudflare credentials or tokens.

Official setup guide: https://developers.cloudflare.com/pages/get-started/git-integration/

### Current deployment status (2026-11-08)

- [x] User confirmed Cloudflare Pages option.
- [x] Created branch `deploy/cloudflare-pages`.
- [x] Replaced the GitHub Pages deployment workflow with CI-only validation/build.
- [x] Added root `.python-version` containing `3.12`.
- [x] Opened PR #4: https://github.com/siegfydj/chipwar2026/pull/4
- [x] PR #4 CI passed: `python -m chipwar.lint`, `python -m pytest -q`, and standalone web build all succeeded.
- [x] PR #4 merged to `main`; Cloudflare project `chipwar2026` created by the user.
- [x] Cloudflare Production deployment succeeded from `main` (commit short SHA `84eb01c` shown in Cloudflare dashboard).
- [x] Production domain visible in Cloudflare: https://chipwar2026.pages.dev
- [x] User opened the production game and confirmed the Chinese UI renders correctly.
- [x] English UI localization PR #5 merged to `main`.
- [x] Main-branch CI and Cloudflare production deployment succeeded for commit `d6323f9dbdab19f49b3521cc9c66a39c5261ef85`.
- [x] User manually confirmed the English interface in production is working correctly (2026-11-09).

**Deployment and English UI acceptance are complete.** Continue broader regression checks without changing balance or pending manual-playtest decisions.

## 5. Open PRs and immediate next actions

### PR #5 — English browser UI localization (completed)

URL: https://github.com/siegfydj/chipwar2026/pull/5

Branch: `feature/english-ui-localization`

Merged to `main`. Merge/main commit: `d6323f9dbdab19f49b3521cc9c66a39c5261ef85`.

Scope delivered:
- Browser HUD, panels, capacity/market views, finance, quarterly reports, charts, technology tree, new-game/company selection, dialogs, and action feedback.
- English descriptions for all 48 technology entries and all 8 playable companies.
- English translations for all 69 historical/random events, including event choices/results.
- Engine-generated status messages and financing/action validation errors.
- Regression coverage for translation completeness, events without choices, and browser JavaScript syntax.

Verification:
- [x] PR #5 required CI checks passed; automated suite reported 81 tests passing.
- [x] Main-branch workflow run `42485216251` completed successfully.
- [x] Cloudflare Pages deployment check on main completed successfully ("Deploy successful!").
- [x] Production URL: https://chipwar2026.pages.dev
- [x] User manually confirmed English UI works in production on 2026-11-09.

Next actions:
1. Continue non-balance regression review of game flows and dynamic UI strings.
2. Update this handoff as material issues are fixed; use feature branches and PRs.
3. Do not reopen localization work unless a reproducible defect is found.

### PR #4 — Cloudflare Pages pipeline (completed)

URL: https://github.com/siegfydj/chipwar2026/pull/4

Merged to `main`; CI passed. Cloudflare Git integration is now the sole deployment publisher. GitHub Actions only validates and builds the artifact.

## 6. Known history / completed deployment work

- PR #1 added the initial GitHub Pages workflow and English player manual; merged.
- PR #2 fixed `web/index.html` `FILES` manifest to include the 12 runtime Python modules required by `tools/build_web.py`; merged. The previous build error was resolved.
- PR #3 attempted to enable GitHub Pages automatically; merged, but GitHub rejected site creation because the private repository/current plan could not use Pages.
- PR #4 replaces that failed deployment path with Cloudflare-compatible CI/build preparation.

Historical Pages workflow runs are not evidence of a successful deployment. The final GitHub Pages deploy job failed.

## 7. Design and balance decisions that must be preserved

Read `docs/DESIGN.md` for the full model. The following user decisions are especially important:

- Samsung and Intel Foundry remain intentionally safer but with lower growth/market cap.
- Chartered remains a difficult/high-bankruptcy company.
- UMC and GlobalFoundries 2018 R&D decision branches are pending user manual playtest.
- Do not modify balance targets or these decisions as part of localization or deployment work.

## 8. Handoff update format

When updating this document, keep it concise but operational. Always include:

- Last updated date/time and active branch.
- Current PR links, head SHAs, and verified CI status.
- Completed work vs. pending work.
- Exact blocker and the party who must act (user, AI agent, GitHub, Cloudflare).
- Commands/settings needed to resume.
- Explicit warning if production deployment has not been verified.

Do not turn this file into a chronological dump of every chat message. Keep durable project facts here; put detailed task-specific notes in the appropriate `docs/` file.

---

## 8a. Pending work inventory

**Start here while Claude is away (until next Tuesday): `docs/handoff/HANDOFF_WHILE_CLAUDE_AWAY.md`** — the single ordered task list with copy-paste prompts and acceptance criteria.


See `docs/handoff/NEXT_TASKS.md` (Claude Lead inventory, 2026-11-10): T1 Gemini-Actions cleanup and workflow hardening; T2 company directory + in-game panel; T3/T4 card negotiation data and system; T5 suppliers/lithography; T6 tutorial.

## 8b. T17 technology/hardware dependencies (2026-11-15)

- **Phase A PR #37** and its addendum **PR #38** are merged; hardware data/lint remain in place. Unsupported HVM dates stay null and are warnings, not invented.
- Fixed R&D time Phase B was shelved by owner-approved PR-006 Option C. PR #47 was closed without merging; its branch is retained.
- B2a soft capability is independent of the old fixed-time Phase B. Its implementation is tracked in section 8e and PR #50.
- B2b hard capability, T18 licensing, and later equipment phases remain separate work. Do not implement them in PR #50.


## 9. Current one-line status

**Cloudflare production is live at https://chipwar2026.pages.dev. Fixed R&D time Phase B is shelved by PR-006 Option C; PR #47 is closed unmerged with its branch retained. T17 B2a PR #50 has merged (merge commit `b45821e`). T20 Phase A PR #56 remains Open on `feature/t20-phase-a-engine-contract`, head `eb1c522`; GitHub currently reports `draft=false` although its title/body still identify it as a validation draft. Latest Actions run [#43880483627](https://github.com/siegfydj/chipwar2026/actions/runs/43880483627) completed successfully. PR #56 belongs to the other execution account; do not modify it. BeOS-first/T2b design PR #57 merged at `79b295b`; its CI run [#43821085960](https://github.com/siegfydj/chipwar2026/actions/runs/43821085960) completed successfully. T2b implementation Phase A has not started. The retrospective review and required follow-ups are recorded in `docs/handoff/reviews/PR57_REVIEW_2026-11-17.md`.**


## 8e. T17 B2a soft technology capability (2026-11-15)

- Owner decision PR-006 Option C: fixed R&D time is shelved; PR #47 was closed unmerged and its branch retained. B2a is independent of that work.
- Active branch: `feature/t17-phase-b2a-tech-capability`; based on main at task start. Main's later PR #49 changes were documentation-only and are synced into this branch.
- PR #50: https://github.com/siegfydj/chipwar2026/pull/50 — merged after Claude review; merge commit `b45821ec71d24901719e34d5293bedcd035d5e61`. T17 B2a is part of main.
- Scope: five domains (`litho`, `process`, `yield_ops`, `design`, `packaging`); grants from completed technologies plus capped operating experience; formula lint; read-only web API; revealed-tech capability rows; five-domain historical-reference curves; bilingual responsive UI and FX/SFX threshold-crossing feedback.
- Config: `tech_capability.enabled=true`, `hard=false`, `threshold_fraction=0.7`, `point_unit_cash=10`, operating experience `0.25` points per operational fab per quarter, capped at `20` per domain. The experience rate/cap are new display-only parameters; no research blocking and no balance values were changed.
- Incoming draft reconciliation: all 48 grant maps match the draft; 31 required-threshold rows were regenerated from TECH_CAPABILITY.md §4's `round(0.7 × R_d(game_year − 1))` formula so the data and linter agree. The linter recomputes from `tech_tree.json`, `tech_nodes.json`, `tech_hardware.json`, and config; it checks exact grant/requirement matches and requirements not exceeding the historical reference.
- Save version 6 (T18 adds `player.licensed`; v1–v5 saves load with an empty licence table). v5 added capped operating-experience points; completed-tech points rebuild from researched technologies.
- Fog of war: the public web state contains only the five-domain aggregate and historical curve; per-tech requirements are attached only to revealed tech cards.
- All simulation reports count every `outcome != "term"` as a failure and separately show bankruptcy, delisting, and acquisition. No fixed-time Phase B or T18 licensing behavior is implemented here.
- Verified CI run on the feature code: [#43686549488](https://github.com/siegfydj/chipwar2026/actions/runs/43686549488), conclusion **success**:
  - `python -m chipwar.lint`: 0 errors; 3 existing hardware HVM-year warnings (`g_line`, `i_line`, `high_na_exe`).
  - `python -m pytest -q`: 155 passed.
  - T7 paired 50-seed report: all eight companies had identical baseline/current failure rates (0.0pp delta); TSMC 4/50 (8%) and UMC 18/50 (36%).
  - B2a competent-bot report (50 seeds each): TSMC failures 4/50 (8%), median first 28nm 2012 (47 reached), 7nm 2018 (46 reached); UMC failures 18/50 (36%), median first 28nm 2012 (50 reached), 7nm 2018 (17 reached).
  - Capability-gap observations across researchable technology/domain snapshots:
    - TSMC: litho median/p90/max 0/0/1; process 0/0/0; yield_ops 0/0/0; design 0/0/1; packaging 7/29/94; total per-tech gap 0/7/94 (n=20,397).
    - UMC: litho 0/0/0; process 0/0/2; yield_ops 0/0/0; design 0/0/1; packaging 7/29/94; total per-tech gap 0/7/94 (n=18,111).
  - Standalone web build: `dist/chipwar.html` written at 866 KB; `node --check` passed.
  - Disabled-mode regression test compared a 20-quarter deterministic bot history and serialized state against a no-feature-config baseline; both were identical. The paired T7 report also showed 0.0pp change for all eight companies.
- The final feature commit also updated `tools/sweep.py` to count all non-term outcomes. This handoff/PR branch is synced with main's latest docs; see PR #50 for the CI result on the merge commit.
