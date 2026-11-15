"""Formula validator for the T17 B2a technology-capability dataset."""
from __future__ import annotations
import json
from pathlib import Path


def _read(data_dir, name):
    return json.loads((Path(data_dir) / name).read_text(encoding="utf-8"))


def recompute(data_dir):
    cfg = _read(data_dir, "config.json")
    tree = _read(data_dir, "tech_tree.json")
    nodes = sorted(_read(data_dir, "tech_nodes.json"), key=lambda row: row["year"])
    hardware = _read(data_dir, "tech_hardware.json")
    doc = _read(data_dir, "tech_capability.json")
    settings = cfg.get("tech_capability", {})
    point_unit = float(settings.get("point_unit_cash", 0))
    threshold = float(settings.get("threshold_fraction", -1))
    if point_unit <= 0:
        raise ValueError("tech_capability.point_unit_cash must be positive")
    if not 0 <= threshold <= 1:
        raise ValueError("tech_capability.threshold_fraction must be between 0 and 1")
    tech_by_id = {row["id"]: row for row in tree}
    node_order = [row["name"] for row in nodes]
    node_cost = {row["name"]: row["rd_cost"] for row in nodes}
    hardware_by_id = {row["id"]: row for row in hardware.get("techs", [])}
    class_map = doc.get("class_to_domain", {})
    valid_domains = set(doc.get("domains", {}))
    cache = {}

    def closure(tid):
        if tid not in cache:
            found = set()
            for req in tech_by_id[tid].get("requires", []):
                found.add(req)
                found.update(closure(req))
            cache[tid] = found
        return cache[tid]

    def anchor(tid):
        if tech_by_id[tid]["kind"] == "node":
            return tid
        for node in node_order:
            if tid in closure(node):
                return node
        own = [node for node in node_order if node in closure(tid)]
        return own[-1] if own else node_order[0]

    weights_by_id = {}
    for tid in tech_by_id:
        hw = hardware_by_id.get(tid, {})
        weights = {}
        if hw.get("litho_generation"):
            weights["litho"] = weights.get("litho", 0) + 2
        for key in ("tools", "software", "materials"):
            for dep in hw.get(key, []):
                domain = class_map.get(dep)
                if domain is None or domain not in valid_domains:
                    raise ValueError(f"{tid}: missing/invalid class_to_domain mapping for '{dep}'")
                weights[domain] = weights.get(domain, 0) + 1
        weights_by_id[tid] = weights

    grants = {}
    for tid, tech in tech_by_id.items():
        if tech["kind"] == "node":
            base_cost = node_cost[tid] * cfg["node_cost_scale"]
        else:
            base_cost = tech.get("rd_cost_rel", 0.5) * node_cost[anchor(tid)] * cfg["enabler_cost_scale"]
        total_points = round(base_cost / point_unit)
        weights = weights_by_id[tid]
        total_weight = sum(weights.values())
        grants[tid] = ({domain: round(total_points * weight / total_weight)
                        for domain, weight in weights.items()
                        if round(total_points * weight / total_weight) > 0} if total_weight else {})

    computed = []
    for tech in tree:
        year = tech["year"]
        required = {}
        for domain in weights_by_id[tech["id"]]:
            historical = sum(row["grant"].get(domain, 0) for row in computed
                             if row["game_year"] <= year - 1)
            value = round(threshold * historical)
            if value:
                required[domain] = value
        computed.append({"id": tech["id"], "game_year": year,
                         "grant": grants[tech["id"]], "required": required})
    return doc, computed


def lint_tech_capability(data_dir=None):
    data_dir = Path(data_dir) if data_dir is not None else Path(__file__).parent / "data"
    errors = []
    try:
        doc, expected = recompute(data_dir)
        cfg = _read(data_dir, "config.json")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"cannot recompute capability data: {exc}"]
    if doc.get("basis") != "game_design":
        errors.append("basis must be 'game_design'")
    if doc.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    settings = cfg.get("tech_capability", {})
    if settings.get("hard") is not False:
        errors.append("B2a must remain soft: config.tech_capability.hard must be false")
    if settings.get("enabled") is not True:
        errors.append("B2a display must be enabled in config")
    if doc.get("formula", {}).get("point_unit_cash") != settings.get("point_unit_cash"):
        errors.append("formula.point_unit_cash does not match config")
    if doc.get("formula", {}).get("threshold_fraction") != settings.get("threshold_fraction"):
        errors.append("formula.threshold_fraction does not match config")
    actual = {row.get("id"): row for row in doc.get("techs", []) if isinstance(row, dict)}
    if set(actual) != {row["id"] for row in expected}:
        errors.append("techs ids do not match tech_tree.json")
    for row in expected:
        got = actual.get(row["id"])
        if got is None:
            continue
        if got.get("game_year") != row["game_year"]:
            errors.append(f"{row['id']}: game_year mismatch")
        if got.get("grant") != row["grant"]:
            errors.append(f"{row['id']}: grant mismatch; expected {row['grant']}, got {got.get('grant')}")
        if got.get("required") != row["required"]:
            errors.append(f"{row['id']}: required mismatch; expected {row['required']}, got {got.get('required')}")
        historical = {}
        for prior in expected:
            if prior["game_year"] <= row["game_year"] - 1:
                for domain, value in prior["grant"].items():
                    historical[domain] = historical.get(domain, 0) + value
        actual_required = got.get("required", {})
        for domain, need in actual_required.items():
            if need > historical.get(domain, 0):
                errors.append(f"{row['id']}: {domain} requirement {need} exceeds historical reference {historical.get(domain, 0)}")
    return errors


if __name__ == "__main__":
    errors = lint_tech_capability()
    for error in errors:
        print("ERROR", error)
    print(f"tech_capability.json: {len(errors)} errors")
    raise SystemExit(1 if errors else 0)
