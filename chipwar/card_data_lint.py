"""Schema checks for card negotiation reference data (T3)."""
from __future__ import annotations

import json
from pathlib import Path

CRITERIA = {"price", "tech", "yield", "capacity", "trust", "ecosystem", "support"}
CATEGORIES = {"price", "capacity", "tech", "yield", "trust", "ecosystem", "geo", "counter"}
RISKS = {"none", "low", "med", "high"}
CONFIDENCE = {"high", "med", "low"}
WEIGHT_KEYS = {"price", "tech", "yield", "capacity", "trust", "ecosystem"}
COST_KEYS = {"cash", "margin_pct", "reserve_capacity_pct", "penalty_risk"}
REQUIRE_KEYS = {"tech", "company_type", "min_relationship"}


def lint_cards(cards, tech_ids, rival_ids):
    errors = []
    ids = [c.get("id") for c in cards]
    if len(ids) != len(set(ids)):
        errors.append("cards: duplicate id")
    if not 40 <= len(cards) <= 60:
        errors.append(f"cards: expected 40..60 cards, got {len(cards)}")
    players = [c for c in cards if c.get("side") == "player"]
    rivals = [c for c in cards if c.get("side") == "rival"]
    if not 30 <= len(players) <= 40:
        errors.append(f"cards: expected 30..40 player cards, got {len(players)}")
    if not 10 <= len(rivals) <= 20:
        errors.append(f"cards: expected 10..20 rival cards, got {len(rivals)}")
    for c in cards:
        cid = c.get("id", "?")
        for key in ("id", "name_zh", "name_en", "side", "category", "ap", "effects",
                    "cost", "requires", "real_basis_zh", "flavor_zh", "confidence"):
            if key not in c:
                errors.append(f"card {cid}: missing {key}")
        if c.get("side") not in {"player", "rival"}:
            errors.append(f"card {cid}: invalid side")
        if c.get("category") not in CATEGORIES:
            errors.append(f"card {cid}: invalid category")
        if c.get("stance") not in ("DATA", "TRUST", "TERMS"):
            errors.append(f"card {cid}: stance must be DATA, TRUST or TERMS (T21)")
        if c.get("ap") not in (1, 2, 3):
            errors.append(f"card {cid}: ap must be 1..3")
        if c.get("confidence") not in CONFIDENCE:
            errors.append(f"card {cid}: invalid confidence")
        if not isinstance(c.get("real_basis_zh"), str) or not c.get("real_basis_zh", "").strip():
            errors.append(f"card {cid}: real_basis_zh required")
        cost = c.get("cost", {})
        if set(cost) != COST_KEYS:
            errors.append(f"card {cid}: cost must contain exactly {sorted(COST_KEYS)}")
        elif cost.get("penalty_risk") not in RISKS:
            errors.append(f"card {cid}: invalid penalty_risk")
        for key in ("cash", "margin_pct", "reserve_capacity_pct"):
            if isinstance(cost.get(key), bool) or not isinstance(cost.get(key), (int, float)) or cost[key] < 0:
                errors.append(f"card {cid}: cost.{key} must be a non-negative number")
        req = c.get("requires", {})
        if set(req) != REQUIRE_KEYS:
            errors.append(f"card {cid}: requires must contain exactly {sorted(REQUIRE_KEYS)}")
        elif req.get("tech") is not None and req["tech"] not in tech_ids:
            errors.append(f"card {cid}: unknown tech {req['tech']}")
        if req.get("company_type") not in {"any", "pure_play", "idm"}:
            errors.append(f"card {cid}: invalid company_type")
        if not isinstance(req.get("min_relationship"), (int, float)) or not 0 <= req["min_relationship"] <= 100:
            errors.append(f"card {cid}: min_relationship must be 0..100")
        effects = c.get("effects", [])
        if not isinstance(effects, list) or not effects:
            errors.append(f"card {cid}: at least one effect required")
        for effect in effects:
            criterion = effect.get("criterion")
            valid = criterion in CRITERIA or (
                isinstance(criterion, str) and criterion.startswith("rival_")
                and criterion[6:] in WEIGHT_KEYS
            )
            if not valid:
                errors.append(f"card {cid}: invalid effect criterion {criterion}")
            if effect.get("value") not in (1, 2, 3, 4, 5):
                errors.append(f"card {cid}: effect value must be 1..5")
        if c.get("side") == "rival":
            refs = c.get("rivals")
            if not isinstance(refs, list) or not refs:
                errors.append(f"card {cid}: rival card requires rivals[]")
            elif any(r not in rival_ids for r in refs):
                errors.append(f"card {cid}: unknown rival id")
    return errors


def lint_committees(items, client_names):
    errors = []
    if not 12 <= len(items) <= 20:
        errors.append(f"committee: expected 12..20 customers, got {len(items)}")
    seen = set()
    for item in items:
        customer = item.get("customer", "?")
        if customer in seen:
            errors.append(f"committee {customer}: duplicate customer")
        seen.add(customer)
        if customer not in client_names:
            errors.append(f"committee {customer}: customer not found in clients.json")
        if item.get("confidence") not in CONFIDENCE:
            errors.append(f"committee {customer}: invalid confidence")
        if not item.get("special_zh"):
            errors.append(f"committee {customer}: special_zh required")
        eras = item.get("eras", [])
        if not eras:
            errors.append(f"committee {customer}: eras required")
        for era in eras:
            if (not isinstance(era, list) or len(era) != 2 or
                    not all(isinstance(y, int) for y in era) or
                    not 1987 <= era[0] <= era[1] <= 2030):
                errors.append(f"committee {customer}: invalid era {era}")
        weights = item.get("weights", {})
        if set(weights) != WEIGHT_KEYS:
            errors.append(f"committee {customer}: weights keys mismatch")
        elif any(not isinstance(v, int) or v < 0 for v in weights.values()) or sum(weights.values()) != 100:
            errors.append(f"committee {customer}: weights must be non-negative integers summing to 100")
    return errors


