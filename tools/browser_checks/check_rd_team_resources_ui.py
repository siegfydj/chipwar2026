"""Browser measurements for R-034 (R&D team salary UI) and R-035 (R&D resources panel).

Usage:
  python tools/browser_checks/serve_stub.py . dist/chipwar.html 8767 tools/browser_checks/rd_config.json &
  python tools/browser_checks/check_rd_team_resources_ui.py http://127.0.0.1:8767/ <screenshot_dir> [repo=.] > rd.json
Both features are off by default, so the server must be started with rd_config.json (rd_team + rd_resources on).
On a build without R-035 (PR #139 alone) the resource checks are reported as null and do not fail the run.
Checks, for workstation / single-page x desktop 1280 / phone 390: the team card shows salary, payroll and severance;
the resource row shows all five resources; the selected tech's recipe and the emergency-buy button work; a full team
(2 slots, no fabs) disables hiring; letting one go pays severance; hiring from the browser books the signing fee and
raises the payroll; no horizontal overflow of the page or of the two panels.
Measures only; it does not sign anything off."""
import sys, os, json, asyncio, urllib.request
from playwright.async_api import async_playwright
URL, OUT = sys.argv[1], sys.argv[2]
REPO = os.path.abspath(sys.argv[3] if len(sys.argv) > 3 else ".")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "tools", "browser_checks"))
from config_override import install
install(os.path.join(REPO, "tools", "browser_checks", "rd_config.json"))
from chipwar.engine import SemiconductorEngine
from chipwar import save, rd_team
import tools.simulate as sim
FAKE_JS = urllib.request.urlopen(URL.rstrip("/") + "/pyodide.js").read().decode()


def quiet(seed):
    g = SemiconductorEngine(seed=seed); g.event_defs = []; g.pending_event = None; return g


def step(g):
    g.player.cash = max(g.player.cash, 5000)
    while g.pending_event: sim._resolve_event(g)
    if g.pending_meeting: g.auto_meeting()
    g.step_quarter()
    while g.pending_event: sim._resolve_event(g)


def rd_save(seed=3):
    """2002 Q1 (rare metals in the recipe), two engineers hired in earlier quarters, a fresh applicant pool,
    and the bought materials drained so the selected tech is short and the emergency-buy button shows."""
    g = quiet(seed)
    while (g.year, g.quarter) < (2001, 3): step(g)
    for _ in range(2):
        rd_team.hire(g, g.player.recruit_pool[0]["id"]); step(g)
    assert g.player.rd_team and g.player.recruit_pool, "expected team members and a new pool"
    if hasattr(g.player, "res"):   # R-035 present (PR #140)
        for r in ("wafer", "chem", "rare"): g.player.res[r] = 0.0
        g.player.res_progress = {}
    g.player.cash = max(g.player.cash, 5000)
    return json.dumps(save.to_dict(g), ensure_ascii=False)


SAVE = rd_save()
SNAP = """() => { const q = s => document.querySelector(s), team = q('#rd .rd-team'), res = q('#rd .rd-res');
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect(); return {left: r.left, right: r.right, width: r.width,
    visible: r.width > 0 && r.height > 0, inner_overflow: el.scrollWidth - el.clientWidth}; };
  const past = el => el ? [...el.querySelectorAll('*')].filter(x => { const r = x.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 0.5 || r.left < -0.5); }).length : null;
  return {team: box(team), res: box(res), team_text: team ? team.innerText : '', res_text: res ? res.innerText : '',
    res_chips: res ? res.querySelectorAll('.res-row:first-child .res-chip, .rd-res > .res-row .res-chip').length : 0,
    recipe_chips: res ? res.querySelectorAll('.res-recipe .res-chip').length : 0,
    recipe_short: res ? res.querySelectorAll('.res-recipe .res-chip.short').length : 0,
    supply_btn: !!q('[data-res-supply]'), hire_btns: document.querySelectorAll('[data-rd-hire]').length,
    hire_enabled: document.querySelectorAll('[data-rd-hire]:not([disabled])').length,
    team_cards: team ? team.querySelectorAll('[data-rd-dismiss]').length : 0,
    past_viewport: {team: past(team), res: past(res)},
    has_res: !!(S.rd_resources && S.rd_resources.enabled), cash: S.company.cash, team_len: S.rd_team.team.length, payroll: S.rd_team.payroll,
    overflowX: document.documentElement.scrollWidth - innerWidth}; }"""


