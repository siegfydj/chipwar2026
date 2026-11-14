"""Validation for the T17 technology/hardware dependency reference data.

Run directly with: python -m chipwar.tech_hardware_lint
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
REFERENCE_LISTS = {
    "tools": "equipment_classes",
    "software": "software_tiers",
    "materials": "material_items",
}


def lint_tech_hardware(data_dir: Path | str | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for tech_hardware.json and its source registries."""
    root = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    errors: list[str] = []
    warnings: list[str] = []

    def read_json(name: str):
        path = root / name
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{name}: cannot read valid JSON ({exc})")
            return None

    doc = read_json("tech_hardware.json")
    tree = read_json("tech_tree.json")
    litho = read_json("litho.json")
    if not isinstance(doc, dict) or not isinstance(tree, list) or not isinstance(litho, dict):
        return errors, warnings

    tech_ids = {row.get("id") for row in tree if isinstance(row, dict)}
    litho_rows = litho.get("tool_generations", [])
    litho_ids = {row.get("id") for row in litho_rows if isinstance(row, dict)}

    registries: dict[str, set[str]] = {}
    for field in ("equipment_classes", "software_tiers", "material_items"):
        values = doc.get(field)
        if not isinstance(values, list) or any(not isinstance(x, str) or not x.strip() for x in values):
            errors.append(f"{field}: expected an array of non-empty strings")
            registries[field] = set()
            continue
        if len(values) != len(set(values)):
            errors.append(f"{field}: duplicate values")
        registries[field] = set(values)

    techs = doc.get("techs")
    if not isinstance(techs, list):
        errors.append("techs: expected an array")
        techs = []
    seen_techs: set[str] = set()
    for index, tech in enumerate(techs):
        if not isinstance(tech, dict):
            errors.append(f"techs[{index}]: expected an object")
            continue
        tid = tech.get("id")
        if not isinstance(tid, str) or not tid:
            errors.append(f"techs[{index}]: missing id")
            tid = f"index_{index}"
        if tid in seen_techs:
            errors.append(f"{tid}: duplicate tech id")
        seen_techs.add(tid)
        if tid not in tech_ids:
            errors.append(f"{tid}: unknown tech id (not in tech_tree.json)")
        for key, registry_name in REFERENCE_LISTS.items():
            refs = tech.get(key, [])
            if not isinstance(refs, list):
                errors.append(f"{tid}: {key} must be an array")
                continue
            allowed = registries[registry_name]
            for value in refs:
                if value not in allowed:
                    errors.append(f"{tid}: unknown {key} reference '{value}' (not in {registry_name})")
        generation = tech.get("litho_generation")
        if generation is not None and generation not in litho_ids:
            errors.append(f"{tid}: unknown litho generation id '{generation}' (not in litho.json)")
        for key in ("game_year", "min_rd_quarters"):
            value = tech.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < (1 if key == "min_rd_quarters" else 0):
                errors.append(f"{tid}: {key} must be a valid integer")

    generations = doc.get("litho_generations")
    if not isinstance(generations, list):
        errors.append("litho_generations: expected an array")
        generations = []
    seen_generations: set[str] = set()
    for index, generation in enumerate(generations):
        if not isinstance(generation, dict):
            errors.append(f"litho_generations[{index}]: expected an object")
            continue
        gid = generation.get("id")
        if not isinstance(gid, str) or not gid:
            errors.append(f"litho_generations[{index}]: missing id")
            gid = f"index_{index}"
        if gid in seen_generations:
            errors.append(f"{gid}: duplicate litho generation id")
        seen_generations.add(gid)
        if gid not in litho_ids:
            errors.append(f"{gid}: unknown litho generation id (not in litho.json)")
        for field in ("pilot_year", "hvm_year"):
            value = generation.get(field)
            if value is None:
                warnings.append(f"{gid}: {field} is null (not established by the verified audit)")
            elif isinstance(value, bool) or not isinstance(value, int) or not 1900 <= value <= 2100:
                errors.append(f"{gid}: {field} must be a year or null")
        pilot, hvm = generation.get("pilot_year"), generation.get("hvm_year")
        if isinstance(pilot, int) and not isinstance(pilot, bool) and isinstance(hvm, int) and not isinstance(hvm, bool) and hvm < pilot:
            errors.append(f"{gid}: hvm_year cannot be earlier than pilot_year")
        lead = generation.get("lead_time_quarters_design_value")
        if isinstance(lead, bool) or not isinstance(lead, int) or lead < 1:
            errors.append(f"{gid}: lead_time_quarters_design_value must be a positive integer")
        for field in ("pilot_basis", "hvm_basis"):
            if not isinstance(generation.get(field), str) or not generation[field].strip():
                errors.append(f"{gid}: missing {field}")

    missing_generations = litho_ids - seen_generations
    for gid in sorted(missing_generations):
        errors.append(f"{gid}: missing litho generation record")
    return errors, warnings


def main() -> int:
    errors, warnings = lint_tech_hardware()
    for warning in warnings:
        print("WARN ", warning)
    for error in errors:
        print("ERROR", error)
    print(f"tech_hardware.json: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
