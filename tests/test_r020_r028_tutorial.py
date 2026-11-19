"""R-020 + R-028: smoke-check all 10 tutorial spotlight targets against real UI routing.

Runs under pytest in CI with Node (no browser). This checks the actual routing
functions and exact tutorial-step selectors; browser geometry needs Playwright.
"""
from pathlib import Path
import shutil
import subprocess

import pytest


HTML = Path(__file__).resolve().parents[1] / "web" / "index.html"
JS = r"""
const assert = require("node:assert/strict"), vm = require("node:vm"), fs = require("node:fs");
const html = fs.readFileSync(0, "utf8");
const routeStart = html.indexOf("const BE_VIEW_LABELS =");
const routeEnd = html.indexOf("function beRenderDashboard()", routeStart);
const tutStart = html.indexOf("const TUTORIAL =");
assert(routeStart >= 0 && routeEnd > routeStart && tutStart > routeEnd);
const tutorial = html.slice(tutStart, html.indexOf("document.addEventListener(\"click\", async ev =>", tutStart));
assert(tutorial.includes("beRevealTutorialTarget(rawTarget)"));
const showBody = tutorial.slice(tutorial.indexOf("function show() {"), tutorial.indexOf("function start(", tutorial.indexOf("function show() {")));
assert(showBody.indexOf("beRevealTutorialTarget(rawTarget)") >= 0);
assert(showBody.indexOf("beRevealTutorialTarget(rawTarget)") < showBody.indexOf("const el = target()"));
assert(tutorial.includes("const freshGame = !!S && (S.history || []).length === 0"));
assert(tutorial.includes("beSwitchView(returnView, false)"));
assert(tutorial.includes("returnLayout = BE_LAYOUT"));
const stepMatch = tutorial.match(/const STEPS = (\[[\s\S]*?\]);/);
assert(stepMatch, "missing tutorial steps");
const steps = JSON.parse(stepMatch[1]);
assert.equal(steps.length, 10);
const expected = [".bar","#offers","#rd","#build","#finance","#log","#btn-next","#report","#rivals",".bar"];
assert.deepEqual(steps.map(x=>x.sel), expected);
const panelViews = ["fabs","fabs","fabs","orders","rd","fabs","finance","reports","reports","reports"];
const mk = (id, view = "") => ({
 id, hidden:true, dataset:view?{beView:view}:{}, attrs:{},
 setAttribute(k,v){this.attrs[k]=v;},
 classList:{toggle() {},add(){},remove(){}},
 closest(sel){if(sel === "[data-be-view]") return this.parent || null;
   if(sel === "#be-dashboard") return null; return this.parent || null;},
 scrollIntoView(){}
});
const nodes = new Map();
const $ = id => {if(!nodes.has(id))nodes.set(id,mk(id)); return nodes.get(id)};
const panels = panelViews.map((v,i)=>mk("panel"+i,v));
const directory = mk("directory","directory");
const views = {".bar":null,"#offers":"orders","#rd":"rd","#build":"fabs",
 "#finance":"finance","#log":"reports","#btn-next":null,"#report":"reports","#rivals":"fabs"};
const targets = Object.fromEntries(Object.entries(views).map(([sel,v])=>{
 const el=mk(sel);if(v)el.parent=panels.find(p=>p.dataset.beView===v);return [sel,el];
}));
const buttons=["all","workstation"].map(k=>({dataset:{beLayout:k},setAttribute(){}}));
const ctx={
 assert, $, panels, S:{lang:"zh"}, T:(zh,en)=>zh, localStorage:{getItem(){return null},setItem(){}},
 document:{body:{dataset:{}},querySelector(q){if(q===".be-main > .directory-panel")return directory;
   if(targets[q])return targets[q];return null},
 querySelectorAll(q){if(q===".be-grid .win[data-be-view]")return panels;
   if(q==="#be-layout-switch [data-be-layout]")return buttons;
   if(q===".be-launcher [data-be-target]")return [];return []}},
 window:{scrollTo(){}}, location:{hash:""}, history:{pushState(){}},
 beDefaultWindow(){},beActivateWindow(){}
};
const checks=`
beSetLayout("workstation",false);
beSwitchView("dashboard",false);
for(const item of __STEPS__){
 const el=document.querySelector(item.sel);
 beRevealTutorialTarget(el);
 const host=el.closest("[data-be-view]");
 if(host){
   assert.equal(BE_VIEW,host.dataset.beView);
   assert.equal(host.hidden,false);
   assert.equal($("be-module-grid").hidden,false);
 }else assert.equal($("be-dashboard").hidden,BE_VIEW!=="dashboard");
}
beSetLayout("all",false);
beSwitchView("dashboard",false);
for(const item of __STEPS__){
 const before=BE_VIEW;
 beRevealTutorialTarget(document.querySelector(item.sel));
 assert.equal(BE_VIEW,before,"all-mode must not change current view");
 assert.equal($("be-module-grid").hidden,false);
 assert(panels.every(p=>!p.hidden));
}
beSetLayout("workstation",false);
beSwitchView("finance",false);
assert.equal(BE_VIEW,"finance");
`.replaceAll("__STEPS__",JSON.stringify(steps));
vm.runInNewContext(html.slice(routeStart,routeEnd)+"\n"+checks,ctx,{timeout:2000});
console.log("R-020/R-028 ten-step navigation in both layouts PASS");
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required")
def test_tutorial_spotlight_targets_reveal_in_both_layouts():
    result = subprocess.run(
        ["node", "-e", JS],
        input=HTML.read_text(encoding="utf-8"),
        text=True, capture_output=True, timeout=20,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "PASS" in result.stdout