def lint_battles(items, company_ids, rival_ids):
    errors = []
    if not 15 <= len(items) <= 25:
        errors.append(f"order_battles: expected 15..25 cases, got {len(items)}")
    ids = [item.get("id") for item in items]
    if len(ids) != len(set(ids)):
        errors.append("order_battles: duplicate id")
    valid_participants = company_ids | rival_ids
    for item in items:
        bid = item.get("id", "?")
        for key in ("id", "year", "customer", "product_zh", "contenders", "winner",
                    "deciding_factors", "what_happened_zh", "lessons_zh", "confidence", "basis"):
            if key not in item:
                errors.append(f"battle {bid}: missing {key}")
        if not isinstance(item.get("year"), int) or not 1987 <= item.get("year", 0) <= 2030:
            errors.append(f"battle {bid}: year outside 1987..2030")
        contenders = item.get("contenders", [])
        if len(contenders) < 1 or any(c not in valid_participants for c in contenders):
            errors.append(f"battle {bid}: invalid contender id")
        if item.get("winner") not in set(contenders) | {"split", "none"}:
            errors.append(f"battle {bid}: winner must be contender, split, or none")
        if not set(item.get("deciding_factors", [])) <= WEIGHT_KEYS:
            errors.append(f"battle {bid}: invalid deciding_factors")
        if item.get("confidence") not in CONFIDENCE:
            errors.append(f"battle {bid}: invalid confidence")
        if not isinstance(item.get("basis"), str) or not item.get("basis", "").startswith("https://"):
            errors.append(f"battle {bid}: basis must be an https source URL")
    return errors


DIFFICULTIES = {"easy", "normal", "hard"}
CARD_BATTLE_INT = ("rounds", "ap_per_round", "hand_size", "allocation_quarters")


def lint_card_battle_config(cb):
    """config.json "card_battle" block (T4 engine, docs/design/CARD_BATTLE_ENGINE.md §2)."""
    errors = []
    if not isinstance(cb, dict):
        return ["card_battle: block missing"]
    if not isinstance(cb.get("enabled"), bool):
        errors.append("card_battle: enabled must be true/false")
    for key in ("meeting_quarter", "scripted_quarter"):
        if cb.get(key) not in (1, 2, 3, 4):
            errors.append(f"card_battle: {key} must be 1..4")
    for key in CARD_BATTLE_INT:
        v = cb.get(key)
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            errors.append(f"card_battle: {key} must be a positive integer")
    for key in ("committee_size", "rival_ap_per_round"):
        v = cb.get(key)
        if not isinstance(v, dict) or set(v) != DIFFICULTIES or any(
                isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in v.values()):
            errors.append(f"card_battle: {key} must map easy/normal/hard to non-negative integers")
    for key in ("support_k", "direct_support_mult"):
        v = cb.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            errors.append(f"card_battle: {key} must be a positive number")
    clamp = cb.get("support_clamp")
    if not (isinstance(clamp, list) and len(clamp) == 2 and all(isinstance(x, (int, float)) for x in clamp)
            and 0 <= clamp[0] < clamp[1] <= 100):
        errors.append("card_battle: support_clamp must be [lo, hi] with 0 <= lo < hi <= 100")
    pm = cb.get("penalty_mult")
    if not isinstance(pm, dict) or set(pm) != RISKS or any(
            not isinstance(x, (int, float)) or x < 1 for x in pm.values()):
        errors.append(f"card_battle: penalty_mult must map {sorted(RISKS)} to numbers >= 1")
    return errors


def lint_card_data_files(data_dir: Path):
    data_dir = Path(data_dir)
    cards = json.loads((data_dir / "cards.json").read_text(encoding="utf-8"))
    committee = json.loads((data_dir / "committee.json").read_text(encoding="utf-8"))
    battles = json.loads((data_dir / "order_battles.json").read_text(encoding="utf-8"))
    tech_ids = {x["id"] for x in json.loads((data_dir / "tech_tree.json").read_text(encoding="utf-8"))}
    rivals = {x["id"] for x in json.loads((data_dir / "competitors.json").read_text(encoding="utf-8"))["rivals"]}
    companies = {x["id"] for x in json.loads((data_dir / "companies.json").read_text(encoding="utf-8"))}
    clients = {x["name"] for x in json.loads((data_dir / "clients.json").read_text(encoding="utf-8"))}
    errors = []
    errors += lint_cards(cards, tech_ids, rivals)
    errors += lint_committees(committee, clients)
    errors += lint_battles(battles, companies, rivals)
    config = json.loads((data_dir / "config.json").read_text(encoding="utf-8"))
    if "card_battle" in config:
        errors += lint_card_battle_config(config["card_battle"])
    return errors
