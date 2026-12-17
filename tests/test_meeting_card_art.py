"""Regression check for negotiation and finance illustrated card faces in web/index.html.

Executes the real OCARD_ART / MCARD_COLOR / MCARD_ART / mcardKey / meetingCardHtml
code from web/index.html in Node.js against every card in cards.json, card_specials.json,
and finance_cards.json so no card ever falls back to blank artwork or broken markup.
"""
import json
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "web" / "index.html"
DATA = ROOT / "chipwar" / "data"

JS = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const payload = JSON.parse(fs.readFileSync(0, "utf8"));
const html = payload.html;

const start = html.indexOf("const OCARD_COLOR =");
const end = html.indexOf("function ocardInner(", start);
assert(start >= 0 && end > start, "Could not locate OCARD_COLOR..meetingCardHtml block in web/index.html");
assert(html.includes('attr: "data-meeting-card"'), "renderMeetingScreen must use meetingCardHtml");
assert(html.includes('attr: "data-fin-card"'), "renderFinScreen must use meetingCardHtml");

const ctx = {
  assert,
  T: (zh, _en) => zh,
  esc: s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])),
  stanceBadge: (stance, rules) => stance ? `<small class="stance">${stance}${rules && rules.relation === "win" ? " win" : ""}</small>` : "",
  specialLabel: (kind, stance) => `<small class="stance">${kind} ${stance}</small>`,
};
const probe = `
const results = [];
for (const group of ["meeting", "specials", "finance"]) {
  for (const card of DATA[group]) {
    const key = mcardKey(card);
    assert(MCARD_COLOR[key], group + ":" + card.id + " missing MCARD_COLOR for key " + key);
    assert(MCARD_ART[key] && MCARD_ART[key].includes("<"), group + ":" + card.id + " missing SVG MCARD_ART for key " + key);
    const out = meetingCardHtml({
      attr: group === "finance" ? "data-fin-card" : "data-meeting-card",
      id: card.id,
      name: card.name_zh || card.id,
      ap: card.ap || 1,
      playable: true,
      title: card.flavor_zh || "",
      card,
      tag: key,
      effects: "test +1",
      meta: ["meta"],
      reason: "",
    });
    assert(out.includes('viewBox="0 0 100 64"'), card.id + " must render 100x64 SVG viewBox");
    assert(out.includes('class="mc-art"'), card.id + " must include .mc-art");
    assert(out.includes(group === "finance" ? 'data-fin-card="' + card.id + '"' : 'data-meeting-card="' + card.id + '"'), card.id + " must preserve data attribute");
    if (card.special_kind) {
      assert(out.includes("mc-special"), card.id + " special card must have mc-special class");
    }
    results.push({ group, id: card.id, key });
  }
}

// Counter advantage ribbon vs disabled state
const winCard = meetingCardHtml({
  attr: "data-meeting-card",
  id: "price_quote",
  name: "競爭性報價",
  ap: 2,
  playable: true,
  card: { id: "price_quote", category: "price", stance: "TERMS", rules: { relation: "win", multiplier: 1.25 } },
  tag: "價格",
  effects: "價格 +3",
  meta: [],
  reason: "",
});
assert(winCard.includes("mc-win"), "counter-advantage card must have mc-win");
assert(winCard.includes("mc-ribbon") && winCard.includes("1.25"), "counter-advantage card must show counter ribbon");

const disabledCard = meetingCardHtml({
  attr: "data-fin-card",
  id: "fin_defer_application",
  name: "延後申請",
  ap: 1,
  playable: false,
  card: { id: "fin_defer_application", special: "defer", stance: "TERMS", effects: [{ criterion: "transparency", value: 1 }] },
  tag: "延後",
  effects: "資訊透明 +1",
  meta: [],
  reason: "行動點不足",
});
assert(disabledCard.includes(" disabled"), "unplayable card must have disabled attribute");
assert(disabledCard.includes('class="reason">行動點不足'), "unplayable card must render .reason");
assert(mcardKey({ id: "fin_defer_application", special: "defer", stance: "TERMS" }) === "defer");

// Special cards never show counter ribbon even if rules object is passed
const trapCard = meetingCardHtml({
  attr: "data-meeting-card",
  id: "sp_trap_terms",
  name: "反制：條件陷阱",
  ap: 1,
  playable: true,
  card: { id: "sp_trap_terms", category: "special", special_kind: "trap", stance: "TERMS", rules: { relation: "win", multiplier: 1.25 } },
  tag: "陷阱",
  effects: "",
  meta: [],
  reason: "",
});
assert(!trapCard.includes("mc-ribbon"), "special cards must not show counter ribbon");
assert(results.length >= 64, "expected at least 64 cards tested, got " + results.length);
`;

ctx.DATA = payload.data;
vm.runInNewContext(html.slice(start, end) + "\n" + probe, ctx, { timeout: 2000 });
console.log("PASS");
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is needed to execute browser card renderer")
def test_all_negotiation_and_finance_cards_render_illustrated_faces():
    payload = {
        "html": HTML.read_text(encoding="utf-8"),
        "data": {
            "meeting": json.loads((DATA / "cards.json").read_text(encoding="utf-8")),
            "specials": json.loads((DATA / "card_specials.json").read_text(encoding="utf-8"))["cards"],
            "finance": json.loads((DATA / "finance_cards.json").read_text(encoding="utf-8"))["cards"],
        },
    }
    res = subprocess.run(
        ["node", "-e", JS],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert res.returncode == 0, f"{res.stdout}\n{res.stderr}"
    assert "PASS" in res.stdout
