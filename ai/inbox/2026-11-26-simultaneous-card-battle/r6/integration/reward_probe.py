"""Read-only R6 campaign reward telemetry; not a production rewards system."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

COMPANIES = ('tsmc', 'umc', 'chartered', 'samsung', 'globalfoundries', 'smic', 'intel_foundry', 'startup')
DECISIONS = frozenset(('intel_audit', 'tech_transfer', '28nm_battle', 'info_packaging',
                       'euv_mass_production', 'chips_act_subsidies', 'ai_cowos_boom'))
CORE = frozenset(('node', 'quality', 'packaging', 'fab_node', 'delivery_client', 'decision'))
PLUS = CORE | {'enabler', 'annual_delivery'}
SOURCE_PATHS = ('chipwar/engine.py', 'chipwar/models.py', 'chipwar/save.py', 'chipwar/events.py',
                'chipwar/data/config.json', 'chipwar/data/companies.json', 'chipwar/data/events.json',
                'chipwar/data/tech_nodes.json', 'chipwar/data/tech_tree.json', 'tools/simulate.py')


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def digest(obj):
    return hashlib.sha256(canonical(obj).encode('utf-8')).hexdigest()


class Ledger:
    def __init__(self):
        self.entries = {}

    def grant(self, kind, entity, t, date, **evidence):
        if kind not in PLUS or not isinstance(entity, str) or not entity or type(t) is not int:
            raise ValueError('invalid reward identity')
        key = (kind, entity)
        if key in self.entries:
            return False
        self.entries[key] = dict(kind=kind, entity=entity, t=t, date=date, evidence=evidence)
        return True

    def rows(self):
        return sorted(self.entries.values(), key=lambda x: (x['t'], x['kind'], x['entity']))

    def totals(self):
        counts = Counter(x['kind'] for x in self.entries.values())
        return {k: sum(counts[c] for c in kinds) for k, kinds in (('core', CORE), ('plus', PLUS))}

    def report(self):
        rows = self.rows()
        return {'counts': dict(sorted(Counter(x['kind'] for x in rows).items())),
                'tickets': self.totals(), 'rows': rows,
                'threshold_dates': {name: {str(n): eligible[n-1]['date'] if len(eligible) >= n else None
                                          for n in (5, 10, 25)}
                                    for name, kinds in (('core', CORE), ('plus', PLUS))
                                    for eligible in [[x for x in rows if x['kind'] in kinds]]}}


def attach(engine):
    """Observe a newly constructed engine. Do not use on loaded/in-progress saves."""
    if getattr(engine, '_r6_shadow_attached', False) or engine.history:
        raise ValueError('attach only once, before first quarter')
    engine._r6_shadow_attached = True
    ledger = Ledger()
    # Strong references avoid object-id recycling. Starting contracts are eligible only
    # when they actually complete after attachment; starting tech/fabs receive no ticket.
    accepted = {id(c): (c, c.quarters_left) for c in engine.player.contracts}
    annual = {}

    def observe_tech(fn, origin):
        def call(*args, **kwargs):
            before = set(engine.player.researched)
            result = fn(*args, **kwargs)
            for tid in sorted(set(engine.player.researched) - before):
                kind = engine.techs.techs[tid]['kind']
                group = 'quality' if tid == 'quality_cert' else kind if kind in ('node', 'packaging') else 'enabler'
                ledger.grant(group, tid, engine.t, engine.date, origin=origin, tech_kind=kind)
            return result
        return call

    engine._check_unlock = observe_tech(engine._check_unlock, 'research')
    engine.license_tech = observe_tech(engine.license_tech, 'license')
    accept = engine.accept_offer
    resolve = engine.resolve_event
    step = engine.step_quarter

    def accept_offer(*args, **kwargs):
        c = accept(*args, **kwargs)
        accepted[id(c)] = (c, c.quarters_left)
        return c

    def resolve_event(choice):
        e = engine.pending_event
        t, date = engine.t, engine.date
        result = resolve(choice)
        if (e and e['id'] in DECISIONS and e.get('once', True) and e.get('choices')
                and type(choice) is int and 0 <= choice < len(e['choices'])
                and engine.pending_event is None):
            ledger.grant('decision', e['id'], t, date, choice=choice)
        return result

    def step_quarter():
        t, date, year, quarter = engine.t, engine.date, engine.year, engine.quarter
        history_size = len(engine.history)
        building = [f for f in engine.player.fabs if not f.operational]
        contracts = [(c, c.quarters_left, c.shortfalls) for c in engine.player.contracts]
        result = step()
        if len(engine.history) != history_size + 1 or result['date'] != date:
            raise AssertionError('quarter contract changed; re-audit observer')
        live_fabs = {id(f) for f in engine.player.fabs}
        live_contracts = {id(c) for c in engine.player.contracts}
        for f in building:
            if id(f) in live_fabs and f.operational:
                ledger.grant('fab_node', f.node, t, date, fab=f.name)
        clean = bool(contracts) and all(c.wafers_per_quarter > 0 and left > 0
                                      and c.quarters_left == left - 1 and c.shortfalls == short
                                      and (left == 1 or id(c) in live_contracts)
                                      for c, left, short in contracts)
        annual.setdefault(year, {})[quarter] = clean
        if all(annual[year].get(q) is True for q in (1, 2, 3, 4)):
            ledger.grant('annual_delivery', str(year), t, date, clean_quarters=4)
        for c, left, _short in contracts:
            record = accepted.get(id(c))
            if (record is not None and record[0] is c and record[1] >= 4
                    and left == 1 and c.quarters_left == 0 and c.shortfalls == 0
                    and c.wafers_per_quarter > 0 and id(c) not in live_contracts):
                ledger.grant('delivery_client', c.client_name, t, date,
                             node=c.tech_node, initial_quarters=record[1], volume=c.wafers_per_quarter)
        for key in list(accepted):
            if key not in live_contracts:
                del accepted[key]
        return result

    engine.accept_offer = accept_offer
    engine.resolve_event = resolve_event
    engine.step_quarter = step_quarter
    return ledger


def repo_root():
    for p in Path(__file__).resolve().parents:
        if (p / 'chipwar' / 'engine.py').is_file() and (p / 'tools' / 'simulate.py').is_file():
            return p
    raise RuntimeError('run inside a complete chipwar2026 checkout')


def source_blobs(root):
    out = {}
    for name in SOURCE_PATHS:
        data = (root / name).read_bytes()
        out[name] = hashlib.sha1(f'blob {len(data)}\0'.encode('ascii') + data).hexdigest()
    return out


def run_game(root, company, seed, policy, difficulty, observed):
    sys.path.insert(0, str(root))
    from chipwar import SemiconductorEngine
    from chipwar.save import to_dict
    from tools.simulate import POLICIES
    g = SemiconductorEngine(seed=seed, company=company, difficulty=difficulty, offset='none')
    ledger = attach(g) if observed else None
    trace = hashlib.sha256()
    turns = 0
    while not g.game_over:
        turns += 1
        if turns > 1000:
            raise RuntimeError('bot did not terminate')
        POLICIES[policy](g)
        if g.pending_event:
            continue
        r = g.step_quarter()
        trace.update(canonical([r, g.rng.getstate()]).encode('utf-8'))
    outcome = (g.end_state_result or {}).get('kind')
    if outcome is None:
        outcome = 'bankruptcy' if g.game_over == '公司破產' else 'term'
    last = g.history[-1]
    return {'company': company, 'seed': seed, 'policy': policy, 'difficulty': difficulty,
            'quarters': len(g.history), 'outcome': outcome, 'end': last['date'],
            'final_node': g.player.best_node, 'fx_enabled': g.fx is not None,
            'state_sha256': digest(to_dict(g)), 'quarter_rng_trace_sha256': trace.hexdigest(),
            **({'reward': ledger.report()} if ledger is not None else {})}


def collect(root, companies, seeds, policies, difficulties):
    rows = []
    for company in companies:
        for policy in policies:
            for difficulty in difficulties:
                for seed in seeds:
                    a = run_game(root, company, seed, policy, difficulty, False)
                    b = run_game(root, company, seed, policy, difficulty, True)
                    if a != {k: v for k, v in b.items() if k != 'reward'}:
                        raise AssertionError(f'observer changed campaign: {company}/{seed}/{policy}/{difficulty}')
                    rows.append(b)
    groups = []
    for key in sorted({(x['company'], x['policy'], x['difficulty']) for x in rows}):
        group = [x for x in rows if (x['company'], x['policy'], x['difficulty']) == key]
        item = dict(zip(('company', 'policy', 'difficulty'), key), runs=len(group),
                    term=sum(x['outcome'] == 'term' for x in group), quarters=sum(x['quarters'] for x in group))
        for model in ('core', 'plus'):
            tickets = [x['reward']['tickets'][model] for x in group]
            item[model] = dict(mean=statistics.mean(tickets), median=statistics.median(tickets),
                               minimum=min(tickets), maximum=max(tickets), reached_25=sum(n >= 25 for n in tickets),
                               tickets_per_active_year=4 * sum(tickets) / item['quarters'])
        groups.append(item)
    return {'scope': 'read-only telemetry; paired baseline, no collection/draw or battle-rule integration',
            'source_blobs': source_blobs(root), 'pairs': len(rows), 'differences': 0, 'groups': groups, 'rows': rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs', type=int, default=1)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--companies', nargs='+', choices=COMPANIES, default=list(COMPANIES))
    p.add_argument('--policies', nargs='+', choices=('competent', 'spam'), default=['competent'])
    p.add_argument('--difficulties', nargs='+', choices=('easy', 'normal', 'hard'), default=['normal'])
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.runs <= 1000:
        p.error('--runs must be 1..1000')
    result = collect(repo_root(), a.companies, range(a.seed, a.seed + a.runs), a.policies, a.difficulties)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
