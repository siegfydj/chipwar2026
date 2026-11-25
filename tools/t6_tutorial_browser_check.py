"""R-020 (T6 tutorial) browser checks with Playwright.

Run from the repository root (needs `pip install playwright` and a Chromium for it):

    python tools/t6_tutorial_browser_check.py --out t6_artifacts

What it does
- Builds the single-file web game with tools/build_web.py (the file players get) and serves it locally.
- Replaces only `loadPyodide`: the stub hands the page an `api` object whose calls go, synchronously, to the
  same `chipwar.webapi` module running in CPython in this process. The page script is not modified. This is
  for environments where the Pyodide CDN is blocked; with network access you can test the real page instead.
- Checks every R-020 acceptance item and writes `report.json` plus screenshots to --out.

Not part of CI (Playwright is not a CI dependency) and not under tests/ so pytest does not collect it.
`--root` points at another checkout (e.g. an older commit in a git worktree) to compare behaviour.
"""
from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
import tempfile
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PYODIDE_STUB = """
window.loadPyodide = async function () {
  function rpc(fn, args) {
    const x = new XMLHttpRequest();
    x.open("POST", "/__pyapi", false);              // synchronous, like Pyodide calls
    x.setRequestHeader("Content-Type", "application/json");
    x.send(JSON.stringify({ fn, args }));
    if (x.status !== 200) throw new Error("pyapi " + fn + ": " + x.status + " " + x.responseText);
    return x.responseText;
  }
  const api = new Proxy({}, { get(_, fn) {
    if (typeof fn !== "string" || fn === "then") return undefined;
    return (...args) => rpc(fn, args);
  } });
  return {
    FS: { mkdirTree() {}, writeFile() {} },          // sources come from the CPython checkout instead
    runPython() {},
    pyimport(name) { if (name !== "chipwar.webapi") throw new Error("unexpected module " + name); return api; },
  };
};
"""

# Step targets, copied from the tutorial script order; used only for reporting.
EXPECTED_TITLES_EN = ["Master the Overview", "Accept Orders", "Advance R&D", "Expand Fabs", "Secure Funding",
                      "Historical Choices", "Advance Time", "Review Reports", "Fierce Rivals", "Ultimate Goal"]
EXPECTED_TITLES_ZH = ["掌握全局", "承接訂單", "推進研發", "擴建廠房", "籌措資金",
                      "歷史抉擇", "推進局勢", "檢閱季報", "敵對競爭", "終局目標"]

MEASURE_JS = """() => {
  const card = document.getElementById("tut-card"), hole = document.getElementById("tut-hole");
  const title = document.getElementById("tut-title");
  const step = card.querySelector("h2 small");
  const r = e => { const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height, bottom: b.bottom, right: b.right }; };
  const holeRect = r(hole);
  // The tutorial frames el.closest('.win') || el; find the element under the hole centre as a cross-check.
  return {
    step: step ? step.textContent : null,
    title: title ? title.textContent : null,
    body: card.querySelector(".tut-body p") ? card.querySelector(".tut-body p").textContent : null,
    note: card.querySelector(".tut-note") ? card.querySelector(".tut-note").textContent : null,
    hole: holeRect,
    card: r(card),
    vw: window.innerWidth, vh: window.innerHeight,
    docScrollWidth: document.documentElement.scrollWidth,
    bodyScrollWidth: document.body.scrollWidth,
    tutorialHidden: document.getElementById("tutorial").hidden,
    modalHidden: document.getElementById("modal").hidden,
    dialogKind: document.getElementById("dialog").dataset.kind || null,
  };
}"""

TARGET_JS = """(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const t = el.closest(".win") || el, b = t.getBoundingClientRect();
  return { sel, framed: t.id ? "#" + t.id : t.className, w: b.width, h: b.height, x: b.x, y: b.y,
           visible: !!(t.offsetWidth || t.offsetHeight || t.getClientRects().length) };
}"""

STEP_SELECTORS = [".bar", "#offers", "#rd", "#build", "#finance", "#log", "#btn-next", "#report", "#rivals", ".bar"]
HOLE_PAD = 6  # TUTORIAL.place() pads the hole by 6px on each side; a hidden target gives a 12x12 hole


class Report:
    def __init__(self):
        self.checks = []

    def add(self, cid, criterion, passed, **detail):
        self.checks.append({"id": cid, "criterion": criterion, "passed": bool(passed), "detail": detail})
        print(("PASS " if passed else "FAIL ") + cid + " - " + criterion + (f"  {detail}" if not passed else ""))

    @property
    def ok(self):
        return all(c["passed"] for c in self.checks)


