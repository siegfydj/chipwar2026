"""Schema and rule checks for T10 executives (data/executives.json + config.json `executives`)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ATTRS = ("stamina", "operations", "research", "business", "loyalty")


def _read(data_dir, name):
    return json.loads((Path(data_dir) / name).read_text(encoding="utf-8"))


def lint_executives(data_dir) -> list:
    errors = []
    doc = _read(data_dir, "executives.json")
    cfg = _read(data_dir, "config.json").get("executives")
    companies = {c["id"] for c in _read(data_dir, "companies.json")}
    domains = set(_read(data_dir, "tech_capability.json")["domains"])
    archetypes = doc.get("archetypes", {})
    rows = doc.get("executives", [])
    seen_id, seen_zh, seen_en = set(), set(), set()
    for r in rows:
        eid = r.get("id", "?")
        where = f"{eid}:"
        if not re.fullmatch(r"exec_\d{3}", str(eid)):
            errors.append(f"{where} id must look like exec_001")
        for key, seen in (("id", seen_id), ("name_zh", seen_zh), ("name_en", seen_en)):
            if r.get(key) in seen:
                errors.append(f"{where} duplicate {key} {r.get(key)!r}")
            seen.add(r.get(key))
        if r.get("archetype") not in archetypes:
            errors.append(f"{where} unknown archetype {r.get('archetype')!r}")
        av = r.get("available")
        if not (isinstance(av, list) and len(av) == 2 and all(type(x) is int for x in av)
                and 1987 <= av[0] <= av[1] <= 2030):
            errors.append(f"{where} available must be [from, to] within 1987-2030")
        if r.get("home") != "any" and r.get("home") not in companies:
            errors.append(f"{where} home must be 'any' or a company id")
        for a in ATTRS:
            v = r.get(a)
            if type(v) is not int or not 0 <= v <= 100:
                errors.append(f"{where} {a} must be an integer 0-100")
        sal = r.get("salary")
        if isinstance(sal, bool) or not isinstance(sal, (int, float)) or not 0.1 <= sal <= 10:
            errors.append(f"{where} salary must be 0.1-10 (USD million per year)")
        for key in ("name_zh", "name_en", "bio_zh", "bio_en"):
            if not isinstance(r.get(key), str) or not r.get(key).strip():
                errors.append(f"{where} {key} must be a non-empty string")
        sp = r.get("start_position")
        if sp is not None and sp not in ("ceo", "cto", "coo", "cso"):
            errors.append(f"{where} start_position must be ceo, cto, coo or cso")
        if sp is not None and r.get("home") in ("any", None):
            errors.append(f"{where} start_position needs a home company")
        if "no_poach" in r and type(r["no_poach"]) is not bool:
            errors.append(f"{where} no_poach must be true or false")
        hist = r.get("historical")
        if hist is not None:
            if not r.get("special") or not r.get("based_on_real_person"):
                errors.append(f"{where} historical people must be special and based_on_real_person")
            if len(hist.get("sources") or []) < 2:
                errors.append(f"{where} historical people need at least 2 sources")
        if r.get("based_on_real_person") and not r.get("special"):
            errors.append(f"{where} based_on_real_person is only allowed on special characters")
        if not r.get("special") and all(type(r.get(a)) is int for a in ATTRS):
            core = [r["operations"], r["research"], r["business"]]
            if not 150 <= sum(core) <= 255:
                errors.append(f"{where} operations+research+business must be 150-255")
            if max(core) - min(core) < 25:
                errors.append(f"{where} strongest and weakest attribute must differ by at least 25")
            if min(core) >= 80:
                errors.append(f"{where} no regular executive may have all three attributes >= 80")
    if cfg is None:
        return errors + ["config.json has no executives block"]
    for key in ("enabled", "special_characters", "salary_to_money", "headcount", "effects", "stamina",
                "loyalty", "rival_poaching", "talent_market", "player_poaching", "domain_managers"):
        if key not in cfg:
            errors.append(f"config executives.{key} is missing")
    if cfg.get("people_mode", "historical") not in ("historical", "fictional"):
        errors.append("config executives.people_mode must be historical or fictional")
    if cfg.get("salary_to_money", 0) <= 0:
        errors.append("config executives.salary_to_money must be positive")
    dm = cfg.get("domain_managers", {})
    for d in dm.get("weights", {}):
        if d not in domains:
            errors.append(f"config executives.domain_managers.weights: unknown domain {d!r}")
    for a, ds in dm.get("archetype_domains", {}).items():
        if a not in archetypes:
            errors.append(f"config executives.domain_managers.archetype_domains: unknown archetype {a!r}")
        errors += [f"config executives.domain_managers.archetype_domains.{a}: unknown domain {d!r}"
                   for d in ds if d not in domains]
    for a in cfg.get("abilities", {}):
        if a not in archetypes:
            errors.append(f"config executives.abilities: unknown archetype/ability {a!r}")
    for r in _read(data_dir, "competitors.json")["rivals"]:
        if r.get("poach_aggr", 1.0) <= 0:
            errors.append(f"competitors {r['id']}: poach_aggr must be positive")
    return errors
