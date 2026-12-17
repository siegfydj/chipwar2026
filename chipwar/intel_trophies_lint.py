"""Schema and cross-reference lint for PR-019 intel_unlocks.json and config.intel_trophies."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

VALID_TIERS = {"bronze", "silver", "gold"}
VALID_PRED_TYPES = {
    "event",
    "node",
    "client_seen",
    "client_contract",
    "rival_active",
    "rival_node",
    "company_is",
}


def _lint_rule(label: str, rule: object, refs: dict, errors: List[str]) -> None:
    if not isinstance(rule, dict):
        errors.append(f"{label}: rule must be an object")
        return
    if rule.get("tier") not in VALID_TIERS:
        errors.append(f"{label}: invalid tier {rule.get('tier')!r}")
    if not isinstance(rule.get("hint_zh"), str) or not rule["hint_zh"].strip():
        errors.append(f"{label}: missing hint_zh")
    if not isinstance(rule.get("hint_en"), str) or not rule["hint_en"].strip():
        errors.append(f"{label}: missing hint_en")
    preds = rule.get("any_of")
    if not isinstance(preds, list) or not preds:
        errors.append(f"{label}: any_of must be a non-empty list")
        return
    for i, p in enumerate(preds):
        if not isinstance(p, dict):
            errors.append(f"{label}.any_of[{i}]: predicate must be an object")
            continue
        pt = p.get("type")
        if pt not in VALID_PRED_TYPES:
            errors.append(f"{label}.any_of[{i}]: unknown predicate type {pt!r}")
            continue
        if pt == "event" and p.get("id") not in refs["events"]:
            errors.append(f"{label}.any_of[{i}]: unknown event {p.get('id')!r}")
        elif pt == "node" and p.get("id") not in refs["nodes"]:
            errors.append(f"{label}.any_of[{i}]: unknown node {p.get('id')!r}")
        elif pt in ("client_seen", "client_contract") and p.get("name") not in refs["clients"]:
            errors.append(f"{label}.any_of[{i}]: unknown client {p.get('name')!r}")
        elif pt == "rival_active" and p.get("id") not in refs["rivals"]:
            errors.append(f"{label}.any_of[{i}]: unknown rival {p.get('id')!r}")
        elif pt == "rival_node":
            if p.get("id") not in refs["rivals"]:
                errors.append(f"{label}.any_of[{i}]: unknown rival {p.get('id')!r}")
            if p.get("node") not in refs["nodes"]:
                errors.append(f"{label}.any_of[{i}]: unknown node {p.get('node')!r}")
        elif pt == "company_is" and p.get("id") not in refs["companies"]:
            errors.append(f"{label}.any_of[{i}]: unknown company {p.get('id')!r}")


def lint_intel_trophies(data_dir: Path) -> List[str]:
    errors: List[str] = []
    cfg = json.loads((data_dir / "config.json").read_text(encoding="utf-8")).get("intel_trophies")
    if not isinstance(cfg, dict) or not isinstance(cfg.get("enabled"), bool):
        errors.append("config.json: intel_trophies.enabled must be boolean")

    unlocks_path = data_dir / "intel_unlocks.json"
    if not unlocks_path.exists():
        return errors + ["intel_unlocks.json missing"]

    doc = json.loads(unlocks_path.read_text(encoding="utf-8"))
    rules_by_co = doc.get("companies")
    if not isinstance(rules_by_co, dict):
        return errors + ["intel_unlocks.json: companies must be an object"]

    directory = json.loads((data_dir / "directory.json").read_text(encoding="utf-8"))
    refs = {
        "events": {e["id"] for e in json.loads((data_dir / "events.json").read_text(encoding="utf-8"))},
        "nodes": {n["name"] for n in json.loads((data_dir / "tech_nodes.json").read_text(encoding="utf-8"))},
        "clients": {c["name"] for c in json.loads((data_dir / "clients.json").read_text(encoding="utf-8"))},
        "rivals": {r["id"] for r in json.loads((data_dir / "competitors.json").read_text(encoding="utf-8"))["rivals"]},
        "companies": {c["id"] for c in json.loads((data_dir / "companies.json").read_text(encoding="utf-8"))},
    }

    dir_ids = {c["id"] for c in directory}
    extra = set(rules_by_co) - dir_ids
    if extra:
        errors.append(f"intel_unlocks.json: unknown company ids not in directory.json: {sorted(extra)}")

    for c in directory:
        cid = c["id"]
        spec = rules_by_co.get(cid)
        if not isinstance(spec, dict):
            errors.append(f"intel_unlocks.json: missing company {cid}")
            continue
        _lint_rule(f"{cid}.profile", spec.get("profile"), refs, errors)
        _lint_rule(f"{cid}.notes", spec.get("notes"), refs, errors)

        ms = (c.get("as_customer") or {}).get("milestones") or []
        ms_rules = spec.get("milestones")
        if not isinstance(ms_rules, list) or len(ms_rules) != len(ms):
            errors.append(f"{cid}.milestones: expected {len(ms)} rules, got {len(ms_rules) if isinstance(ms_rules, list) else type(ms_rules).__name__}")
        else:
            for idx, r in enumerate(ms_rules):
                _lint_rule(f"{cid}.milestones[{idx}]", r, refs, errors)

        rh = (c.get("as_rival") or {}).get("best_node_history") or []
        rh_rules = spec.get("rival_nodes")
        if not isinstance(rh_rules, list) or len(rh_rules) != len(rh):
            errors.append(f"{cid}.rival_nodes: expected {len(rh)} rules, got {len(rh_rules) if isinstance(rh_rules, list) else type(rh_rules).__name__}")
        else:
            for idx, r in enumerate(rh_rules):
                _lint_rule(f"{cid}.rival_nodes[{idx}]", r, refs, errors)

    return errors