async def main():
    out, errs = {}, []
    async with async_playwright() as p:
        b = await p.chromium.launch(**({'executable_path': os.environ['CHROMIUM_PATH'], 'args': ['--no-sandbox']} if os.environ.get('CHROMIUM_PATH') else {}))
        DESK = {"viewport": {"width": 1280, "height": 900}}
        MOB = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "device_scale_factor": 2}
        for label, layout, kw in [("desk-ws", "workstation", DESK), ("desk-all", "all", DESK), ("mob-ws", "workstation", MOB), ("mob-all", "all", MOB)]:
            ctx = await b.new_context(**kw)
            await ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_JS))
            await ctx.add_init_script(f"try{{if(!sessionStorage.getItem('__i')){{sessionStorage.setItem('__i','1');localStorage.setItem('chipwar.ui.layout.v1','{layout}');localStorage.setItem('chipwar.tutorial.seen.v1','1');localStorage.removeItem('chipwar.autosave.v1');}}}}catch(e){{}}")
            pg = await ctx.new_page(); pg.on("pageerror", lambda e, l=label: errs.append((l, str(e)[:160])))
            await pg.goto(URL); await pg.wait_for_selector("#app:not([hidden])")
            await pg.evaluate("t => { const r = call('load_json', t); apply(r); return r.ok; }", SAVE); await pg.wait_for_timeout(150)
            while await pg.is_visible('#modal'):
                await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(100)
            if layout == "workstation":
                await pg.click('.be-launcher [data-be-target="rd"]'); await pg.wait_for_timeout(150)
            snap = lambda: pg.evaluate(SNAP)
            R = {}
            await pg.locator('#rd .rd-team').scroll_into_view_if_needed()
            R["loaded"] = await snap()
            if R["loaded"]["has_res"]:
                await pg.locator('#rd .rd-res').screenshot(path=f"{OUT}/rd_{label}_resources.png")
            await pg.locator('#rd .rd-team').screenshot(path=f"{OUT}/rd_{label}_team.png")
            # emergency-buy the missing materials for the selected tech
            if R["loaded"]["supply_btn"]:
                await pg.click('[data-res-supply]'); await pg.wait_for_timeout(150)
                while await pg.is_visible('#modal'):
                    await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(100)
                R["after_supply"] = await snap()
                await pg.locator('#rd .rd-res').screenshot(path=f"{OUT}/rd_{label}_after_supply.png")
            # the team is full (2 slots without fabs): let one engineer go (severance), then hire from the browser
            if await pg.locator('[data-rd-dismiss]').count():
                await pg.locator('[data-rd-dismiss]').last.click(); await pg.wait_for_timeout(150)
                while await pg.is_visible('#modal'):
                    await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(100)
                R["after_dismiss"] = await snap()
            hb = pg.locator('[data-rd-hire]:not([disabled])')
            if await hb.count():
                await hb.first.click(); await pg.wait_for_timeout(150)
                while await pg.is_visible('#modal'):
                    await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(100)
                R["after_hire"] = await snap()
                await pg.locator('#rd .rd-team').screenshot(path=f"{OUT}/rd_{label}_after_hire.png")
            L, A, H, D = R["loaded"], R.get("after_supply") or {}, R.get("after_hire") or {}, R.get("after_dismiss") or {}
            no_past = lambda s: s and all((v or 0) == 0 for v in s["past_viewport"].values())
            RES = L["has_res"]   # False on a build without R-035 (PR #139 alone): resource checks are recorded as None
            res = lambda ok: bool(ok) if RES else None
            R["checks"] = {
                "team_panel_visible": bool(L["team"] and L["team"]["visible"]),
                "team_card_shows_salary": "季薪" in L["team_text"] and L["team_cards"] >= 2,
                "team_header_shows_payroll": "季薪合計" in L["team_text"] and L["payroll"] > 0,
                "team_card_shows_severance": "資遣" in L["team_text"],
                "applicants_show_salary_and_fee": L["hire_btns"] == 3 and L["team_text"].count("季薪") >= 5,
                "resources_panel_visible": res(bool(L["res"] and L["res"]["visible"])),
                "resources_row_has_five": res(L["res_chips"] >= 5),
                "recipe_shows_and_is_short": res(L["recipe_chips"] >= 3 and L["recipe_short"] >= 1),
                "emergency_buy_button_works": res(L["supply_btn"] and A.get("cash", 1e18) < L["cash"] and A.get("recipe_short", 99) < L["recipe_short"]),
                "full_team_disables_hire": "2/2" in L["team_text"] and L["hire_btns"] == 3 and L["hire_enabled"] == 0,
                "dismiss_pays_severance": D.get("team_len") == L["team_len"] - 1 and D.get("cash", 1e18) < A.get("cash", L["cash"]) and D.get("payroll", 1e9) < L["payroll"],
                "hire_books_fee_and_payroll": H.get("team_len") == L["team_len"] and H.get("cash", 1e18) < D.get("cash", 0) and H.get("payroll", 0) > D.get("payroll", 1e9),
                "no_page_overflow": all((v or {}).get("overflowX", 1) <= 0 for v in (L, A, D, H) if v),
                "panels_no_inner_overflow": all(((s or {}).get(k) or {}).get("inner_overflow", 0) <= 0 for s in (L, A, D, H) if s for k in ("team", "res")),
                "panels_inside_viewport": all(no_past(s) for s in (L, A, D, H) if s),
            }
            out[label] = R
            await ctx.close()
        await b.close()
    out["page_errors"] = errs
    out["all_passed"] = not errs and all(c is not False for k, v in out.items() if isinstance(v, dict) and "checks" in v for c in v["checks"].values())
    print(json.dumps(out, ensure_ascii=False, indent=1))
asyncio.run(main())
