"""Resumable research observer derived from the read-only R6-R probe."""
from __future__ import annotations

import copy
import hashlib
import json
from collections import Counter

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


def attach(engine, checkpoint=None):
    """Bind a fresh or verified checkpoint; never infer old contract eligibility."""
    if getattr(engine, '_r6_shadow_attached', False):
        raise ValueError('already attached')
    ledger = Ledger()
    accepted = {}
    annual = {}
    if checkpoint is None:
        if engine.history:
            raise ValueError('existing game requires explicit migration')
        accepted = {id(c): (c, c.quarters_left) for c in engine.player.contracts}
    else:
        if set(checkpoint) != {'entries', 'durations', 'annual'}:
            raise ValueError('invalid checkpoint shape')
        durations = checkpoint['durations']
        if len(durations) != len(engine.player.contracts):
            raise ValueError('contract alignment changed')
        for c, n in zip(engine.player.contracts, durations):
            if n is not None:
                if type(n) is not int or not c.quarters_left <= n <= 10000:
                    raise ValueError('invalid contract duration')
                accepted[id(c)] = (c, n)
        for row in checkpoint['entries']:
            if set(row) != {'kind','entity','t','date','evidence'} or row['t'] > engine.t:
                raise ValueError('invalid reward record')
            if not ledger.grant(row['kind'], row['entity'], row['t'], row['date'], **row['evidence']):
                raise ValueError('duplicate checkpoint reward')
        for y, flags in checkpoint['annual'].items():
            year = int(y)
            if str(year) != y or not 1900 <= year <= engine.year:
                raise ValueError('invalid annual record')
            annual[year] = {}
            for q, flag in flags.items():
                quarter = int(q)
                if str(quarter) != q or not 1 <= quarter <= 4 or type(flag) is not bool:
                    raise ValueError('invalid quarter flag')
                if (year, quarter) >= (engine.year, engine.quarter):
                    raise ValueError('future quarter flag')
                annual[year][quarter] = flag
    engine._r6_shadow_attached = True

    def snapshot():
        return copy.deepcopy(dict(entries=ledger.rows(), durations=[accepted[id(c)][1] if id(c) in accepted else None
                                  for c in engine.player.contracts],
                                  annual={str(y):{str(q):v for q,v in a.items()} for y,a in annual.items()}))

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
    ledger.checkpoint = snapshot
    return ledger

