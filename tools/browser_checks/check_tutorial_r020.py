"""Browser measurements for R-020 (first-play tutorial) in both R-028 layouts and at 390px.

Usage: python tools/browser_checks/check_tutorial_r020.py <url> <screenshot_dir> > result.json
Needs the stand-in server (serve_stub.py) and Playwright with Chromium. Measures only; it does not sign anything off."""
import sys, json, asyncio, urllib.request
from playwright.async_api import async_playwright
URL, OUT = sys.argv[1], sys.argv[2]
FAKE_JS = urllib.request.urlopen(URL.rstrip("/") + "/pyodide.js").read().decode()
MEASURE = """() => { const h=document.getElementById('tut-hole'); const card=document.getElementById('tut-card'); if(!h||!card||card.offsetParent===null&&getComputedStyle(card).position!=='fixed') return {none:true};
  const b=h.getBoundingClientRect(); const desk=document.querySelector('.be-deskbar').getBoundingClientRect(); const bar=document.querySelector('.be-main > .bar'); const br=bar.getBoundingClientRect();
  const sticky=getComputedStyle(bar).position==='sticky' && br.top <= desk.bottom+2;
  const occ = Math.max(desk.bottom, sticky ? br.bottom : 0);
  const inHeader = b.top >= br.top-8 && b.bottom <= br.bottom+8;
  const tTop = b.top + 6;  // target top edge (hole has 6px pad)
  return {w:Math.round(b.width), h:Math.round(b.height), tTop:Math.round(tTop), occ:Math.round(occ), inHeader,
          titleHidden: !inHeader && b.width>12 && tTop < occ - 1, title:(document.getElementById('tut-title')||{}).innerText,
          view:document.body.dataset.beView, layout:document.body.dataset.beLayout, cardInView: (()=>{const c=card.getBoundingClientRect(); return c.top>=0 && c.bottom<=innerHeight+1})()}; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); out = {}; errs = []
        async def mk(label, layout, seen=False, **kw):
            ctx = await b.new_context(**kw)
            await ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_JS))
            init = f"try{{if(!sessionStorage.getItem('__init')){{sessionStorage.setItem('__init','1');localStorage.setItem('chipwar.ui.layout.v1','{layout}');" + ("localStorage.setItem('chipwar.tutorial.seen.v1','1');" if seen else "") + "}}catch(e){}"
            await ctx.add_init_script(init)
            pg = await ctx.new_page(); pg.on("pageerror", lambda e: errs.append((label, str(e)[:150])))
            await pg.goto(URL); await pg.wait_for_selector("#app:not([hidden])"); await pg.wait_for_timeout(700)
            if seen:
                while await pg.is_visible('#modal'):
                    await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(250)
            return ctx, pg
        async def walk(pg, label, shots=()):
            rows = []
            for i in range(10):
                await pg.wait_for_timeout(950)
                r = await pg.evaluate(MEASURE); rows.append(r)
                if i+1 in shots: await pg.screenshot(path=f"{OUT}/t_{label}_{i+1}.png")
                nxt = pg.locator('[data-tut="next"]')
                if i == 9 or not await nxt.count(): break
                await nxt.click()
            return rows
        DESK = {"viewport":{"width":1366,"height":768}}; MOB = {"viewport":{"width":390,"height":844},"is_mobile":True,"has_touch":True,"device_scale_factor":2}
        for label, layout, kw in [("desk-ws","workstation",DESK),("desk-all","all",DESK),("mob-ws","workstation",MOB),("mob-all","all",MOB)]:
            ctx, pg = await mk(label, layout, **kw)
            auto = await pg.evaluate("!!document.getElementById('tut-card') && document.getElementById('tut-card').offsetParent!==null || !document.querySelector('.tut-block')?.hidden")
            rows = await walk(pg, label, shots=(3,5) if label in ("desk-ws","mob-ws") else (5,))
            out[label] = {"autoStarted": auto, "steps": len(rows),
                          "zeroSize": [k+1 for k,r in enumerate(rows) if r.get('w',0)<=12],
                          "targetTopHidden": {k+1: f"top {r['tTop']} < covered to {r['occ']}" for k,r in enumerate(rows) if r.get('titleHidden')},
                          "cardOffscreen": [k+1 for k,r in enumerate(rows) if r.get('cardInView') is False],
                          "views": [r.get('view') for r in rows], "layouts": sorted(set(r.get('layout') for r in rows))}
            await ctx.close()
        # restore after Esc / skip / finish, from a chosen view + focus
        rest = {}
        for label, layout, how in [("ws-esc","workstation","esc"),("ws-skip","workstation","skip"),("ws-finish","workstation","finish"),("all-esc","all","esc")]:
            ctx, pg = await mk(label, layout, seen=True, **DESK)
            if layout == "workstation":
                await pg.click('.be-launcher [data-be-target="finance"]'); await pg.wait_for_timeout(150)
            await pg.focus('#fin-amt')
            before = await pg.evaluate("({layout:document.body.dataset.beLayout, view:document.body.dataset.beView, focus:document.activeElement.id})")
            await pg.evaluate("document.getElementById('btn-tutorial').click()"); await pg.wait_for_timeout(500)
            started = await pg.evaluate(MEASURE)
            for _ in range(3): await pg.click('[data-tut="next"]'); await pg.wait_for_timeout(400)
            mid = await pg.evaluate("({layout:document.body.dataset.beLayout, view:document.body.dataset.beView})")
            if how == "esc": await pg.keyboard.press("Escape")
            elif how == "skip": await pg.click('[data-tut="skip"]')
            else:
                for _ in range(10):
                    n = pg.locator('[data-tut="next"]')
                    if not await n.count() or not await n.is_visible(): break
                    await n.click(); await pg.wait_for_timeout(250)
            await pg.wait_for_timeout(400)
            after = await pg.evaluate("({layout:document.body.dataset.beLayout, view:document.body.dataset.beView, focus:document.activeElement.id, tutOpen: !!(document.querySelector('[data-tut=\"next\"]')||{}).offsetParent})")
            rest[label] = {"before": before, "duringStep4": mid, "after": after, "restored": before["layout"]==after["layout"] and before["view"]==after["view"] and before["focus"]==after["focus"] and not after["tutOpen"], "startedTitle": started.get("title")}
            await ctx.close()
        out["restore"] = rest
        # new-game-only: play a quarter (autosave), clear seen, reload -> no auto tutorial; then New Game -> auto
        ctx, pg = await mk("newgame", "workstation", seen=True, **DESK)
        await pg.click('#btn-next'); await pg.wait_for_timeout(1200)
        for _ in range(6):
            if await pg.is_visible('#modal'):
                bt = pg.locator('#dialog [data-choice], #dialog [data-close], #dialog button.primary').first
                if await bt.count(): await bt.click(); await pg.wait_for_timeout(300)
        date = await pg.evaluate("S.date")
        await pg.evaluate("localStorage.removeItem('chipwar.tutorial.seen.v1')"); await pg.reload(); await pg.wait_for_selector("#app:not([hidden])"); await pg.wait_for_timeout(900)
        midgame = await pg.evaluate("({date:S.date, history:S.history.length, tutOpen: !!(document.querySelector('[data-tut=\"next\"]')||{}).offsetParent})")
        out["new_game_only"] = {"playedTo": date, "reloadMidGame": midgame}
        await ctx.close()
        # card language switch, mobile docking and horizontal overflow while the tutorial is open
        cards = {}
        for label, layout, kw in [("desk", "workstation", DESK), ("mobile", "workstation", MOB), ("mobile-all", "all", MOB)]:
            ctx, pg = await mk("card-" + label, layout, **kw)
            await pg.wait_for_selector('[data-tut="next"]', state="visible"); await pg.wait_for_timeout(500)
            read = """() => { const c=document.getElementById('tut-card'); const r=c.getBoundingClientRect();
                const core=[...c.querySelectorAll('h2, .tut-body p')].map(e=>e.innerText).join(' ');
                return {text:core.replace(/\\s+/g,' ').slice(0,60), hasCjk:/[㐀-鿿]/.test(core), top:Math.round(r.top), bottom:Math.round(r.bottom), vh:innerHeight,
                        hOverflow: document.documentElement.scrollWidth - innerWidth}; }"""
            a = await pg.evaluate(read)
            await pg.click('[data-tut="lang"]'); await pg.wait_for_timeout(400)
            b2 = await pg.evaluate(read)
            await pg.click('[data-tut="lang"]'); await pg.wait_for_timeout(400)
            c2 = await pg.evaluate(read)
            cards[label] = {"before": a["text"], "afterSwitch": b2["text"], "textChanged": a["text"] != b2["text"], "cjkFlipped": a["hasCjk"] != b2["hasCjk"],
                            "switchBackMatches": c2["hasCjk"] == a["hasCjk"], "cardBottomGap": a["vh"] - a["bottom"], "cardTop": a["top"], "viewportHeight": a["vh"],
                            "hOverflow": max(a["hOverflow"], b2["hOverflow"])}
            await ctx.close()
        out["card_language_and_dock"] = cards
        # shown once: finish (or skip) then reload -> no auto tutorial; clearing the flag brings it back
        ctx, pg = await mk("once", "workstation", **DESK)
        await pg.wait_for_selector('[data-tut="skip"]', state="visible"); await pg.click('[data-tut="skip"]'); await pg.wait_for_timeout(400)
        await pg.reload(); await pg.wait_for_selector("#app:not([hidden])"); await pg.wait_for_timeout(900)
        again = await pg.evaluate("!!(document.querySelector('[data-tut=\"next\"]')||{}).offsetParent")
        out["shown_once"] = {"autoAfterSkipAndReload": again}
        await ctx.close()
        # a dialog that is open at boot is held back while the tutorial runs and comes back when it ends
        modal = {}
        for how in ("esc", "skip"):
            ctx, pg = await mk("modal-" + how, "workstation", **DESK)
            await pg.wait_for_selector('[data-tut="next"]', state="visible"); await pg.wait_for_timeout(500)
            during = await pg.is_visible('#modal')
            if how == "esc": await pg.keyboard.press("Escape")
            else: await pg.click('[data-tut="skip"]')
            await pg.wait_for_timeout(700)
            modal[how] = {"modalWhileTutorial": during, "modalAfter": await pg.is_visible('#modal'),
                          "tutorialClosed": not await pg.is_visible('[data-tut="next"]')}
            await ctx.close()
        out["held_back_dialog"] = modal
        out["errors"] = errs
        print(json.dumps(out, ensure_ascii=False, indent=1)); await b.close()
asyncio.run(main())
