"""R-028: execute the real layout router against a small DOM contract in Node.

No Playwright dependency is needed for this fast CI regression check. The
full responsive/mobile/tutorial interaction still requires browser QA.
"""
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "web" / "index.html"

JS = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const html = fs.readFileSync(0, "utf8");
const start = html.indexOf("const BE_VIEW_LABELS =");
const end = html.indexOf("function beRenderDashboard()", start);
assert(start >= 0 && end > start, "Could not find actual R-028 router");
assert(html.includes('id="be-layout-all"'));
assert(html.includes('id="be-layout-workstation"'));
assert(html.includes('viewport-fit=cover'));
const entries = new Map(), scrolls = [], storage = new Map();
const element = (id) => ({
  id, hidden: true, dataset: {},
  textContent: "", attrs: {},
  classList: { toggle() {}, add() {}, remove() {} },
  setAttribute(key, value) { this.attrs[key] = value; },
  scrollIntoView() { scrolls.push(this.id); },
  getBoundingClientRect() { return { top: 500, bottom: 540 }; },
  closest() { return this.parent || this; }
});
const get = id => {
  if (!entries.has(id)) entries.set(id, element(id));
  return entries.get(id);
};
const views = ["fabs","fabs","fabs","orders","rd","fabs","finance","reports","reports","reports"];
const panels = views.map((view, i) => Object.assign(element("panel"+i), {
  dataset: { beView: view }
}));
const launchers = ["dashboard","fabs","orders","rd","finance","directory","reports"]
  .map(view => Object.assign(element("launcher-"+view), {dataset: {beTarget: view}}));
const buttons = ["all","workstation"].map(mode =>
  Object.assign(element("switch-"+mode), {dataset: {beLayout: mode}}));
const map = {dashboard:"be-dashboard",fabs:"fabs",orders:"offers",rd:"rd",
  finance:"finance",directory:"directory-list",reports:"report"};
for (const [view,id] of Object.entries(map)) {
  const target = get(id);
  target.parent = panels.find(p => p.dataset.beView === view) || target;
}
const directory = element("directory");
// Fixed Deskbar (bottom 38px) and sticky status bar (top 38px, 177px tall) -> 215px of chrome.
const deskbar = { getBoundingClientRect() { return { bottom: 38 }; } };
const statusBar = { offsetHeight: 177, css: { position: "sticky", top: "38px" } };
const location = { hash: "" };
const context = {
  assert, panels, buttons, scrolls, directory,
  S: {lang:"zh"},
  T: (zh,en) => zh,
  $: get, location,
  document: {
    body: {dataset: {}},
    querySelector(selector) {
      if (selector === ".be-main > .directory-panel") return directory;
      if (selector === ".be-deskbar") return deskbar;
      if (selector === ".be-main > .bar") return statusBar;
      return null;
    },
    querySelectorAll(selector) {
      if (selector === ".be-grid .win[data-be-view]") return panels;
      if (selector === ".be-launcher [data-be-target]") return launchers;
      if (selector === "#be-layout-switch [data-be-layout]") return buttons;
      return [];
    }
  },
  window: { scrollY: 0, scrollTo(opts) { scrolls.push(opts.top); } },
  getComputedStyle(el) { return el.css || { position: "static", top: "auto" }; },
  history: { pushState(_state,_title,hash) {location.hash = hash;} },
  beDefaultWindow() {},
  beActivateWindow() {},
  localStorage: {
    getItem(key) {return storage.get(key) || null;},
    setItem(key,val) {storage.set(key,val);}
  }
};
const asserts = `
assert.equal(BE_LAYOUT, "workstation");
beSetLayout(BE_LAYOUT, false);
assert.equal(document.body.dataset.beLayout, "workstation");
assert.equal($("be-module-grid").hidden, true);
assert.equal($("be-dashboard").hidden, false);
beSwitchView("finance", false);
assert.equal($("be-dashboard").hidden, true);
assert.equal($("be-module-grid").hidden, false);
assert.equal(panels.find(p => p.dataset.beView === "finance").hidden, false);
assert.equal(panels.find(p => p.dataset.beView === "orders").hidden, true);
const draft = { value: 73 };
$("fin-amt").draft = draft;
beSetLayout("all");
assert.equal(document.body.dataset.beLayout, "all");
assert.equal($("be-module-grid").hidden, false);
assert.equal($("be-dashboard").hidden, false);
assert.equal($("be-view-banner").hidden, false);
assert.equal(directory.hidden, false);
assert(panels.every(p => !p.hidden));
assert.equal($("fin-amt").draft, draft);
assert.equal(buttons.find(b=>b.dataset.beLayout==="all").attrs["aria-pressed"], "true");
assert.equal(localStorage.getItem("chipwar.ui.layout.v1"), "all");
beSwitchView("orders", true);
assert.equal(document.body.dataset.beLayout, "all");
// Section top 500 - (38 + 177 chrome) - 8 = 277: the jump lands below the Deskbar and sticky status bar.
assert(scrolls.includes(277), "all-in-one jump must clear the fixed chrome: " + scrolls.join(","));
assert.equal(BE_VIEW, "orders");
beSetLayout("workstation");
assert.equal(BE_VIEW, "orders");
assert.equal($("be-dashboard").hidden, true);
assert.equal(directory.hidden, true);
assert.equal(panels.find(p => p.dataset.beView === "orders").hidden, false);
assert.equal(panels.find(p => p.dataset.beView === "finance").hidden, true);
assert.equal($("fin-amt").draft.value, 73);
assert.equal(localStorage.getItem("chipwar.ui.layout.v1"), "workstation");
localStorage.getItem = () => { throw new Error("SecurityError"); };
assert.equal(beReadLayout(), "workstation");
localStorage.setItem = () => { throw new Error("QuotaExceededError"); };
beSetLayout("all");
assert.equal(document.body.dataset.beLayout, "all");
`;
vm.runInNewContext(html.slice(start,end) + "\n" + asserts, context, {timeout:2000});
console.log("R-028 router: existing DOM, both modes, input preservation, navigation, persistence and storage fallback PASS");
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is needed to execute browser routing code")
def test_layout_router_shared_dom_and_storage():
    result = subprocess.run(
        ["node", "-e", JS],
        input=HTML.read_text(encoding="utf-8"),
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "PASS" in result.stdout
