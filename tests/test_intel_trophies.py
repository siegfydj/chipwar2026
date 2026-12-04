"""PR-019 regression tests: PlayStation Trophy-style Company Directory intel unlocks.

Covers schema/reachability lint, off-by-default isolation, bit-identical engine
determinism, Turn-0 clean lock + event/node/contract/rival unlock progression,
and real web/index.html DOM + cross-run localStorage behavior in Node.js.
"""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from chipwar import intel_trophies as it
from chipwar import webapi as w
from chipwar.engine import SemiconductorEngine
from chipwar.intel_trophies_lint import lint_intel_trophies


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "chipwar" / "data"
HTML = ROOT / "web" / "index.html"


def test_intel_trophies_lint_passes_with_zero_errors():
    assert lint_intel_trophies(DATA) == []


def test_off_by_default_and_zero_engine_side_effects():
    cfg = json.loads((DATA / "config.json").read_text(encoding="utf-8"))
    assert cfg["intel_trophies"]["enabled"] is False

    a = SemiconductorEngine(seed=17, lang="zh")
    b = SemiconductorEngine(seed=17, lang="zh")
    b.cfg["intel_trophies"]["enabled"] = True

    assert it.view(a) == {"enabled": False}
    assert it.view(b)["enabled"] is True

    for _ in range(12):
        a.pending_event = None
        b.pending_event = None
        a.step_quarter()
        b.step_quarter()
        it.view(b)

    assert a.player.cash == b.player.cash
    assert a.player.trust == b.player.trust
    assert a.player.share_price == b.player.share_price
    assert a.rng.getstate() == b.rng.getstate()


def test_turn_zero_starts_locked_and_unlocks_on_events_nodes_contracts_and_rivals():
    g = SemiconductorEngine(seed=3, lang="zh")
    g.cfg["intel_trophies"]["enabled"] = True

    # Opening event is still pending before player clicks a choice -> 0 unlocked
    assert g.pending_event and g.pending_event["id"] == "tsmc_founded"
    assert it.evaluate(g) == []

    # Resolving the opening event unlocks Xilinx & Realtek early foundry profiles/milestones
    g.pending_event = None
    unlocked = set(it.evaluate(g))
    assert {"xilinx:profile", "xilinx:m0", "realtek:profile", "realtek:m0"} <= unlocked

    # Researching 28nm unlocks 28nm milestones across multiple companies
    g.player.unlocked_nodes.append("28nm")
    unlocked = set(it.evaluate(g))
    assert "qualcomm:m1" in unlocked and "mediatek:m2" in unlocked and "cirrus_logic:notes" in unlocked

    # Contracting with NVIDIA unlocks NVIDIA profile, m0, and gold notes
    g.player.relations["NVIDIA"] = 60.0
    unlocked = set(it.evaluate(g))
    assert {"nvidia:profile", "nvidia:m0", "nvidia:notes"} <= unlocked

    # Playing as UMC unlocks UMC profile and 2um rival history
    g_umc = SemiconductorEngine(seed=3, lang="zh", company="umc")
    g_umc.cfg["intel_trophies"]["enabled"] = True
    g_umc.pending_event = None
    assert {"umc:profile", "umc:r0"} <= set(it.evaluate(g_umc))


def test_webapi_state_exposes_intel_trophies():
    json.loads(w.new_game(5, "zh"))
    st = w.state()
    assert st["intel_trophies"] == {"enabled": False}
    w.G.cfg["intel_trophies"]["enabled"] = True
    st_on = w.state()
    assert st_on["intel_trophies"]["enabled"] is True
    assert isinstance(st_on["intel_trophies"]["unlocked"], list)


NODE_JS = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const payload = JSON.parse(fs.readFileSync(0, "utf8"));
const html = payload.html;

const start = html.indexOf("const INTEL_TROPHY =");
const end = html.indexOf("function render() {", start);
assert(start >= 0 && end > start, "Could not locate INTEL_TROPHY..renderDirectory block");

const dom = new Map();
const makeEl = id => ({ id, hidden: false, textContent: "", innerHTML: "", dataset: {}, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
const getEl = id => { if (!dom.has(id)) dom.set(id, makeEl(id)); return dom.get(id); };
const storage = new Map();
const banners = [];
const sounds = [];

const ctx = {
  assert, banners, sounds, storage,
  S: { lang: "zh", intel_trophies: { enabled: true, unlocked: [] } },
  DIRECTORY: payload.directory,
  DIRECTORY_FILTER: "all",
  INTEL_UNLOCKS: payload.unlocks.companies,
  $: getEl,
  T: (zh, en) => ctx.S && ctx.S.lang === "en" ? en : zh,
  esc: s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])),
  FX: { banner: (t, d, k) => banners.push({ t, d, k }) },
  SFX: { play: (name) => sounds.push(name) },
  document: { querySelectorAll: () => [] },
  localStorage: {
    getItem: k => storage.has(k) ? storage.get(k) : null,
    setItem: (k, v) => storage.set(k, String(v)),
    removeItem: k => storage.delete(k),
  },
};

