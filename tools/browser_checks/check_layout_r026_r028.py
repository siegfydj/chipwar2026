"""Browser measurements for R-026 (workstation shell) and R-028 (two layouts).

Usage: python tools/browser_checks/check_layout_r026_r028.py <url> <screenshot_dir> > result.json
Needs the stand-in server (serve_stub.py) and Playwright with Chromium. Measures only; it does not sign anything off:
visual judgement (look and feel, window-style overview) stays with the human verifier."""
import sys, json, asyncio, urllib.request
from playwright.async_api import async_playwright
URL, OUT = sys.argv[1], sys.argv[2]
FAKE_JS = urllib.request.urlopen(URL.rstrip("/") + "/pyodide.js").read().decode()
VIEWS = ["dashboard","fabs","orders","rd","finance","directory","reports"]
HELPERS = r"""
window.__parse = s => { const m = s.match(/rgba?\(([^)]+)\)/); if(!m) return null; const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0],p[1],p[2],p.length>3?p[3]:1]; };
window.__lum = c => { const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)}; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]); };
window.__blend = (top,bot) => { const a=top[3]; return [top[0]*a+bot[0]*(1-a), top[1]*a+bot[1]*(1-a), top[2]*a+bot[2]*(1-a), 1]; };
window.__ratio = (a,b) => { const x=__lum(a), y=__lum(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); };
window.__bgs = el => {  // candidate effective backgrounds (worst case over gradient stops)
  const layers=[]; let n=el;
  while(n && n.nodeType===1){ const cs=getComputedStyle(n); const img=cs.backgroundImage;
    if(img && img!=='none' && /gradient/.test(img)){ const cols=(img.match(/rgba?\([^)]+\)/g)||[]).map(__parse); layers.push({grad:cols}); }
    const bc=__parse(cs.backgroundColor); if(bc && bc[3]>0) layers.push({solid:bc});
    if(layers.length && ((layers[layers.length-1].solid && layers[layers.length-1].solid[3]>=1) || (layers[layers.length-1].grad && layers[layers.length-1].grad.every(c=>c[3]>=1)))) break;
    n=n.parentElement; }
  let cands=[[255,255,255,1]];
  for(let i=layers.length-1;i>=0;i--){ const L=layers[i];
    if(L.solid) cands=cands.map(c=>__blend(L.solid,c));
    else { const next=[]; for(const c of cands) for(const g of L.grad) next.push(__blend(g,c)); cands=next.length?next:cands; } }
  return cands; };
window.__visible = el => { if(!el.getClientRects().length) return false; const cs=getComputedStyle(el); return cs.visibility!=='hidden' && cs.display!=='none' && +cs.opacity>0.05; };
window.__scan = (roots) => { const res=[]; const seen=new Set();
  for(const sel of roots) for(const root of document.querySelectorAll(sel)){
    const walker=document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let t; while((t=walker.nextNode())){ const txt=t.nodeValue.trim(); if(!txt) continue; const el=t.parentElement; if(!el||seen.has(el)) continue; seen.add(el);
      if(!__visible(el)) continue; const inSvg=el.closest('svg'); const cs=getComputedStyle(el);
      let fg=__parse(inSvg ? cs.fill : cs.color); if(!fg) continue;
      let op=1; for(let n=el;n&&n.nodeType===1;n=n.parentElement){ op*=+getComputedStyle(n).opacity; }
      fg=[fg[0],fg[1],fg[2],fg[3]*op];
      const host = inSvg ? inSvg.parentElement : el;
      const fs=parseFloat(cs.fontSize), fw=+cs.fontWeight||400; const large = fs>=24 || (fs>=18.66 && fw>=700);
      let worst=99, wb=null; for(const b of __bgs(host)){ const r=__ratio(__blend(fg,b),b); if(r<worst){worst=r;wb=b;} }
      if (inSvg && inSvg.classList.contains('be-wafer')) continue;  // decorative wafer art: own dark fill
      res.push({sel, text:txt.slice(0,30), ratio:+worst.toFixed(2), need: large?3:4.5, fg:cs.color, fs});
    } }
  const fails=res.filter(r=>r.ratio<r.need);
  return {n:res.length, min: res.length?Math.min(...res.map(r=>r.ratio)):null, fails: fails.slice(0,12), nfail: fails.length}; };
window.__cjk = (roots) => { const out=[]; for(const sel of roots) for(const root of document.querySelectorAll(sel)){
    const w=document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let t; while((t=w.nextNode())){ const s=t.nodeValue.trim(); if(s && /[㐀-鿿]/.test(s) && __visible(t.parentElement)) out.push(sel+': '+s.slice(0,40)); }
    for(const el of [root, ...root.querySelectorAll('*')]) for(const a of ['aria-label','title','alt','placeholder']){ const v=el.getAttribute&&el.getAttribute(a); if(v && /[㐀-鿿]/.test(v)) out.push(sel+' @'+a+': '+v.slice(0,40)); } }
  return [...new Set(out)]; };
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); R = {}; errs = []
        async def mk(label, block_storage=False, **kw):
            ctx = await b.new_context(**kw)
            await ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_JS))
            if block_storage:
                await ctx.add_init_script("Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('blocked','SecurityError')}});")
            await ctx.add_init_script("try{localStorage.setItem('chipwar.tutorial.seen.v1','1')}catch(e){}")
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errs.append((label, str(e)[:200])))
            calls = []; pg.on("request", lambda r: r.url.endswith("/call") and calls.append(json.loads(r.post_data)["fn"]))
            ext = []; pg.on("request", lambda r: (not r.url.startswith(URL)) and (not r.url.startswith("https://cdn.jsdelivr.net")) and ext.append(r.url[:80]))
            await pg.goto(URL); await pg.wait_for_selector("#app:not([hidden])", timeout=20000)
            await pg.add_script_tag(content=HELPERS)
            while await pg.is_visible('#modal'):
                await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(250)
            return ctx, pg, calls, ext
        async def setlayout(pg, m):
            await pg.click(f'#be-layout-{m}'); await pg.wait_for_timeout(150)
        async def view(pg, v):
            await pg.click(f'.be-launcher [data-be-target="{v}"]'); await pg.wait_for_timeout(150)
        ROOTS_R026 = ['.be-deskbar', '.be-launcher', '.be-main > .bar', '#be-dashboard', '#be-view-banner', '.be-main .win > h2']

        # ---------- 1. Desktop 1366x768 light ----------
        ctx, pg, calls, ext = await mk("desk-light", viewport={"width":1366,"height":768}, color_scheme="light")
        R["external_requests"] = ext[:5]
        R["beos_text"] = await pg.evaluate("""() => { const hits=[]; if(/beos/i.test(document.title)) hits.push('title');
            if(/beos/i.test(document.body.innerText)) hits.push('innerText');
            for(const el of document.querySelectorAll('*')) for(const a of ['aria-label','title','alt','placeholder']){ const v=el.getAttribute(a); if(v&&/beos/i.test(v)) hits.push(a+':'+v.slice(0,40)); }
            return hits; }""")
        R["workspace_bg"] = await pg.evaluate("getComputedStyle(document.body).backgroundColor")
        R["art_toggle_gone"] = await pg.evaluate("() => ({styleButtons: document.querySelectorAll('[data-be-style],[data-be-art]').length, key: (()=>{try{return localStorage.getItem('chipwar.preview.artStyle')}catch(e){return 'ERR'}})()})")
        await pg.screenshot(path=f"{OUT}/v_ws_light_overview.png")
        # active window + sticky + overflow per view (workstation)
        ws = {}
        for v in VIEWS:
            await view(pg, v)
            info = await pg.evaluate("""() => { const vis=[...document.querySelectorAll('.be-main .win')].filter(w=>w.offsetParent);
               const yellow=vis.filter(w=>{const h=w.querySelector(':scope>h2'); return h && getComputedStyle(h,'::before').backgroundColor==='rgb(242, 201, 76)'});
               return {visibleWindows: vis.length, yellowTabs: yellow.length, hOverflow: document.documentElement.scrollWidth>innerWidth}; }""")
            await pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)"); await pg.wait_for_timeout(120)
            info["nextVisibleAtBottom"] = await pg.evaluate("""() => { const b=document.getElementById('btn-next').getBoundingClientRect(); const hit=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);
               return b.top>=0 && b.bottom<=innerHeight && !!hit && hit.closest('#btn-next')!==null; }""")
            await pg.evaluate("window.scrollTo(0,0)")
            ws[v] = info
        R["workstation_views_1366"] = ws
        # active window moves on click
        await view(pg, "fabs")
        R["active_moves"] = await pg.evaluate("""() => { const vis=[...document.querySelectorAll('.be-main .win')].filter(w=>w.offsetParent);
            const second=vis[1]; second.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
            const act=vis.filter(w=>w.classList.contains('be-window-active')); return {nVisible:vis.length, activeIsSecond: act.length===1 && act[0]===second}; }""")
        # contrast light, workstation overview + modules
        await view(pg, "dashboard")
        R["contrast_light_ws_overview"] = await pg.evaluate("r => __scan(r)", ROOTS_R026)
        await view(pg, "finance")
        R["contrast_light_ws_finance_info"] = await pg.evaluate("r => __scan(r)", ['.be-main .win'])
        # ---- R-028 toggle: keyboard, no engine calls, input kept ----
        await view(pg, "finance")
        await pg.fill('#fin-amt', '77'); await pg.fill('#rd-amt', '13') if await pg.is_visible('#rd-amt') else None
        n0 = len(calls)
        await pg.focus('#be-layout-all'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(150)
        k1 = await pg.evaluate("document.body.dataset.beLayout")
        await pg.focus('#be-layout-workstation'); await pg.keyboard.press('Space'); await pg.wait_for_timeout(150)
        k2 = await pg.evaluate("document.body.dataset.beLayout")
        await setlayout(pg, "all"); await setlayout(pg, "workstation"); await setlayout(pg, "all")
        R["toggle"] = {"keyboardEnter_all": k1, "keyboardSpace_ws": k2, "engineCallsDuringToggles": len(calls)-n0,
                       "finAmtKept": await pg.input_value('#fin-amt'),
                       "pressed": await pg.evaluate("[...document.querySelectorAll('#be-layout-switch button')].map(b=>b.id+':'+b.getAttribute('aria-pressed'))")}
        # ---- all-in-one: everything visible + overflow + sticky ----
        R["all_visibility"] = await pg.evaluate("""() => { const v=s=>{const e=document.querySelector(s); return !!(e&&e.offsetParent)};
            return {dashboard:v('#be-dashboard'), fabs:v('#fabs'), build:v('#build'), rivals:v('#rivals'), offers:v('#offers'), rd:v('#rd'), finance:v('#finance'),
                    report:v('#report'), log:v('#log'), directory:v('.be-main > .directory-panel'),
                    controls:['[data-accept]','#btn-rd','#btn-build','#btn-loan','#btn-next','#btn-save','#btn-load','#btn-tree','#btn-acceptall'].map(s=>{const e=document.querySelector(s); return s+':'+(e&&e.offsetParent&&!e.disabled?'ok':(e?(e.disabled?'disabled':'hidden'):'missing'))}),
                    hOverflow: document.documentElement.scrollWidth>innerWidth, pageHeight: document.documentElement.scrollHeight}; }""")
        await pg.screenshot(path=f"{OUT}/v_all_light_top.png")
        await pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)"); await pg.wait_for_timeout(150)
        R["all_nextVisibleAtBottom"] = await pg.evaluate("""() => { const b=document.getElementById('btn-next').getBoundingClientRect(); const hit=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2); return b.top>=0&&b.bottom<=innerHeight&&!!hit&&!!hit.closest('#btn-next'); }""")
        await pg.screenshot(path=f"{OUT}/v_all_light_bottom.png"); await pg.evaluate("window.scrollTo(0,0)")
        R["contrast_light_all"] = await pg.evaluate("r => __scan(r)", ROOTS_R026)
        # launcher in all mode scrolls instead of hiding
        await view(pg, "rd")
        R["all_launcher_rd"] = await pg.evaluate("() => ({layout: document.body.dataset.beLayout, rdTop: Math.round(document.getElementById('rd').closest('.win').getBoundingClientRect().top), stillAllVisible: !!document.getElementById('offers').offsetParent})")
        # ---- actions in all mode, one engine action per click ----
        async def act_count(sel):
            before = len(calls); await pg.click(sel); await pg.wait_for_timeout(350)
            while await pg.is_visible('#modal') and await pg.locator('#dialog [data-choice]').count():
                await pg.click('#dialog [data-choice] >> nth=0'); await pg.wait_for_timeout(250)
            return calls[before:]
        debt0 = await pg.evaluate("S.company.debt")
        await pg.fill('#fin-amt', '10')
        loan_all = await act_count('#btn-loan')
        debt1 = await pg.evaluate("S.company.debt")
        acts = {"loan_calls": loan_all, "debt_delta": round(debt1-debt0, 2)}
        cash0 = await pg.evaluate("S.company.cash")
        acts["accept"] = await act_count('[data-accept] >> nth=0')
        acts["research"] = await act_count('#btn-rd')
        acts["build"] = await act_count('#btn-build')
        acts["cash_changed"] = (await pg.evaluate("S.company.cash")) != cash0
        date0 = await pg.evaluate("S.date")
        await pg.click('#btn-next'); await pg.wait_for_timeout(1200)
        for _ in range(6):
            if await pg.is_visible('#modal'):
                btn = pg.locator('#dialog [data-choice], #dialog [data-close], #dialog button.primary').first
                if await btn.count(): await btn.click(); await pg.wait_for_timeout(300)
        acts["next_quarter"] = f"{date0} -> {await pg.evaluate('S.date')}"
        acts["layout_after_next"] = await pg.evaluate("document.body.dataset.beLayout")
        # save -> load round trip in all mode
        while await pg.is_visible('#modal'):
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
            if await pg.is_visible('#modal'):
                c = pg.locator('#dialog [data-close]').first
                if await c.count(): await c.click()
                else: break
        await pg.click('#btn-save'); await pg.wait_for_timeout(300)
        code = await pg.input_value('#save-text'); await pg.click('#dialog [data-close] >> nth=-1'); await pg.wait_for_timeout(200)
        await pg.click('#btn-load'); await pg.wait_for_timeout(300); await pg.fill('#load-text', code); await pg.click('#btn-doload'); await pg.wait_for_timeout(500)
        acts["save_load"] = {"codeLen": len(code), "dateAfterLoad": await pg.evaluate("S.date"), "modalOpen": await pg.is_visible('#modal'), "layout": await pg.evaluate("document.body.dataset.beLayout")}
        R["all_actions"] = acts
        # same loan in workstation mode -> compare call count
        while await pg.is_visible('#modal'):
            c = pg.locator('#dialog [data-close]').first
            if await c.count(): await c.click(); await pg.wait_for_timeout(200)
            else: break
        await setlayout(pg, "workstation"); await view(pg, "finance"); await pg.fill('#fin-amt', '10')
        R["loan_calls_workstation"] = await act_count('#btn-loan')
        # persistence
        await setlayout(pg, "all"); await pg.reload(); await pg.wait_for_selector("#app:not([hidden])")
        R["persist_after_reload"] = await pg.evaluate("({layout: document.body.dataset.beLayout, key: localStorage.getItem('chipwar.ui.layout.v1'), pressed: document.getElementById('be-layout-all').getAttribute('aria-pressed')})")
        await ctx.close()

        # ---------- 2. Dark mode, both layouts ----------
        ctx, pg, calls, ext = await mk("desk-dark", viewport={"width":1366,"height":768}, color_scheme="dark")
        R["contrast_dark_ws_overview"] = await pg.evaluate("r => __scan(r)", ROOTS_R026)
        await pg.screenshot(path=f"{OUT}/v_ws_dark_overview.png")
        await view(pg, "finance")
        R["contrast_dark_ws_finance_info"] = await pg.evaluate("r => __scan(r)", ['.be-main .win'])
        await setlayout(pg, "all")
        R["contrast_dark_all"] = await pg.evaluate("r => __scan(r)", ROOTS_R026)
        await pg.screenshot(path=f"{OUT}/v_all_dark_top.png")
        # EN mode
        await setlayout(pg, "workstation"); await view(pg, "dashboard")
        await pg.click('#btn-lang'); await pg.wait_for_timeout(300)
        R["en_cjk_new_ui"] = await pg.evaluate("r => __cjk(r)", ['.be-deskbar', '.be-launcher', '#be-layout-switch', '#be-dashboard', '#be-view-banner'])
        await setlayout(pg, "all")
        R["en_cjk_all_banner"] = await pg.evaluate("r => __cjk(r)", ['#be-view-banner', '.be-main > .bar'])
        await setlayout(pg, "workstation"); await view(pg, "dashboard")
        await pg.screenshot(path=f"{OUT}/v_en_dark_overview.png")
        await ctx.close()

        # ---------- 3. 1280x620 dialog vs deskbar ----------
        ctx, pg, calls, ext = await mk("short", viewport={"width":1280,"height":620})
        await view(pg, "rd"); await pg.click('#btn-tree'); await pg.wait_for_timeout(500)
        R["dialog_1280x620"] = await pg.evaluate("""() => { const d=document.getElementById('dialog').getBoundingClientRect(); const hit=document.elementFromPoint(640,19);
            return {dialogTop: Math.round(d.top), topStripHit: hit ? (hit.closest('.be-deskbar') ? 'DESKBAR' : (hit.closest('#modal') ? 'overlay/dialog' : hit.tagName)) : null}; }""")
        await pg.screenshot(path=f"{OUT}/v_dialog_1280x620.png")
        await ctx.close()

        # ---------- 4. Mobile 390x844, both layouts ----------
        ctx, pg, calls, ext = await mk("mobile", viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mob = {"innerWidth": await pg.evaluate("innerWidth")}
        for m in ["workstation", "all"]:
            await pg.tap(f'#be-layout-{m}'); await pg.wait_for_timeout(200)
            per = {}
            for v in VIEWS:
                loc = pg.locator(f'.be-launcher [data-be-target="{v}"]'); await loc.scroll_into_view_if_needed(); await loc.tap(); await pg.wait_for_timeout(150)
                per[v] = await pg.evaluate("() => ({overflow: document.documentElement.scrollWidth - innerWidth, layout: document.body.dataset.beLayout, view: document.body.dataset.beView})")
            mob[m] = per
            await pg.evaluate("window.scrollTo(0,0)")
            await pg.screenshot(path=f"{OUT}/v_mobile_{m}.png")
        R["mobile_390"] = mob
        await ctx.close()

        # ---------- 4b. Keyboard focus is visible (R-028 / R-026), both layouts ----------
        ctx, pg, calls, ext = await mk("focus", viewport={"width":1366,"height":768})
        focus = {}
        for m in ["workstation", "all"]:
            await setlayout(pg, m); await pg.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo(0,0)")
            seen, missing = 0, []
            for _ in range(40):
                await pg.keyboard.press("Tab")
                info = await pg.evaluate("""() => { const e=document.activeElement; if(!e||e===document.body) return null;
                    if(!e.closest('.be-deskbar,.be-launcher,#be-layout-switch,.be-main')) return null;
                    const cs=getComputedStyle(e); const ol=cs.outlineStyle!=='none' && parseFloat(cs.outlineWidth)>0; const sh=cs.boxShadow!=='none';
                    return {id:e.id||e.className||e.tagName, visible: ol||sh}; }""")
                if info: seen += 1; (not info["visible"]) and missing.append(info["id"])
            focus[m] = {"focusedControls": seen, "withoutIndicator": sorted(set(missing))}
        R["keyboard_focus_visible"] = focus
        await ctx.close()

        # ---------- 4c. Switching layouts in the middle of a game does not touch the game ----------
        ctx, pg, calls, ext = await mk("midgame", viewport={"width":1366,"height":768})
        await pg.click('#btn-next'); await pg.wait_for_timeout(1000)
        for _ in range(6):
            if await pg.is_visible('#modal'):
                bt = pg.locator('#dialog [data-choice], #dialog [data-close], #dialog button.primary').first
                if await bt.count(): await bt.click(); await pg.wait_for_timeout(300)
        d0 = await pg.evaluate("S.date"); n0 = len(calls)
        await setlayout(pg, "all"); await setlayout(pg, "workstation"); await setlayout(pg, "all")
        R["toggle_mid_game"] = {"dateBefore": d0, "dateAfter": await pg.evaluate("S.date"), "engineCallsDuringToggles": len(calls) - n0,
                                "layout": await pg.evaluate("document.body.dataset.beLayout")}
        await ctx.close()

        # ---------- 5. localStorage blocked ----------
        ctx, pg, calls, ext = await mk("nostorage", block_storage=True, viewport={"width":1366,"height":768})
        tut_blocked = await pg.evaluate("!!(document.querySelector('[data-tut=\"next\"]')||{}).offsetParent")
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)
        while await pg.is_visible('#modal'):
            await pg.click('#dialog button >> nth=0'); await pg.wait_for_timeout(250)
        r0 = await pg.evaluate("document.body.dataset.beLayout")
        await setlayout(pg, "all"); r1 = await pg.evaluate("document.body.dataset.beLayout")
        R["storage_blocked"] = {"default": r0, "afterToggle": r1, "tutorialAutoShownWhenStorageBlocked": tut_blocked}
        await ctx.close()
        R["page_errors"] = errs
        print(json.dumps(R, ensure_ascii=False, indent=1)); await b.close()
asyncio.run(main())
