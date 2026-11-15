import json
import shutil
from pathlib import Path

from chipwar import SemiconductorEngine
from chipwar import engine as engine_module
from chipwar.save import from_dict, to_dict
from chipwar.tech_capability import snapshot
from chipwar.tech_capability_lint import lint_tech_capability

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "chipwar" / "data"


def test_capability_data_matches_formula():
    assert lint_tech_capability(DATA) == []


def _copy_inputs(tmp_path):
    for name in ("config.json", "tech_tree.json", "tech_nodes.json", "tech_hardware.json", "tech_capability.json"):
        shutil.copy(DATA / name, tmp_path / name)


def test_lint_detects_grant_mismatch(tmp_path):
    _copy_inputs(tmp_path)
    path = tmp_path / "tech_capability.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["techs"][3]["grant"]["process"] += 1
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert any("grant mismatch" in error for error in lint_tech_capability(tmp_path))


def test_lint_detects_requirement_above_reference_curve(tmp_path):
    _copy_inputs(tmp_path)
    path = tmp_path / "tech_capability.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["techs"][-1]["required"]["litho"] += 999
    path.write_text(json.dumps(doc), encoding="utf-8")
    errors = lint_tech_capability(tmp_path)
    assert any("required mismatch" in error for error in errors)
    assert any("exceeds historical reference" in error for error in errors)


def test_operating_experience_is_capped_and_read_only():
    g = SemiconductorEngine(seed=3)
    assert g.cfg["tech_capability"]["hard"] is False
    for _ in range(200):
        g._award_tech_capability_experience()
    assert g.player.tech_capability_experience
    assert all(value <= g.cfg["tech_capability"]["experience_cap_per_domain"]
               for value in g.player.tech_capability_experience.values())
    points = snapshot(g)
    assert points and points["enabled"] is True
    assert all(row["points"] >= row["completed_points"] for row in points["domains"])


def test_old_v4_save_loads_and_rebuilds_completed_grants():
    g = SemiconductorEngine(seed=9)
    saved = to_dict(g)
    saved["version"] = 4
    saved["player"].pop("tech_capability_experience", None)
    restored = from_dict(saved)
    assert restored.player.tech_capability_experience == {}
    assert snapshot(restored)["domains"] == snapshot(g)["domains"]


def test_disabled_capability_does_not_change_simulation_history(monkeypatch):
    from tools.simulate import bot_turn
    original = engine_module.load_json

    def with_disabled(name):
        data = original(name)
        if name == "config.json":
            data = dict(data)
            settings = dict(data.get("tech_capability", {}))
            settings["enabled"] = False
            settings["hard"] = False
            data["tech_capability"] = settings
        return data

    def without_feature(name):
        data = original(name)
        if name == "config.json":
            data = dict(data)
            data.pop("tech_capability", None)
        return data

    monkeypatch.setattr(engine_module, "load_json", with_disabled)
    enabled_off = SemiconductorEngine(seed=17, company="tsmc")
    monkeypatch.setattr(engine_module, "load_json", without_feature)
    baseline = SemiconductorEngine(seed=17, company="tsmc")
    for _ in range(20):
        for game in (enabled_off, baseline):
            if game.game_over:
                continue
            bot_turn(game)
            if not game.pending_event and not game.game_over:
                game.step_quarter()
    assert enabled_off.history == baseline.history
    assert to_dict(enabled_off) == to_dict(baseline)


def test_public_state_keeps_fog_of_war_for_capability():
    from chipwar import webapi
    webapi.new_game(seed=3)
    state = json.loads(webapi.get_state())["state"]
    masked = [row for row in state["techs"] if "status" not in row]
    shown = [row for row in state["techs"] if "status" in row]
    assert masked and shown
    assert all(row == {"hidden": True, "kind": row["kind"]} for row in masked)
    assert all("capability" in row for row in shown)
    public = state["tech_capability"]
    assert "techs" not in public
    assert set(public) <= {"enabled", "hard", "domains", "reference_curve"}
    assert public["reference_curve"][-1]["year"] == state["year"]

