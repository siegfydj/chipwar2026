"""Read-only technology capability calculations for T17 B2a."""
from __future__ import annotations


def snapshot(eng):
    settings = eng.cfg.get("tech_capability", {})
    if not settings.get("enabled", False):
        return None
    doc = eng.tech_capability_data
    domains = doc["domains"]
    by_id = {row["id"]: row for row in doc["techs"]}
    completed = {domain: 0.0 for domain in domains}
    from . import tech_licensing as tl
    for tid in eng.player.researched:
        factor = tl.capability_factor(eng, tid)     # T18: licensed techs count only a fraction
        for domain, value in by_id.get(tid, {}).get("grant", {}).items():
            completed[domain] = completed.get(domain, 0.0) + value * factor
    experience = eng.player.tech_capability_experience
    bonus = (eng.execs or {}).get("capability_bonus", {})     # T10 domain managers (empty when disabled)
    points = {domain: round(max(0.0, completed.get(domain, 0.0) + experience.get(domain, 0.0)
                                + bonus.get(domain, 0.0)), 2)
              for domain in domains}
    curve = []
    for year in range(eng.cfg["start_year"], eng.year + 1):
        values = {domain: 0 for domain in domains}
        for row in doc["techs"]:
            if row["game_year"] <= year:
                for domain, value in row.get("grant", {}).items():
                    values[domain] += value
        curve.append({"year": year, "values": values})
    reference = curve[-1]["values"] if curve else {domain: 0 for domain in domains}
    domain_rows = [{
        "id": domain, "name": labels["en"] if eng.lang == "en" else labels["zh"],
        "points": points[domain], "completed_points": completed.get(domain, 0.0),
        "experience_points": experience.get(domain, 0.0), "reference": reference.get(domain, 0),
    } for domain, labels in domains.items()]
    tech_rows = {}
    for tid, row in by_id.items():
        tech_rows[tid] = [{
            "id": domain, "name": domains[domain]["en"] if eng.lang == "en" else domains[domain]["zh"],
            "required": required, "achieved": points.get(domain, 0.0),
            "remaining": round(max(0.0, required - points.get(domain, 0.0)), 2),
            "met": points.get(domain, 0.0) >= required,
        } for domain, required in row.get("required", {}).items() if required > 0]
    return {"enabled": True, "hard": False, "domains": domain_rows,
            "reference_curve": curve, "techs": tech_rows}
