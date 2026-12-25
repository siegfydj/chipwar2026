"""Static checks for events.json. Run: python -m chipwar.lint [file]

Errors break the game or the design rules; warnings are style/balance hints.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import List, Tuple

from .competitors import RIVAL_WRITABLE
from .events import OPS, READ_ONLY

_COMP = json.loads((Path(__file__).parent / "data" / "competitors.json").read_text(encoding="utf-8"))
_DATA = Path(__file__).parent / "data"
_TECH_IDS = {t["id"] for t in json.loads((_DATA / "tech_tree.json").read_text(encoding="utf-8"))}
_COMPANY_IDS = {c["id"] for c in json.loads((_DATA / "companies.json").read_text(encoding="utf-8"))}
_CLIENT_NAMES = {c["name"] for c in json.loads((_DATA / "clients.json").read_text(encoding="utf-8"))}
RIVAL_PATHS = {f"rival.{r['id']}.{a}" for r in _COMP["rivals"] for a in RIVAL_WRITABLE}

WRITABLE = {"company.cash", "company.trust", "company.yield_all", "company.rd_cost_mult",
            "market.base_rate", "market.demand_mult", "market.price_mult", "market.sentiment"} | RIVAL_PATHS
CONDITION_ONLY = READ_ONLY
MULTIPLIERS = {"market.demand_mult", "market.price_mult", "market.sentiment"}
MARKET = MULTIPLIERS | {"market.base_rate"}


def cash_scale(year: int) -> float:
    """Rough size of a 'big' cash decision in a given year (億)."""
    return 30 * 1.17 ** max(0, year - 1987)


def _choice_cost(ch: dict) -> float:
    return -sum(e["value"] for e in ch.get("effects", [])
                if e.get("path") == "company.cash" and e.get("op") == "add" and e["value"] < 0)


def _required_cash(ch: dict) -> float:
    return max([c["value"] for c in ch.get("requires", [])
                if c.get("path") == "company.cash" and c.get("op") == ">="] or [0])


def lint(events: List[dict]) -> Tuple[List[str], List[str]]:
    errors, warnings = [], []
    ids = Counter(e.get("id") for e in events)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"{i}: duplicate id")
    # dated events collide when some playable company can see more than one in the same quarter
    all_cos = _COMPANY_IDS

    def scope(e):
        if e.get("only_company"):
            return {e["only_company"]}
        return all_cos - set(e.get("exclude_company", []))
    slots = {}
    for e in events:
        if "year" in e.get("trigger", {}):
            slots.setdefault((e["trigger"]["year"], e["trigger"].get("quarter")), []).append(scope(e))
    for (y, q), scopes in slots.items():
        worst = max(sum(1 for sc in scopes if c in sc) for c in all_cos)
        if worst > 1:
            errors.append(f"{y} Q{q}: {worst} dated events collide (only one fires per quarter)")

    for e in events:
        eid = e.get("id", "?")
        for key in ("id", "title", "text", "trigger"):
            if key not in e:
                errors.append(f"{eid}: missing '{key}'")
        if len(e.get("title", "")) > 12:
            warnings.append(f"{eid}: title > 12 chars")
        if len(e.get("text", "")) > 60:
            warnings.append(f"{eid}: text > 60 chars")
        t = e.get("trigger", {})
        for c in t.get("conditions", []):
            if c.get("path") not in WRITABLE | CONDITION_ONLY:
                errors.append(f"{eid}: unknown condition path {c.get('path')}")
            if c.get("op") not in OPS:
                errors.append(f"{eid}: bad condition op {c.get('op')}")
        year = t.get("year", t.get("year_min", 2000))

        groups = [("effects", e.get("effects", []))] + \
                 [(f"choice {k + 1}", ch.get("effects", [])) for k, ch in enumerate(e.get("choices", []))]
        for where, effs in groups:
            for f in effs:
                if "add_trait" in f:
                    from .traits import lint as lint_traits
                    errors += lint_traits([f["add_trait"]], _TECH_IDS, _CLIENT_NAMES, f"{eid} {where}")
                    continue
                p, op = f.get("path"), f.get("op")
                if p in CONDITION_ONLY:
                    errors.append(f"{eid} {where}: {p} is read-only (use the game mechanic instead)")
                elif p not in WRITABLE:
                    errors.append(f"{eid} {where}: unknown path {p}")
                if op not in ("add", "mul", "set"):
                    errors.append(f"{eid} {where}: bad op {op}")
                if p in MULTIPLIERS and op != "mul":
                    errors.append(f"{eid} {where}: {p} is a multiplier around 1.0, use op 'mul'")
                if p in MULTIPLIERS and op == "mul" and not 0.4 <= f["value"] <= 1.6:
                    errors.append(f"{eid} {where}: {p} × {f['value']} out of range 0.4–1.6")
                if p in MARKET and not f.get("duration"):
                    errors.append(f"{eid} {where}: market effect {p} needs a 'duration' (else permanent)")
                if p == "company.cash" and abs(f.get("value", 0)) > 2.5 * cash_scale(year):
                    warnings.append(f"{eid} {where}: cash {f['value']} large for {year} "
                                    f"(scale ≈ {cash_scale(year):.0f})")

        for f in e.get("effects", []):
            if f.get("path") == "company.cash" and f.get("op") == "add" and f.get("value", 0) < 0:
                errors.append(f"{eid} effects: unconditional cash cost {f['value']} "
                              f"(put costs into choices so the player decides)")

        choices = e.get("choices", [])
        for k, ch in enumerate(choices):
            cost = _choice_cost(ch)
            # a choice with no requirements is a forced fallback (may push cash negative)
            if ch.get("requires") and cost > _required_cash(ch) + 1e-9:
                errors.append(f"{eid} choice {k + 1}: costs {cost:g} but requires cash >= {_required_cash(ch):g}")
        import re
        for k, ch in enumerate(choices):
            m = re.search(r"-(\d+(?:\.\d+)?)\s*億", ch.get("label", ""))
            cost = _choice_cost(ch)
            if m and abs(float(m.group(1)) - cost) > 1e-6:
                errors.append(f"{eid} choice {k + 1}: label says -{m.group(1)}億, real cost {cost:g}億")
            elif not m and cost > 0:
                warnings.append(f"{eid} choice {k + 1}: costs {cost:g}億 but label doesn't say so")
        if choices and all(ch.get("requires") for ch in choices):
            errors.append(f"{eid}: every choice has requirements, a poor player gets stuck")
        if len(choices) == 1:
            warnings.append(f"{eid}: single choice is not a decision")
    return errors, warnings


def lint_end_states(config: dict) -> List[str]:
    """Validate the data-driven T7 thresholds and valuation assumptions."""
    errors = []
    cfg = config.get("end_states")
    if not isinstance(cfg, dict):
        return ["config.json: missing end_states object"]
    if not isinstance(cfg.get("enabled"), bool):
        errors.append("config.json end_states.enabled must be boolean")
    positive_ints = (
        "bankruptcy_negative_equity_quarters", "delisting_quarters", "acquisition_quarters"
    )
    for key in positive_ints:
        value = cfg.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            errors.append(f"config.json end_states.{key} must be a positive integer")
    positive_numbers = (
        "delisting_share_price_below", "delisting_market_cap_below",
        "rival_valuation_fx_twd", "rival_revenue_multiple"
    )
    for key in positive_numbers:
        value = cfg.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            errors.append(f"config.json end_states.{key} must be a positive number")
    for key in ("acquisition_market_cap_ratio", "acquisition_player_stake_below"):
        value = cfg.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value < 1:
            errors.append(f"config.json end_states.{key} must be between 0 and 1")
    return errors


def _cost_yi(ch: dict) -> float:
    return _choice_cost(ch)


def lint_translation(events: List[dict], tr: dict) -> Tuple[List[str], List[str]]:
    """Errors: unknown ids, choice-count mismatch, NT$ cost in an English label that
    disagrees with the real cost (1 億 = NT$0.1B). Warnings: untranslated events."""
    import re
    errors, warnings = [], []
    by_id = {e["id"]: e for e in events}
    for tid, t in tr.items():
        e = by_id.get(tid)
        if e is None:
            errors.append(f"translation for unknown event id '{tid}'")
            continue
        chs, tchs = e.get("choices", []), t.get("choices", [])
        if len(chs) != len(tchs):
            errors.append(f"{tid}: {len(tchs)} translated choices, event has {len(chs)}")
            continue
        for k, (ch, tc) in enumerate(zip(chs, tchs)):
            m = re.search(r"-NT\$([\d.]+)B", tc.get("label", ""))
            real = _cost_yi(ch) / 10
            if m and abs(float(m.group(1)) - real) > 0.05:
                errors.append(f"{tid} choice {k + 1}: label says -NT${m.group(1)}B, real cost NT${real:g}B")
    for eid in by_id:
        if eid not in tr:
            warnings.append(f"{eid}: not translated")
    return errors, warnings


def lint_tech_tree(techs: List[dict], node_ids: List[str]) -> Tuple[List[str], List[str]]:
    """Tech tree: unique ids, every requires exists, no cycles (DAG), all process nodes present as
    kind 'node', valid kinds/effects, enabler years not after the nodes that need them."""
    from .techtree import EFFECT_TYPES, KINDS
    errors, warnings = [], []
    ids = Counter(t.get("id") for t in techs)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"tech {i}: duplicate id")
    by = {t["id"]: t for t in techs}
    for t in techs:
        tid = t["id"]
        if t.get("kind") not in KINDS:
            errors.append(f"tech {tid}: bad kind {t.get('kind')}")
        eff = t.get("effect", {})
        if eff.get("type") not in EFFECT_TYPES:
            errors.append(f"tech {tid}: bad effect type {eff.get('type')}")
        for r in t.get("requires", []):
            if r not in by:
                errors.append(f"tech {tid}: requires unknown '{r}'")
        if t.get("kind") != "node" and not 0 < t.get("rd_cost_rel", 0) <= 1.5:
            errors.append(f"tech {tid}: rd_cost_rel must be in (0, 1.5]")
        if len(t.get("name_zh", "")) > 10:
            warnings.append(f"tech {tid}: name_zh > 10 chars")
    for n in node_ids:
        if n not in by:
            errors.append(f"node {n} missing from tech tree")
        elif by[n].get("kind") != "node":
            errors.append(f"tech {n}: must be kind 'node'")
    # cycle detection (3-colour DFS)
    colour = {}

    def visit(tid, stack):
        colour[tid] = 1
        for r in by[tid].get("requires", []):
            if r not in by:
                continue
            if colour.get(r) == 1:
                errors.append(f"cycle: {' -> '.join(stack + [tid, r])}")
            elif r not in colour:
                visit(r, stack + [tid])
        colour[tid] = 2
    for tid in by:
        if tid not in colour:
            visit(tid, [])
    if any(e.startswith("cycle") for e in errors):
        return errors, warnings
    # enabler year must not be later than the nodes that need it
    def clos(tid, seen=None):
        seen = set() if seen is None else seen
        for r in by[tid].get("requires", []):
            if r in by and r not in seen:
                seen.add(r)
                clos(r, seen)
        return seen
    for n in node_ids:
        if n in by:
            for r in clos(n):
                if by[r].get("year", 0) > by[n].get("year", 0):
                    errors.append(f"tech {r} ({by[r]['year']}) is later than node {n} ({by[n]['year']}) that needs it")
    return errors, warnings


def lint_companies(companies: List[dict], techs: List[dict], node_ids: List[str]) -> Tuple[List[str], List[str]]:
    from .techtree import EFFECT_TYPES
    errors, warnings = [], []
    tids = {t["id"] for t in techs}
    for c in companies:
        cid = c.get("id", "?")
        for k in ("id", "name_zh", "start_year", "cash", "trust", "starting_techs", "first_fab_node", "difficulty"):
            if k not in c:
                errors.append(f"company {cid}: missing '{k}'")
        if not 1987 <= c.get("start_year", 0) <= 2021:
            errors.append(f"company {cid}: start_year must be 1987..2021")
        for t in c.get("starting_techs", []):
            if t not in tids:
                errors.append(f"company {cid}: unknown starting tech '{t}'")
        for n in [c.get("first_fab_node")] + c.get("starting_fabs", []):
            if n not in node_ids:
                errors.append(f"company {cid}: unknown fab node '{n}'")
        b = c.get("bonus") or {}
        if b and b.get("type") not in EFFECT_TYPES:
            errors.append(f"company {cid}: bad bonus type {b.get('type')}")
        if c.get("difficulty") not in ("easy", "normal", "hard", "very_hard"):
            errors.append(f"company {cid}: bad difficulty {c.get('difficulty')}")
        from .traits import lint as lint_traits
        errors += lint_traits(c.get("traits", []), tids, _CLIENT_NAMES, f"company {cid}")
    return errors, warnings



def lint_directory(entries, node_names, competitors):
    """Validate the curated company directory without changing its source facts."""
    errors = []
    if not isinstance(entries, list):
        return ["directory: expected a JSON array"]

    known_nodes = set(node_names)
    rival_by_id = {r.get("id"): r for r in competitors.get("rivals", []) if r.get("id")}
    seen = set()

    def check_node(cid, where, node):
        if node is None:
            return
        if not isinstance(node, str) or (node != "待查" and node not in known_nodes):
            errors.append(f"directory {cid}: unknown node '{node}' in {where}")

    for index, company in enumerate(entries):
        if not isinstance(company, dict):
            errors.append(f"directory entry {index}: expected an object")
            continue
        cid = company.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"directory entry {index}: missing or invalid id")
            cid = f"entry_{index}"
        if cid in seen:
            errors.append(f"directory {cid}: duplicate id")
        seen.add(cid)

        active = company.get("active")
        if (not isinstance(active, list) or len(active) != 2
                or any(not isinstance(y, int) or isinstance(y, bool) for y in active)
                or active[0] > active[1]):
            errors.append(f"directory {cid}: active must be [start, end] with start <= end")

        customer = company.get("as_customer")
        rival = company.get("as_rival")
        roles = company.get("roles")
        expected_roles = []
        if customer is not None:
            expected_roles.append("customer")
        if rival is not None:
            expected_roles.append("rival")
        if (not isinstance(roles, list) or len(roles) != len(set(roles))
                or set(roles) != set(expected_roles)):
            errors.append(f"directory {cid}: roles must match non-null as_customer/as_rival")

        if customer is not None:
            if not isinstance(customer, dict):
                errors.append(f"directory {cid}: as_customer must be an object or null")
            else:
                check_node(cid, "as_customer.best_node", customer.get("best_node"))

        if rival is not None:
            if not isinstance(rival, dict):
                errors.append(f"directory {cid}: as_rival must be an object or null")
            else:
                history = rival.get("best_node_history", [])
                if not isinstance(history, list):
                    errors.append(f"directory {cid}: best_node_history must be an array")
                    history = []
                game_rival = rival_by_id.get(cid)
                game_timeline = (game_rival or {}).get("timeline", {})
                for item in history:
                    if (not isinstance(item, list) or len(item) != 2
                            or not isinstance(item[0], int) or isinstance(item[0], bool)):
                        errors.append(f"directory {cid}: invalid best_node_history entry {item!r}")
                        continue
                    year, node = item
                    check_node(cid, f"best_node_history[{year}]", node)
                    if game_rival is not None and game_timeline.get(node) != year:
                        errors.append(
                            f"directory {cid}: {year}/{node} does not match competitors.json timeline"
                        )
        elif cid in rival_by_id:
            errors.append(f"directory {cid}: game competitor exists but as_rival is null")

    return errors


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    path = Path(argv[0]) if argv else Path(__file__).parent / "data" / "events.json"
    errors, warnings = lint(json.loads(path.read_text(encoding="utf-8")))
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{path.name}: {len(errors)} errors, {len(warnings)} warnings")
    events = json.loads(path.read_text(encoding="utf-8"))
    for tr_path in sorted(path.parent.glob("events_*.json")):
        te, tw = lint_translation(events, json.loads(tr_path.read_text(encoding="utf-8")))
        for e in te:
            print("ERROR", f"[{tr_path.name}]", e)
        print(f"{tr_path.name}: {len(te)} errors, {len(tw)} untranslated")
        errors += te
    data = path.parent
    if (data / "tech_tree.json").exists():
        techs = json.loads((data / "tech_tree.json").read_text(encoding="utf-8"))
        nodes = [d["name"] for d in json.loads((data / "tech_nodes.json").read_text(encoding="utf-8"))]
        for name, (e2, w2) in (("tech_tree.json", lint_tech_tree(techs, nodes)),
                               ("companies.json", lint_companies(
                                   json.loads((data / "companies.json").read_text(encoding="utf-8")), techs, nodes))):
            for w in w2:
                print("WARN ", f"[{name}]", w)
            for e in e2:
                print("ERROR", f"[{name}]", e)
            print(f"{name}: {len(e2)} errors, {len(w2)} warnings")
            errors += e2
    from .action_error_lint import lint_action_errors
    action_error_errors = lint_action_errors(data)
    for error in action_error_errors:
        print("ERROR", "[T20 action errors]", error)
    print(f"T20 action errors: {len(action_error_errors)} errors")
    errors += action_error_errors
    from .card_data_lint import lint_card_data_files
    card_errors = lint_card_data_files(data)
    for e in card_errors:
        print("ERROR", "[card negotiation]", e)
    print(f"card negotiation data: {len(card_errors)} errors")
    errors += card_errors
    from .t5_data_lint import lint_t5_data
    t5_errors = lint_t5_data(data)
    for e in t5_errors:
        print("ERROR", "[T5 data]", e)
    print(f"T5 data: {len(t5_errors)} errors")
    errors += t5_errors
    from .rd_resources import lint as lint_rd_resources
    res_errors = lint_rd_resources(json.loads((data / "config.json").read_text(encoding="utf-8")),
                                   json.loads((data / "tech_tree.json").read_text(encoding="utf-8")))
    for e in res_errors:
        print("ERROR", e)
    print(f"R-035 rd_resources: {len(res_errors)} errors")
    errors += res_errors
    end_state_errors = lint_end_states(json.loads((data / "config.json").read_text(encoding="utf-8")))
    for e in end_state_errors:
        print("ERROR", "[T7 end states]", e)
    print(f"T7 end-state config: {len(end_state_errors)} errors")
    errors += end_state_errors
    directory_path = data / "directory.json"
    if directory_path.exists():
        node_names = [n["name"] for n in json.loads((data / "tech_nodes.json").read_text(encoding="utf-8"))]
        rivals = json.loads((data / "competitors.json").read_text(encoding="utf-8"))
        directory_errors = lint_directory(
            json.loads(directory_path.read_text(encoding="utf-8")), node_names, rivals
        )
        for e in directory_errors:
            print("ERROR", "[T2 directory]", e)
        print(f"T2 directory: {len(directory_errors)} errors")
        errors += directory_errors
    from .tech_hardware_lint import lint_tech_hardware
    hardware_errors, hardware_warnings = lint_tech_hardware(data)
    for warning in hardware_warnings:
        print("WARN ", "[T17 tech hardware]", warning)
    for error in hardware_errors:
        print("ERROR", "[T17 tech hardware]", error)
    print(f"T17 tech hardware: {len(hardware_errors)} errors, {len(hardware_warnings)} warnings")
    errors += hardware_errors
    from .tech_capability_lint import lint_tech_capability
    capability_errors = lint_tech_capability(data)
    for error in capability_errors:
        print("ERROR", "[T17 tech capability]", error)
    print(f"T17 tech capability: {len(capability_errors)} errors")
    errors += capability_errors
    from .executives_lint import lint_executives
    exec_errors = lint_executives(data)
    for error in exec_errors:
        print("ERROR", "[T10 executives]", error)
    print(f"T10 executives: {len(exec_errors)} errors")
    errors += exec_errors
    from .finance_negotiation_lint import lint_finance_negotiation
    fin_errors = lint_finance_negotiation(data)
    for error in fin_errors:
        print("ERROR", "[T19 finance negotiation]", error)
    print(f"T19 finance negotiation: {len(fin_errors)} errors")
    errors += fin_errors
    licensing_errors = _lint_tech_licensing(json.loads((data / "config.json").read_text(encoding="utf-8")).get("tech_licensing", {}))
    for error in licensing_errors:
        print("ERROR", "[T18 tech licensing]", error)
    print(f"T18 tech licensing: {len(licensing_errors)} errors")
    errors += licensing_errors
    from .event_links_lint import lint_event_links
    link_errors = lint_event_links(data)
    for error in link_errors:
        print("ERROR", "[R-030 event dates]", error)
    print(f"R-030 event dates: {len(link_errors)} errors")
    errors += link_errors
    from .fx_data_lint import lint_fx_file
    fx_errors, fx_warnings = lint_fx_file(data)
    for warning in fx_warnings:
        print("WARN ", "[FX history]", warning)
    for error in fx_errors:
        print("ERROR", "[FX history]", error)
    print(f"FX history: {len(fx_errors)} errors, {len(fx_warnings)} warnings")
    errors += fx_errors
    from .intel_trophies_lint import lint_intel_trophies
    intel_errors = lint_intel_trophies(data)
    for error in intel_errors:
        print("ERROR", "[PR-019 intel trophies]", error)
    print(f"PR-019 intel trophies: {len(intel_errors)} errors")
    errors += intel_errors
    return 1 if errors else 0


def _lint_tech_licensing(s: dict) -> list:
    out = []
    try:
        if not (0 < float(s["floor"]) <= float(s["base_multiplier"]) <= float(s["cap"])):
            out.append("need 0 < floor <= base_multiplier <= cap")
        if float(s["floor"]) < 1.0:
            out.append("floor below 1.0 would make licensing cheaper than research")
        if not (0 <= float(s["capability_fraction"]) <= 1):
            out.append("capability_fraction must be between 0 and 1")
        if int(s["max_per_quarter"]) < 1:
            out.append("max_per_quarter must be >= 1")
        for key in ("per_extra_rival", "per_year_age", "bot_cash_fraction"):
            if float(s[key]) < 0:
                out.append(f"{key} must be >= 0")
        if not isinstance(s.get("kinds"), list) or not s["kinds"]:
            out.append("kinds must be a non-empty list")
    except (KeyError, TypeError, ValueError) as e:
        out.append(f"tech_licensing config invalid: {e!r}")
    return out


if __name__ == "__main__":
    sys.exit(main())
