"""Validation for T17 technology/hardware dependency reference data."""
from __future__ import annotations
import json
import sys
from pathlib import Path
DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
REFERENCE_LISTS = {"tools": "equipment_classes", "software": "software_tiers", "materials": "material_items"}
RECORD_LISTS = {"equipment_items": ("equipment_classes", "tools"), "software_items": ("software_tiers", "software"), "material_records": ("material_items", "materials")}

def lint_tech_hardware(data_dir: Path | str | None = None) -> tuple[list[str], list[str]]:
    root = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    errors: list[str] = []; warnings: list[str] = []
    def read_json(name: str):
        try: return json.loads((root / name).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{name}: cannot read valid JSON ({exc})"); return None
    doc, tree, litho = read_json("tech_hardware.json"), read_json("tech_tree.json"), read_json("litho.json")
    config_path = root / "config.json"
    if config_path.exists():
        config = read_json("config.json")
        if isinstance(config, dict):
            time_rule = config.get("tech_time")
            if not isinstance(time_rule, dict):
                errors.append("config.json: tech_time must be an object")
            else:
                enabled = time_rule.get("enabled")
                if not isinstance(enabled, bool):
                    errors.append("config.json: tech_time.enabled must be boolean")
                elif enabled is not False:
                    errors.append("config.json: tech_time.enabled must remain false in this PR")
                fraction = time_rule.get("predevelopment_start_fraction")
                if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not 0 < fraction <= 1:
                    errors.append("config.json: tech_time.predevelopment_start_fraction must be in (0, 1]")
                slots = time_rule.get("max_parallel_projects")
                if isinstance(slots, bool) or not isinstance(slots, int) or slots < 1:
                    errors.append("config.json: tech_time.max_parallel_projects must be a positive integer")
    if not isinstance(doc, dict) or not isinstance(tree, list) or not isinstance(litho, dict): return errors, warnings
    tree_by_id = {r.get("id"): r for r in tree if isinstance(r, dict)}
    litho_rows = litho.get("tool_generations", []); litho_by_id = {r.get("id"): r for r in litho_rows if isinstance(r, dict)}
    registries = {}
    for field in ("equipment_classes", "software_tiers", "material_items"):
        vals = doc.get(field)
        if not isinstance(vals, list) or any(not isinstance(x, str) or not x.strip() for x in vals):
            errors.append(f"{field}: expected an array of non-empty strings"); registries[field] = set()
        else:
            if len(vals) != len(set(vals)): errors.append(f"{field}: duplicate values")
            registries[field] = set(vals)
    techs = doc.get("techs")
    if not isinstance(techs, list): errors.append("techs: expected an array"); techs = []
    seen_techs = set(); earliest = {}
    for i, t in enumerate(techs):
        if not isinstance(t, dict): errors.append(f"techs[{i}]: expected an object"); continue
        tid = t.get("id")
        if not isinstance(tid, str) or not tid: errors.append(f"techs[{i}]: missing id"); continue
        if tid in seen_techs: errors.append(f"{tid}: duplicate tech id")
        seen_techs.add(tid)
        if tid not in tree_by_id: errors.append(f"{tid}: unknown tech id (not in tech_tree.json)")
        if t.get("basis") not in ("verified", "game_design"): errors.append(f"{tid}: basis must be verified or game_design")
        for key, registry in REFERENCE_LISTS.items():
            refs = t.get(key, [])
            if not isinstance(refs, list): errors.append(f"{tid}: {key} must be an array"); continue
            for value in refs:
                if value not in registries[registry]: errors.append(f"{tid}: unknown {key} reference '{value}' (not in {registry})")
                elif isinstance(t.get("game_year"), int):
                    if value not in earliest or t["game_year"] < earliest[value][0]: earliest[value] = (t["game_year"], tid)
        generation = t.get("litho_generation")
        if generation is not None and generation not in litho_by_id: errors.append(f"{tid}: unknown litho generation id '{generation}' (not in litho.json)")
        for key in ("game_year", "min_rd_quarters"):
            v = t.get(key)
            if isinstance(v, bool) or not isinstance(v, int) or v < (1 if key == "min_rd_quarters" else 0): errors.append(f"{tid}: {key} must be a valid integer")
    seen_basis = {}
    def register_basis(rid, basis, where):
        if rid in seen_basis:
            prior = seen_basis[rid]
            if prior == "verified" and basis == "game_design": errors.append(f"{where}: verified entry '{rid}' cannot be overwritten by game_design")
            else: errors.append(f"{where}: duplicate data entry id '{rid}'")
        else: seen_basis[rid] = basis
    generations = doc.get("litho_generations")
    if not isinstance(generations, list): errors.append("litho_generations: expected an array"); generations = []
    seen = set()
    for i, g in enumerate(generations):
        if not isinstance(g, dict): errors.append(f"litho_generations[{i}]: expected an object"); continue
        gid = g.get("id")
        if not isinstance(gid, str) or not gid: errors.append(f"litho_generations[{i}]: missing id"); continue
        if gid in seen: errors.append(f"{gid}: duplicate litho generation id")
        seen.add(gid); register_basis(gid, g.get("basis", ""), f"litho_generations[{i}]")
        if g.get("basis") != "verified": errors.append(f"{gid}: lithography generations must have basis verified")
        if gid not in litho_by_id: errors.append(f"{gid}: unknown litho generation id (not in litho.json)")
        elif any(g.get(k) != litho_by_id[gid].get(k) for k in ("pilot_year", "hvm_year")): errors.append(f"{gid}: pilot_year/hvm_year do not match litho.json")
        for field in ("pilot_year", "hvm_year"):
            v = g.get(field)
            if v is None: warnings.append(f"{gid}: {field} is null (verified year not supplied)")
            elif isinstance(v, bool) or not isinstance(v, int) or not 1900 <= v <= 2100: errors.append(f"{gid}: {field} must be a year or null")
        p, h = g.get("pilot_year"), g.get("hvm_year")
        if isinstance(p, int) and isinstance(h, int) and h < p: errors.append(f"{gid}: hvm_year cannot be earlier than pilot_year")
        for field in ("pilot_basis", "hvm_basis"):
            if not isinstance(g.get(field), str) or not g[field].strip(): errors.append(f"{gid}: missing {field}")
    for gid in set(litho_by_id) - seen: errors.append(f"{gid}: missing litho generation record")
    for gid, row in litho_by_id.items():
        if "first_commercial_year" in row: errors.append(f"{gid}: deprecated first_commercial_year must be split into pilot_year/hvm_year")
        if row.get("data_basis") != "verified": errors.append(f"{gid}: litho.json data_basis must be verified")
    for record_list, (registry, field) in RECORD_LISTS.items():
        rows = doc.get(record_list)
        if not isinstance(rows, list): errors.append(f"{record_list}: expected an array"); continue
        by_id = {}
        for i, row in enumerate(rows):
            if not isinstance(row, dict): errors.append(f"{record_list}[{i}]: expected an object"); continue
            rid = row.get("id")
            if not isinstance(rid, str) or not rid: errors.append(f"{record_list}[{i}]: missing id"); continue
            register_basis(rid, row.get("basis", ""), f"{record_list}[{i}]"); by_id[rid] = row
            if rid not in registries[registry]: errors.append(f"{record_list}: unknown id '{rid}'")
            if row.get("basis") != "game_design": errors.append(f"{rid}: non-lithography dependency records must have basis game_design")
            if row.get("vendor") or row.get("model"): errors.append(f"{rid}: game_design entries cannot name real vendors or models")
            expected = earliest.get(rid)
            if expected is None: errors.append(f"{rid}: no technology references this dependency"); continue
            year, tid = expected
            if row.get("first_required_tech_id") != tid or row.get("first_required_tech_year") != year: errors.append(f"{rid}: first_required_tech does not match earliest tech-tree dependency")
            p, h = row.get("pilot_year"), row.get("hvm_year")
            if isinstance(p, bool) or not isinstance(p, int) or year-p not in (2,3): errors.append(f"{rid}: game_design pilot_year must be 2–3 years before first required tech ({year})")
            if isinstance(h, bool) or not isinstance(h, int) or h-year not in (1,2): errors.append(f"{rid}: game_design hvm_year must be 1–2 years after first required tech ({year})")
            if isinstance(p, int) and p >= year: errors.append(f"{rid}: game_design class must be available before first required tech {tid}")
            for nf in ("name_zh","name_en","generation_name_zh","generation_name_en","timeline_note"):
                if not isinstance(row.get(nf), str) or not row[nf].strip(): errors.append(f"{rid}: missing {nf}")
        for rid in sorted(registries[registry]-set(by_id)): errors.append(f"{record_list}: missing metadata record for '{rid}'")
    return errors, warnings

def main() -> int:
    errors, warnings = lint_tech_hardware()
    for w in warnings: print("WARN ", w)
    for e in errors: print("ERROR", e)
    print(f"tech_hardware.json: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0

if __name__ == "__main__": sys.exit(main())