def make_server(root: Path, site: Path):
    sys.path.insert(0, str(root))
    webapi = importlib.import_module("chipwar.webapi")
    lock = threading.Lock()

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(site), **kw)

        def log_message(self, *a):
            pass

        def do_POST(self):
            if self.path != "/__pyapi":
                self.send_error(404)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            try:
                with lock:
                    out = getattr(webapi, body["fn"])(*body["args"])
                data = (out if isinstance(out, str) else json.dumps(out)).encode()
                self.send_response(200)
            except Exception as exc:  # report back to the page as an error
                data = repr(exc).encode()
                self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, webapi


def mid_game_save(webapi, quarters=3):
    """A save that has already played `quarters` quarters (history non-empty), like a returning player."""
    s = json.loads(webapi.new_game(42, "zh"))["state"]
    for _ in range(quarters):
        while s.get("pending_event"):
            s = json.loads(webapi.resolve(0))["state"]
        s = json.loads(webapi.next_quarter())["state"]
    assert len(s["history"]) == quarters, s["history"]
    return webapi.save_json(), s["date"]


def new_context(browser, base, errors, mobile=False):
    if mobile:
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True,
                                  has_touch=True, user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                                              "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"))
    else:
        ctx = browser.new_context(viewport={"width": 1400, "height": 900})

    def route(r):
        url = r.request.url
        if url.endswith("/pyodide.js"):
            r.fulfill(status=200, content_type="application/javascript", body=PYODIDE_STUB)
        elif url.startswith(base):
            r.continue_()
        else:
            r.abort()  # fonts and other third-party hosts; not needed for these checks

    ctx.route("**/*", route)
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    return ctx, page


def boot(page, base, storage=None):
    page.goto(base + "/blank.html")
    page.evaluate("s => { localStorage.clear(); for (const [k, v] of Object.entries(s)) localStorage.setItem(k, v); }",
                  storage or {})
    page.goto(base + "/index.html")
    page.wait_for_selector("#app:not([hidden])", timeout=30000)
    page.wait_for_timeout(1200)  # tutorial place() settles at 900ms


def tutorial_visible(page):
    return page.evaluate("() => !document.getElementById('tutorial').hidden")


def walk_steps(page, rep, label, shots: Path, mobile=False):
    """From step 1, press Next through all 10 steps; check each spotlight target and (mobile) layout."""
    results = []
    for k in range(10):
        page.wait_for_timeout(1000)
        m = page.evaluate(MEASURE_JS)
        t = page.evaluate(TARGET_JS, STEP_SELECTORS[k])
        page.screenshot(path=str(shots / f"{label}_step{k + 1:02d}.png"))
        row = {"step": m["step"], "title": m["title"], "target": t, "hole": m["hole"]}
        if mobile:
            row.update(vw=m["vw"], docScrollWidth=m["docScrollWidth"], bodyScrollWidth=m["bodyScrollWidth"], card=m["card"])
        results.append(row)
        ok_target = bool(t) and t["w"] > 0 and t["h"] > 0
        ok_hole = m["hole"]["w"] > 2 * HOLE_PAD and m["hole"]["h"] > 2 * HOLE_PAD
        ok_onscreen = m["hole"]["y"] < m["vh"] and m["hole"]["bottom"] > 0
        rep.add(f"c.{label}.step{k + 1}", f"[{label}] step {k + 1}/10 spotlight frames a visible target (w,h > 0)",
                ok_target and ok_hole and ok_onscreen and m["step"] == f"{k + 1} / 10",
                target=t, hole=m["hole"], step=m["step"])
        if mobile:
            no_hscroll = m["docScrollWidth"] <= m["vw"] and m["bodyScrollWidth"] <= m["vw"]
            docked = abs(m["card"]["x"] - 16) <= 1 and m["vh"] - m["card"]["bottom"] <= 40 and m["card"]["right"] <= m["vw"]
            rep.add(f"e.step{k + 1}", f"[390px] step {k + 1}: no horizontal scroll, card docked at the bottom",
                    no_hscroll and docked, vw=m["vw"], docScrollWidth=m["docScrollWidth"],
                    bodyScrollWidth=m["bodyScrollWidth"], card=m["card"], vh=m["vh"])
        page.click('[data-tut="next"]')
    return results


