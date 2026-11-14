import json
import shutil
from pathlib import Path
from chipwar.tech_hardware_lint import lint_tech_hardware
DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"
SOURCE_FILES = ("tech_hardware.json", "tech_tree.json", "litho.json")
def copied_data(tmp_path):
    for name in SOURCE_FILES: shutil.copy(DATA / name, tmp_path / name)
    return tmp_path
def read_doc(data_dir): return json.loads((data_dir / "tech_hardware.json").read_text(encoding="utf-8"))
def write_doc(data_dir, doc):
    (data_dir / "tech_hardware.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
def test_shipped_data_has_verified_litho_and_game_design_dependencies():
    errors, warnings = lint_tech_hardware(DATA)
    assert errors == []
    assert not any("krf: hvm_year is null" in w or "arf_dry: hvm_year is null" in w for w in warnings)
    assert any("g_line: hvm_year is null" in w for w in warnings) and any("high_na_exe: hvm_year is null" in w for w in warnings)
    doc = read_doc(DATA); by_id = {r["id"]: r for r in doc["litho_generations"]}
    assert (by_id["krf"]["pilot_year"], by_id["krf"]["hvm_year"]) == (1991, 1996)
    assert (by_id["arf_dry"]["pilot_year"], by_id["arf_dry"]["hvm_year"]) == (1999, 2001)
    assert (by_id["arf_immersion"]["pilot_year"], by_id["arf_immersion"]["hvm_year"]) == (2004, 2007)
    assert (by_id["euv_nxe"]["pilot_year"], by_id["euv_nxe"]["hvm_year"]) == (2010, 2018)
    assert (by_id["high_na_exe"]["pilot_year"], by_id["high_na_exe"]["hvm_year"]) == (2023, None)
    assert len(doc["equipment_items"]) == 24 and len(doc["software_items"]) == 8 and len(doc["material_records"]) == 19
    assert all(r["basis"] == "game_design" for r in doc["equipment_items"])
def test_lint_rejects_unknown_technology_and_litho_ids(tmp_path):
    data_dir = copied_data(tmp_path); doc = read_doc(data_dir)
    doc["techs"][0]["id"] = "not_a_tech"; doc["techs"][1]["litho_generation"] = "not_a_generation"; write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("unknown tech id" in e for e in errors) and any("unknown litho generation id" in e for e in errors)
def test_lint_rejects_unknown_tool_software_and_material_names(tmp_path):
    data_dir = copied_data(tmp_path); doc = read_doc(data_dir)
    doc["techs"][0]["tools"] = ["unknown_tool"]; doc["techs"][1]["software"] = ["unknown_software"]; doc["techs"][2]["materials"] = ["unknown_material"]; write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("unknown tools reference" in e for e in errors) and any("unknown software reference" in e for e in errors) and any("unknown materials reference" in e for e in errors)
def test_lint_rejects_bad_game_design_timeline_and_vendor_model_claims(tmp_path):
    data_dir = copied_data(tmp_path); doc = read_doc(data_dir); item = doc["equipment_items"][0]
    item["pilot_year"] = item["first_required_tech_year"]; item["vendor"] = "Real Vendor"; write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("must be 2–3 years before" in e for e in errors) and any("cannot name real vendors or models" in e for e in errors)
def test_verified_litho_entry_cannot_be_overwritten_by_game_design(tmp_path):
    data_dir = copied_data(tmp_path); doc = read_doc(data_dir); clone = dict(doc["equipment_items"][0]); clone["id"] = "krf"; doc["equipment_items"].append(clone); write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("verified entry 'krf' cannot be overwritten by game_design" in e for e in errors)
def test_lint_rejects_deprecated_litho_year_field(tmp_path):
    data_dir = copied_data(tmp_path); litho = json.loads((data_dir / "litho.json").read_text(encoding="utf-8"))
    litho["tool_generations"][0]["first_commercial_year"] = 1980
    (data_dir / "litho.json").write_text(json.dumps(litho), encoding="utf-8")
    errors, _ = lint_tech_hardware(data_dir)
    assert any("deprecated first_commercial_year" in e for e in errors)



def test_phase_b_rule_defaults_are_explicit_and_valid():
    doc = read_doc(DATA)
    assert doc["rule"]["phase_b_enabled"] is True
    assert doc["rule"]["max_parallel_projects"] == 2
    errors, _ = lint_tech_hardware(DATA)
    assert errors == []


def test_lint_rejects_invalid_phase_b_rule(tmp_path):
    data_dir = copied_data(tmp_path)
    doc = read_doc(data_dir)
    doc["rule"]["max_parallel_projects"] = 0
    doc["rule"]["predevelopment_start_fraction"] = 1.2
    write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("max_parallel_projects" in e for e in errors)
    assert any("predevelopment_start_fraction" in e for e in errors)
