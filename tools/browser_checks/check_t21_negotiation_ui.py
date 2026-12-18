"""Browser measurements for R-009 (T21 card battle): 30 s turn timer, overtime alarm, forced delegation.

Usage:
  python tools/browser_checks/serve_stub.py . dist/chipwar.html 8765 tools/browser_checks/t21_config.json &
  python tools/browser_checks/check_t21_negotiation_ui.py http://127.0.0.1:8765/ <screenshot_dir> [repo=.] > result.json
The features are off by default, so the server must be started with t21_config.json (finance_negotiation + card_rules on,
2 overtime alarms per match). Time is driven by Playwright's fake clock, so the run takes seconds, not minutes.
Measures only; it does not sign anything off."""
import sys, os, json, asyncio, urllib.request
from playwright.async_api import async_playwright
URL, OUT = sys.argv[1], sys.argv[2]
REPO = os.path.abspath(sys.argv[3] if len(sys.argv) > 3 else ".")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "tools", "browser_checks"))
from config_override import install
install(os.path.join(REPO, "tools", "browser_checks", "t21_config.json"))
from chipwar.engine import SemiconductorEngine
from chipwar import save
import tools.simulate as sim
FAKE_JS = urllib.request.urlopen(URL.rstrip("/") + "/pyodide.js").read().decode()


def quiet(seed):
    g = SemiconductorEngine(seed=seed); g.event_defs = []; g.pending_event = None; return g


def advance_to(g, year, quarter):
    while (g.year, g.quarter) < (year, quarter):
        g.player.cash = max(g.player.cash, 5000)
        while g.pending_event: sim._resolve_event(g)
        if g.pending_meeting: g.auto_meeting()
        g.step_quarter()


def meeting_save(seed=3):
    g = quiet(seed); advance_to(g, 2001, 3); g.player.cash = max(g.player.cash, 5000)
    while g.pending_event: sim._resolve_event(g)
    if g.pending_meeting: g.auto_meeting()
    g.step_quarter()
    while g.pending_event: sim._resolve_event(g)
    assert g.pending_meeting, "expected a contested annual meeting"
    return json.dumps(save.to_dict(g), ensure_ascii=False)


def finance_save(seed=3):
    g = quiet(seed); advance_to(g, 2001, 2); g.player.cash = max(g.player.cash, 5000)
    while g.pending_event: sim._resolve_event(g)
    return json.dumps(save.to_dict(g), ensure_ascii=False)


