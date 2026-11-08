# Global AI Handoff — chipwar2026

> **Purpose:** This is the repository-wide continuity document for any AI agent or human taking over work on this project. Read this file before acting. It is the current operational handoff, not a historical chat transcript.
>
> **Language:** Communicate with the user in Traditional Chinese unless they request otherwise. Keep code, identifiers, and commit messages in English.
>
> **Last updated:** 2026-11-08 (Asia/Taipei)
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

Important: the active engine is the root module `chipwar/engine.py`. Do not confuse it with the separate nested placeholder path `chipwar/engine/core_engine.py`.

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
- [ ] English UI localization PR #5 must pass CI, be reviewed/merged, then deployed and browser-tested.

**Deployment is live.** English localization remains incomplete until PR #5 is merged and verified in production.

## 5. Open PRs and immediate next actions

### PR #5 — English browser UI localization

URL: https://github.com/siegfydj/chipwar2026/pull/5

Branch: `feature/english-ui-localization`

Current head: `a2daf09b2d4a01609b69f276ca6ee9df5e38100b`

Scope: translate browser panels, HUD, finance, capacity, reports, technology tree, company selection, and dialogs; expose English technology/company names through the web API. PR CI is running at https://github.com/siegfydj/chipwar2026/actions/runs/42482961797.

Known remaining QA: event/engine-generated message log strings may still contain Chinese; review and complete a message-catalog translation pass after the UI PR is validated. Do not claim complete English localization until this is addressed.

Next actions:
1. Confirm PR #5 CI passes (lint, pytest, standalone build).
2. Review code diff for malformed template strings and translation regressions.
3. Merge PR #5 only after checks are green.
4. Wait for Cloudflare automatic production deployment from `main`.
5. Browser-test English mode, new game/company selection, technology tree, finance, event choices, logs, save/load, and new game restart.
6. Update this handoff with final verification.

### PR #4 — Cloudflare Pages pipeline

URL: https://github.com/siegfydj/chipwar2026/pull/4

Branch: `deploy/cloudflare-pages`

Head commit at handoff: `03412efe212d89d7f0df038ff2ec7ccaea364833`

Files changed:
- `.github/workflows/pages.yml`: remove the GitHub Pages deploy job; retain lint, tests, and standalone build on pushes/PRs.
- `.python-version`: pin Python to 3.12 for Cloudflare.

Latest observed PR CI run: https://github.com/siegfydj/chipwar2026/actions/runs/42481177025

Observed result: build job completed successfully; lint, tests, and standalone web build all passed.

Next actions:
1. Refresh PR #4 and confirm the head SHA/checks have not changed.
2. Review the diff. Merge only after the checks are green and no unexpected changes are present.
3. Ask the user to finish Cloudflare GitHub authorization/project creation if not already done.
4. Verify Cloudflare production deployment and the live game URL.
5. Update this document with the merge commit, Cloudflare project name, production URL, and verification date. Never store credentials.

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

## 9. Current one-line status

**Cloudflare production is live at https://chipwar2026.pages.dev; PR #5 is implementing English UI localization and awaits CI/review/deployment QA.**
