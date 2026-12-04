"""PR-019: PlayStation Trophy-style historical intelligence unlock evaluation.

Read-only projection over existing engine facts (fired events, unlocked/researched
nodes, client offers/contracts/relations, active rivals, player company). Never
mutates simulation state, never touches RNG, and keeps the engine bit-identical
when disabled. Cross-run persistence is handled by the browser frontend.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Set

DATA_DIR = Path(__file__).parent / "data"
_CACHE: dict = {}


def enabled(eng) -> bool:
    return bool(eng.cfg.get("intel_trophies", {}).get("enabled", False))


def rules_data() -> dict:
    if "rules" not in _CACHE:
        _CACHE["rules"] = json.loads((DATA_DIR / "intel_unlocks.json").read_text(encoding="utf-8"))
    return _CACHE["rules"]


def _facts(eng) -> dict:
    co = eng.player
    nodes: Set[str] = set(co.unlocked_nodes) | set(co.researched)
    node_idx: Dict[str, int] = {n: i for i, n in enumerate(eng.node_order)}

    # Clients contracted (active contracts or any historical relation recorded)
    contracted: Set[str] = {c.client_name for c in co.contracts} | set(co.relations.keys())
    # Clients seen in offers, contracts, relations, or active committee meeting
    seen: Set[str] = set(contracted) | {o.client_name for o in eng.offers}
    mt = getattr(eng, "pending_meeting", None)
    if isinstance(mt, dict):
        for m in mt.get("members", ()):
            if m.get("client"):
                seen.add(m["client"])

    # Active rivals and their furthest reached node index
    rival_active: Set[str] = set()
    rival_node_idx: Dict[str, int] = {}
    for r in eng.rivals:
        if r.node:
            rival_active.add(r.id)
            if r.node in node_idx:
                rival_node_idx[r.id] = node_idx[r.node]

    pending_id = eng.pending_event.get("id") if isinstance(getattr(eng, "pending_event", None), dict) else None
    resolved_events = set(eng.fired_events) - ({pending_id} if pending_id else set())
    return {
        "events": resolved_events,
        "nodes": nodes,
        "node_idx": node_idx,
        "contracted": contracted,
        "seen": seen,
        "rival_active": rival_active,
        "rival_node_idx": rival_node_idx,
        "company": eng.company,
    }


def _match_pred(pred: dict, facts: dict) -> bool:
    ptype = pred.get("type")
    if ptype == "event":
        return pred.get("id") in facts["events"]
    if ptype == "node":
        return pred.get("id") in facts["nodes"]
    if ptype == "client_seen":
        return pred.get("name") in facts["seen"]
    if ptype == "client_contract":
        return pred.get("name") in facts["contracted"]
    if ptype == "rival_active":
        return pred.get("id") in facts["rival_active"]
    if ptype == "rival_node":
        rid, nd = pred.get("id"), pred.get("node")
        if rid not in facts["rival_node_idx"] or nd not in facts["node_idx"]:
            return False
        return facts["rival_node_idx"][rid] >= facts["node_idx"][nd]
    if ptype == "company_is":
        return facts["company"] == pred.get("id")
    return False


def _unlocked_rule(rule: dict, facts: dict) -> bool:
    preds = rule.get("any_of") or []
    return any(_match_pred(p, facts) for p in preds)


def evaluate(eng) -> List[str]:
    """Return sorted list of trophy IDs unlocked by the current run's facts."""
    facts = _facts(eng)
    companies = rules_data().get("companies", {})
    unlocked: List[str] = []
    for cid, spec in companies.items():
        if _unlocked_rule(spec.get("profile", {}), facts):
            unlocked.append(f"{cid}:profile")
        if _unlocked_rule(spec.get("notes", {}), facts):
            unlocked.append(f"{cid}:notes")
        for idx, rule in enumerate(spec.get("milestones", ())):
            if _unlocked_rule(rule, facts):
                unlocked.append(f"{cid}:m{idx}")
        for idx, rule in enumerate(spec.get("rival_nodes", ())):
            if _unlocked_rule(rule, facts):
                unlocked.append(f"{cid}:r{idx}")
    unlocked.sort()
    return unlocked


def view(eng) -> dict:
    """UI projection included in webapi.state()."""
    if not enabled(eng):
        return {"enabled": False}
    return {"enabled": True, "unlocked": evaluate(eng)}