MEETING, FINANCE = meeting_save(), finance_save()
SNAP = """() => { const t=document.getElementById('turn-timer-text'), c=document.getElementById('turn-clock'), b=document.getElementById('turn-timer'),
  o=document.getElementById('overtime-btn'), s=document.querySelector('[data-turn-pref]'), r=document.getElementById('meeting-screen');
  const m=(t&&t.textContent.match(/(\\d+)/));
  return {screen: !!r && !r.hidden, text: t?t.textContent:null, sec: m?+m[1]:null, clock: c?c.dataset.state:null, box: b?b.dataset.state:null,
    ot: o?{disabled:o.disabled, count:(o.textContent.match(/×(\\d+)/)||[])[1]|0, title:o.title}:null, pref: s?s.value:null,
    overflowX: document.documentElement.scrollWidth - innerWidth,
    screenInView: r && !r.hidden ? (()=>{const q=r.getBoundingClientRect(); return q.left<=1 && q.top<=1 && q.right>=innerWidth-1 && q.bottom>=innerHeight-1})() : null}; }"""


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
            await pg.clock.install()
            await pg.goto(URL); await pg.wait_for_selector("#app:not([hidden])")
            async def tick(sec): await pg.clock.run_for(int(sec * 1000)); await pg.wait_for_timeout(50)
            async def load(text):
                await pg.evaluate("t => { const r = call('load_json', t); apply(r); return r.ok; }", text); await pg.wait_for_timeout(100)
                while await pg.is_visible('#modal'):
                    await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(100)
            snap = lambda: pg.evaluate(SNAP)
            R = {}
            # ---- T4 annual meeting overlay
            await load(MEETING); await tick(0.5)
            s0 = await snap(); R["meeting_open"] = s0; await pg.screenshot(path=f"{OUT}/t21_{label}_meeting.png")
            await tick(20.5); s1 = await snap(); R["meeting_after_20s"] = s1
            await pg.click('#overtime-btn'); await tick(0.3); s2 = await snap(); R["meeting_after_overtime"] = s2
            await pg.screenshot(path=f"{OUT}/t21_{label}_overtime.png")
            await pg.evaluate("document.getElementById('overtime-btn').disabled=false")   # force a second click: must still be refused
            await pg.click('#overtime-btn', force=True); await tick(0.3); s3 = await snap(); R["meeting_second_overtime_same_round"] = s3
            card = pg.locator('[data-meeting-card]:not([disabled])')
            if await card.count():
                before = await snap(); await card.first.click(); await tick(0.3); after = await snap()
                R["meeting_after_card"] = {"before": before["sec"], "after": after["sec"], "screen": after["screen"]}
            await tick(30); s4 = await snap(); R["meeting_after_timeout"] = s4
            await pg.screenshot(path=f"{OUT}/t21_{label}_after_timeout.png")
            # ---- 60 s option, and the clock pauses while the tab is in the background
            await load(MEETING); await pg.select_option('[data-turn-pref]', '60'); await tick(0.5)
            R["limit_60"] = await snap()
            await tick(5); h0 = await snap()
            HIDE = "v => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => v}); document.dispatchEvent(new Event('visibilitychange')); }"
            await pg.evaluate(HIDE, True); await tick(40); await pg.evaluate(HIDE, False); await tick(0.3); h1 = await snap()
            R["background_pause"] = {"before": h0["sec"], "after_40s_hidden": h1["sec"], "screen": h1["screen"]}
            await pg.select_option('[data-turn-pref]', '30')
            # ---- no limit never fires
            await load(MEETING); await pg.select_option('[data-turn-pref]', 'off'); await tick(1)
            n0 = await snap(); await tick(300); n1 = await snap(); R["nolimit"] = {"before": n0, "after_300s": n1}
            # ---- finance negotiation overlay (bank loan)
            await pg.select_option('[data-turn-pref]', '30')
            await load(FINANCE)
            if layout == "workstation":
                await pg.click('.be-launcher [data-be-target="finance"]'); await pg.wait_for_timeout(150)
            cash0 = await pg.evaluate("({cash:S.company.cash, debt:S.company.debt})")
            neg = pg.locator('#btn-fin-negotiate')
            R["finance_button"] = {"count": await neg.count(), "disabled": await neg.is_disabled() if await neg.count() else None}
            if await neg.count() and not await neg.is_disabled():
                await neg.click(); await tick(0.5)
                f0 = await snap(); R["finance_open"] = f0; await pg.screenshot(path=f"{OUT}/t21_{label}_finance.png")
                await tick(5); await pg.click('#overtime-btn'); await tick(0.3); f1 = await snap(); R["finance_after_overtime"] = f1
                await pg.click('[data-fin-end]'); await tick(0.5)
                f2 = await snap(); R["finance_next_round"] = f2
                await tick(31); f3 = await snap(); R["finance_after_timeout"] = f3
                R["finance_company"] = {"before": cash0, "after": await pg.evaluate("({cash:S.company.cash, debt:S.company.debt})")}
            g = lambda k, f: (R.get(k) or {}).get(f)
            # card check: only the 0.3 s that passed may be lost (a reset would jump up by up to 30)
            R["checks"] = {
                "meeting_timer_starts_30s": g("meeting_open", "sec") == 30 and g("meeting_open", "clock") == "ok",
                "meeting_overlay_covers_viewport": g("meeting_open", "screenInView") is True,
                "meeting_warns_at_or_below_10s": g("meeting_after_20s", "clock") == "warn" and g("meeting_after_20s", "sec") <= 10,
                "overtime_adds_15s_once": g("meeting_after_overtime", "sec") in (23, 24) and (g("meeting_after_overtime", "ot") or {}).get("count") == 1 and (g("meeting_after_overtime", "ot") or {}).get("disabled") is True,
                "second_overtime_same_round_refused": (g("meeting_second_overtime_same_round", "ot") or {}).get("count") == 1 and (g("meeting_second_overtime_same_round", "sec") or 99) <= 24,
                "playing_a_card_keeps_deadline": (R.get("meeting_after_card") is None) or 0 <= R["meeting_after_card"]["before"] - R["meeting_after_card"]["after"] <= 1,
                "limit_60_starts_60s": g("limit_60", "sec") == 60,
                "background_tab_pauses_clock": (R.get("background_pause") or {}).get("screen") is True and 0 <= R["background_pause"]["before"] - R["background_pause"]["after_40s_hidden"] <= 1,
                "meeting_timeout_delegates_and_closes": g("meeting_after_timeout", "screen") is False,
                "no_limit_never_fires": g("nolimit", "after_300s") is not None and R["nolimit"]["after_300s"]["screen"] is True and R["nolimit"]["after_300s"]["clock"] == "off",
                "finance_timer_starts_30s_two_alarms": g("finance_open", "sec") == 30 and (g("finance_open", "ot") or {}).get("count") == 2,
                "finance_overlay_covers_viewport": g("finance_open", "screenInView") is True,
                "finance_overtime_then_next_round_resets": g("finance_after_overtime", "sec") in (38, 39) and g("finance_next_round", "sec") == 30 and (g("finance_next_round", "ot") or {}).get("disabled") is False and (g("finance_next_round", "ot") or {}).get("count") == 1,
                "finance_timeout_delegates_and_books_loan": g("finance_after_timeout", "screen") is False and (R.get("finance_company") or {}).get("after", {}).get("debt", 0) > (R.get("finance_company") or {}).get("before", {}).get("debt", 0),
                "no_horizontal_overflow": all((v or {}).get("overflowX", 0) <= 0 for v in R.values() if isinstance(v, dict) and "overflowX" in v),
            }
            out[label] = R
            await ctx.close()
        await b.close()
    out["page_errors"] = errs
    out["all_passed"] = not errs and all(all(v["checks"].values()) for k, v in out.items() if isinstance(v, dict) and "checks" in v)
    print(json.dumps(out, ensure_ascii=False, indent=1))
asyncio.run(main())