def run(root: Path, out: Path):
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screenshots"
    shots.mkdir(exist_ok=True)
    site = Path(tempfile.mkdtemp(prefix="t6site-"))
    subprocess.run([sys.executable, "tools/build_web.py", "--out", str(site / "index.html")], cwd=root, check=True)
    (site / "blank.html").write_text("<!doctype html><title>blank</title>")
    server, webapi = make_server(root, site)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    save_text, save_date = mid_game_save(webapi)
    rep, errors, steps = Report(), [], {}

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # --- Desktop, first visit: new game, nothing seen ---------------------------------------------------
        ctx, page = new_context(browser, base, errors)
        boot(page, base)
        m = page.evaluate(MEASURE_JS)
        hist = page.evaluate("() => S.history.length")
        page.screenshot(path=str(shots / "a1_new_game_autoshow.png"))
        rep.add("a.new_game_autoshow", "New game (no quarter played) auto-shows the tutorial at step 1",
                not m["tutorialHidden"] and m["step"] == "1 / 10" and hist == 0, step=m["step"], history=hist)
        rep.add("b.event_held", "The first-quarter event window is held while the tutorial runs",
                m["modalHidden"] and page.evaluate("() => !!S.pending_event"), modalHidden=m["modalHidden"])

        # (d) language switch inside the card, at step 1 and at step 6 (which also has a note)
        page.click('[data-tut="lang"]'); page.wait_for_timeout(400)
        m_en = page.evaluate(MEASURE_JS)
        page.screenshot(path=str(shots / "d_step01_en.png"))
        rep.add("d.step1_to_en", "Card language switch: step 1 title/body change to English",
                m_en["title"] == EXPECTED_TITLES_EN[0] and m_en["body"].startswith("President"), title=m_en["title"])
        for _ in range(5):
            page.click('[data-tut="next"]')
        page.wait_for_timeout(600)
        m6 = page.evaluate(MEASURE_JS)
        rep.add("d.step6_en", "Card stays English on later steps (step 6 title and note)",
                m6["title"] == EXPECTED_TITLES_EN[5] and (m6["note"] or "").startswith("When an event"), title=m6["title"], note=m6["note"])
        page.click('[data-tut="lang"]'); page.wait_for_timeout(400)
        m6zh = page.evaluate(MEASURE_JS)
        page.screenshot(path=str(shots / "d_step06_zh.png"))
        rep.add("d.step6_to_zh", "Card language switch back: step 6 title/note change to Chinese",
                m6zh["title"] == EXPECTED_TITLES_ZH[5] and (m6zh["note"] or "").startswith("事件發生時"), title=m6zh["title"])
        for _ in range(5):
            page.click('[data-tut="prev"]')
        page.wait_for_timeout(400)

        # (c) all 10 steps on desktop, then finish
        steps["desktop_1400x900"] = walk_steps(page, rep, "desktop", shots)
        page.wait_for_timeout(600)
        m = page.evaluate(MEASURE_JS)
        rep.add("b.finish_returns_event", "Finishing the tutorial brings the held event window back",
                m["tutorialHidden"] and not m["modalHidden"] and m["dialogKind"] == "event", dialogKind=m["dialogKind"])

        # Seen: reload must not auto-show again
        page.reload(); page.wait_for_selector("#app:not([hidden])"); page.wait_for_timeout(1500)
        rep.add("a.seen_no_autoshow", "After it has been seen, reloading does not auto-show it", not tutorial_visible(page))

        # (b) replay from the top button. While an event window is open its overlay covers the top bar (the
        # event dialog has no close button), so a player answers the event first, as here.
        page.click("[data-choice]:not([disabled])"); page.wait_for_timeout(600)
        page.click("#btn-tutorial"); page.wait_for_timeout(600)
        m = page.evaluate(MEASURE_JS)
        rep.add("b.button_replays", "Tutorial button replays from step 1",
                not m["tutorialHidden"] and m["step"] == "1 / 10", step=m["step"])
        page.keyboard.press("Escape"); page.wait_for_timeout(500)
        rep.add("b.button_replay_esc", "Esc ends a replayed tutorial", not tutorial_visible(page))
        page.click("#btn-tutorial"); page.wait_for_timeout(600)
        page.click('[data-tut="skip"]'); page.wait_for_timeout(500)
        rep.add("b.button_replay_skip", "Skip ends a replayed tutorial", not tutorial_visible(page))
        ctx.close()

        # (b) on the auto-shown first run, Esc and Skip each end it and hand the held event window back.
        # Auto-show happens once per browser, so each uses a fresh browser profile.
        for how in ("esc", "skip"):
            ctx, page = new_context(browser, base, errors)
            boot(page, base)
            held = page.evaluate(MEASURE_JS)
            if how == "esc":
                page.keyboard.press("Escape")
            else:
                page.click('[data-tut="skip"]')
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE_JS)
            page.screenshot(path=str(shots / f"b_after_{how}.png"))
            rep.add(f"b.{how}_ends_event_returns",
                    f"{'Esc' if how == 'esc' else 'Skip'} ends the auto-shown tutorial and the held event window comes back",
                    not held["tutorialHidden"] and held["modalHidden"] and m["tutorialHidden"] and not m["modalHidden"]
                    and m["dialogKind"] == "event", before_modalHidden=held["modalHidden"], dialogKind=m["dialogKind"])
            ctx.close()

        # --- Desktop, returning player: mid-game autosave, tutorial never seen in this browser --------------
        ctx, page = new_context(browser, base, errors)
        boot(page, base, {"chipwar.autosave.v1": save_text})
        hist = page.evaluate("() => S.history.length")
        page.screenshot(path=str(shots / "a2_midgame_autosave_no_autoshow.png"))
        rep.add("a.midgame_autosave_no_autoshow",
                f"Booting a mid-game autosave ({save_date}, {hist} quarters played) does not auto-show the tutorial",
                not tutorial_visible(page) and hist > 0, history=hist, date=page.evaluate("() => S.date"))
        if tutorial_visible(page):  # only on a failing build: close it so the remaining checks still run
            page.keyboard.press("Escape"); page.wait_for_timeout(400)
        page.click("#btn-tutorial"); page.wait_for_timeout(600)
        m = page.evaluate(MEASURE_JS)
        rep.add("b.button_midgame", "Tutorial button still works mid-game (manual replay is not limited)",
                not m["tutorialHidden"] and m["step"] == "1 / 10", step=m["step"])
        page.keyboard.press("Escape"); page.wait_for_timeout(400)
        # A new game started from the menu in this browser is a new game, so it auto-shows
        ctx.close()
        ctx, page = new_context(browser, base, errors)
        boot(page, base, {"chipwar.autosave.v1": save_text})
        if tutorial_visible(page):  # failing build only: it already used its one auto-show on the old game
            page.keyboard.press("Escape"); page.wait_for_timeout(400)
        page.click("#btn-new"); page.wait_for_selector('[data-new="normal"]'); page.click('[data-new="normal"]')
        page.wait_for_timeout(1500)
        m = page.evaluate(MEASURE_JS)
        rep.add("a.menu_new_game_autoshow", "Starting a new game from the menu (tutorial not seen yet) auto-shows it",
                not m["tutorialHidden"] and m["step"] == "1 / 10" and page.evaluate("() => S.history.length") == 0,
                step=m["step"])
        ctx.close()

        # --- 390px phone ---------------------------------------------------------------------------------
        ctx, page = new_context(browser, base, errors, mobile=True)
        boot(page, base)
        m = page.evaluate(MEASURE_JS)
        rep.add("e.viewport_390", "Phone lays out at 390 CSS px (viewport meta honoured) and auto-shows the tutorial",
                m["vw"] == 390 and not m["tutorialHidden"], innerWidth=m["vw"])
        steps["mobile_390x844"] = walk_steps(page, rep, "mobile", shots, mobile=True)
        ctx.close()
        browser.close()

    server.shutdown()
    rep.add("z.no_page_errors", "No uncaught page errors in any scenario", not errors, errors=errors[:5])
    report = {"commit": commit, "date": time.strftime("%Y-%m-%d"), "browser": "chromium (Playwright)",
              "pyodide": "stubbed: loadPyodide -> CPython chipwar.webapi over sync XHR",
              "passed": rep.ok, "total": len(rep.checks), "failed": [c["id"] for c in rep.checks if not c["passed"]],
              "checks": rep.checks, "steps": steps}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\n{'PASS' if rep.ok else 'FAIL'}: {len(rep.checks) - len(report['failed'])}/{len(rep.checks)} checks "
          f"(commit {commit}); report: {out / 'report.json'}")
    return rep.ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="t6_artifacts", help="directory for report.json and screenshots")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]), help="checkout to build and test")
    opts = ap.parse_args()
    sys.exit(0 if run(Path(opts.root).resolve(), Path(opts.out).resolve()) else 1)


if __name__ == "__main__":
    main()