const script = html.slice(start, end) + `
// 1. All locked initially: company names visible, milestone & notes text NOT leaked, inline hints shown
renderDirectory();
const listHtml0 = $("directory-list").innerHTML;
assert(listHtml0.includes("輝達"), "company name must stay visible when locked");
assert(listHtml0.includes("聯華電子"), "rival name must stay visible when locked");
assert(listHtml0.includes("？？？"), "locked items must render ??? mask");
assert(listHtml0.includes("解鎖："), "inline unlock condition must be shown next to ???");
assert(!listHtml0.includes("RIVA 128ZX"), "locked milestone text must not leak into DOM");
assert(!listHtml0.includes("H100 採用 4N"), "locked milestone text must not leak into DOM");
assert(!listHtml0.includes("GPU 與 AI 霸主"), "locked strategic notes must not leak into DOM");
assert($("trophy-summary").hidden === false, "trophy summary bar must be visible");
assert.equal(banners.length, 0, "initial boot sync must not fire notification banner");

// 2. Unlock multiple trophies in one step -> single merged banner + single chime + cross-run localStorage save
S.intel_trophies.unlocked = ["nvidia:profile", "nvidia:m0", "nvidia:notes"];
renderDirectory();
assert.equal(banners.length, 1, "multiple unlocks in one step must merge into 1 banner");
assert.equal(sounds.length, 1, "multiple unlocks in one step must play 1 chime");
assert.equal(sounds[0], "trophyGold", "unlocking a gold trophy should play trophyGold");
const listHtml1 = $("directory-list").innerHTML;
assert(listHtml1.includes("RIVA 128ZX"), "unlocked milestone must now appear");
assert(listHtml1.includes("GPU 與 AI 霸主"), "unlocked notes must now appear");
assert(!listHtml1.includes("H100 採用 4N"), "still-locked milestone must remain hidden");
assert(storage.has("chipwar.intel_trophies.v1"), "unlocked trophies must persist in localStorage");

// 3. Cross-run persistence: new run with empty unlocked keeps previous run's unlocks
S.intel_trophies.unlocked = [];
renderDirectory();
assert($("directory-list").innerHTML.includes("RIVA 128ZX"), "cross-run trophies must survive new run");

// 4. Complete all trophies for Realtek (profile + m0 + notes) -> Platinum card
S.intel_trophies.unlocked = ["realtek:profile", "realtek:m0", "realtek:notes"];
renderDirectory();
assert($("directory-list").innerHTML.includes("is-platinum"), "fully unlocked company must earn platinum class");
assert($("directory-list").innerHTML.includes("白金"), "platinum label must appear");

// 5. Reset clears localStorage and re-locks items
S.intel_trophies.unlocked = [];
INTEL_TROPHY.reset();
renderDirectory();
assert(!storage.has("chipwar.intel_trophies.v1"), "reset must remove localStorage key");
assert(!$("directory-list").innerHTML.includes("RIVA 128ZX"), "reset must re-lock milestone");

// 6. Storage SecurityError graceful fallback
localStorage.getItem = () => { throw new Error("SecurityError"); };
localStorage.setItem = () => { throw new Error("QuotaExceededError"); };
INTEL_TROPHY.reset();
S.intel_trophies.unlocked = ["xilinx:profile"];
renderDirectory();
assert($("directory-list").innerHTML.includes("賽靈思"));

// 7. Disabled flag keeps legacy directory with summary hidden
S.intel_trophies = { enabled: false };
renderDirectory();
assert($("trophy-summary").hidden === true, "trophy summary must stay hidden when feature is off");
assert($("directory-list").innerHTML.includes("H100 採用 4N"), "legacy directory shows full history when off");
`;

vm.runInNewContext(script, ctx, { timeout: 2000 });
console.log("PASS");
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is needed to test browser trophy DOM")
def test_intel_trophies_frontend_dom_masking_and_cross_run_persistence():
    payload = {
        "html": HTML.read_text(encoding="utf-8"),
        "directory": json.loads((DATA / "directory.json").read_text(encoding="utf-8")),
        "unlocks": json.loads((DATA / "intel_unlocks.json").read_text(encoding="utf-8")),
    }
    res = subprocess.run(
        ["node", "-e", NODE_JS],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert res.returncode == 0, f"{res.stdout}\n{res.stderr}"
    assert "PASS" in res.stdout
