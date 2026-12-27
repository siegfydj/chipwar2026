"""R-041 playtest presets (decisions/PR-021, F11): an opt-in URL switch, defaults untouched."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "web/index.html").read_text(encoding="utf-8")
CFG = json.loads((ROOT / "chipwar/data/config.json").read_text(encoding="utf-8"))


def _presets():
    block = HTML[HTML.index("const PRESETS = {"):HTML.index("};", HTML.index("const PRESETS = {"))]
    return {m.group(1): re.findall(r'"([a-z_]+)"', m.group(2)) for m in re.finditer(r"(\w+): \[([^\]]*)\]", block)}


def test_presets_name_real_flags_that_are_off_by_default():
    p = _presets()
    assert set(p) == {"minigames", "full"}
    assert set(p["minigames"]) <= set(p["full"])
    for flag in p["full"]:
        assert flag in CFG and CFG[flag]["enabled"] is False, flag


def test_switch_only_touches_listed_flags_before_engine_boots():
    body = HTML[HTML.index("function presetFlags"):HTML.index("function presetUrl")]
    assert "PRESETS[name].forEach" in body and "enabled: true" in body
    boot = HTML[HTML.index("async function boot()"):HTML.index('py.FS.mkdirTree("/home/pyodide/chipwar/data")')]
    assert 'files["data/config.json"] = presetFlags(files["data/config.json"])' in boot


def test_new_game_dialog_offers_presets():
    assert "${presetRowHtml()}" in HTML[HTML.index("function showNew"):]
