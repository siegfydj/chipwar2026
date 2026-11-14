# Global AI Handoff — chipwar2026

> **Purpose:** This is the repository-wide continuity document for any AI agent or human taking over work on this project. Read this file before acting. It is the current operational handoff, not a historical chat transcript.
>
> **Language:** Communicate with the user in Traditional Chinese unless they request otherwise. Keep code, identifiers, and commit messages in English.
>
> **Last updated:** 2026-11-15 (Asia/Taipei)
> **Active branch:** `feature/t17-phase-a-addendum` (T17 Phase A addendum)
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
- The user prefers autonomous continuation; proceed with reversible, low-risk work. Stop and ask only when an external account authorization, payment, public exposure, irreversible action, or a genuine product decision is required.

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

- **Phase A PR #37:** https://github.com/siegfydj/chipwar2026/pull/37
- Branch: `feature/t17-phase-a-tech-hardware-data`; based on main `5c032bed4c542824d8bdc1b767034b8c719f5265`.
- Scope: `chipwar/data/tech_hardware.json`, `chipwar/tech_hardware_lint.py`, T17 integration in `chipwar/lint.py`, and `tests/test_tech_hardware_lint.py`.
- Historical dates without support in the user's verified audit remain null and are lint warnings. Phase A does not change engine rules, save format, or balance.
- Phase B (research time/pre-development/parallel slots) is not started; implement only in a separate PR after Phase A is reviewed and merged.
- At handoff update, GitHub Actions had passed data validation and the pytest step; the paired 50-seed balance job and web build were still running. Check PR #37 for the latest status; do not claim completion from an in-progress run.

## 9. Current one-line status

**Cloudflare production is live at https://chipwar2026.pages.dev. T17 Phase A addendum is under review in PR #38; latest CI pending after T5 validator compatibility fix. Phase B has not started. The user confirmed the English interface works in production.**


## 8c. T17 Phase A addendum (2026-11-15)

- User supplied the full Perplexity row-by-row 24-class report as a conversation attachment. It contains cited rows but no explicit correct/wrong/not-found verdict labels; therefore no non-lithography vendor/model claims are accepted as verified.
- Active branch: `feature/t17-phase-a-addendum`, based on main `35591b1f63f9788cc8c4ca7e8b66c1412ac761b4`.
- Latest code commit: pending this compatibility fix; PR #38: https://github.com/siegfydj/chipwar2026/pull/38.
- Scope: split lithography dates into pilot/HVM; correct KrF 1991 pilot and null HVM; add EUV 2010/2018; High-NA 2023/null; classify all non-lithography dependencies as generic game_design; record 300mm wafer adoption separately; add bilingual dependency basis badges to revealed tech details; include new data/linter in web build manifest.
- Counts: 7 verified lithography generation records; 24 equipment + 8 software + 19 material metadata records (51 game_design); 48 tech dependency mapping rows are also marked game_design.
- First CI attempt failed in the existing T5 lithography validator because it still required `first_commercial_year`; T17 lint itself reported 0 errors and 5 expected null-HVM warnings. T5 validation is being migrated to `pilot_year`/`hvm_year`; rerun all checks on the updated PR head.
- Required validation: `python -m chipwar.lint`, `python -m pytest -q`, `python tools/build_web.py --out dist/chipwar.html`, `cp dist/chipwar.html dist/index.html`. Do not report success until the corresponding CI jobs complete.
- Phase B remains separate and not started. Do not merge PR without user approval.
