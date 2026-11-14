import copy
import json
import shutil
from pathlib import Path

from chipwar.tech_hardware_lint import lint_tech_hardware


DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"
SOURCE_FILES = ("tech_hardware.json", "tech_tree.json", "litho.json")


def copied_data(tmp_path):
    for name in SOURCE_FILES:
        shutil.copy(DATA / name, tmp_path / name)
    return tmp_path


def read_doc(data_dir):
    path = data_dir / "tech_hardware.json"
    return json.loads(path.read_text(encoding="utf-8"))


def write_doc(data_dir, doc):
    (data_dir / "tech_hardware.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def test_shipped_tech_hardware_has_valid_references_and_explicit_unknown_year_warnings():
    errors, warnings = lint_tech_hardware(DATA)
    assert errors == []
    assert any("g_line: pilot_year is null" in warning for warning in warnings)
    assert any("krf: hvm_year is null" in warning for warning in warnings)
    doc = json.loads((DATA / "tech_hardware.json").read_text(encoding="utf-8"))
    immersion = next(row for row in doc["litho_generations"] if row["id"] == "arf_immersion")
    high_na = next(row for row in doc["litho_generations"] if row["id"] == "high_na_exe")
    assert (immersion["pilot_year"], immersion["hvm_year"]) == (2004, 2007)
    assert high_na["pilot_year"] == 2023 and high_na["hvm_year"] is None
    assert "forecast" in high_na["hvm_outlook"]


def test_lint_rejects_unknown_technology_and_litho_ids(tmp_path):
    data_dir = copied_data(tmp_path)
    doc = read_doc(data_dir)
    doc["techs"][0]["id"] = "not_a_tech"
    doc["techs"][1]["litho_generation"] = "not_a_generation"
    write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("unknown tech id" in error for error in errors)
    assert any("unknown litho generation id" in error for error in errors)


def test_lint_rejects_unknown_tool_software_and_material_names(tmp_path):
    data_dir = copied_data(tmp_path)
    doc = read_doc(data_dir)
    doc["techs"][0]["tools"] = ["unknown_tool"]
    doc["techs"][1]["software"] = ["unknown_software"]
    doc["techs"][2]["materials"] = ["unknown_material"]
    write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("unknown tools reference" in error for error in errors)
    assert any("unknown software reference" in error for error in errors)
    assert any("unknown materials reference" in error for error in errors)


def test_lint_rejects_duplicate_fixed_values_and_hvm_before_pilot(tmp_path):
    data_dir = copied_data(tmp_path)
    doc = read_doc(data_dir)
    doc["equipment_classes"].append(doc["equipment_classes"][0])
    krf = next(row for row in doc["litho_generations"] if row["id"] == "krf")
    krf["hvm_year"] = 1990
    write_doc(data_dir, doc)
    errors, _ = lint_tech_hardware(data_dir)
    assert any("equipment_classes: duplicate values" in error for error in errors)
    assert any("hvm_year cannot be earlier than pilot_year" in error for error in errors)
