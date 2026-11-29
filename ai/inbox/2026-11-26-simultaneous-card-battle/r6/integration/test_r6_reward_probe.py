"""Pure observer oracles plus a small actual-engine paired smoke test."""
import json
import os
from dataclasses import dataclass
from types import SimpleNamespace
from pathlib import Path

import pytest

from reward_probe import Ledger, attach, collect, repo_root, COMPANIES


@dataclass
class Fab:
    name: str
    node: str
    remaining: int

    @property
    def operational(self):
        return self.remaining <= 0


@dataclass
class Contract:
    client_name: str
    tech_node: str = '2um'
    quarters_left: int = 4
    shortfalls: int = 0
    wafers_per_quarter: float = 5.0


class FakeEngine:
    def __init__(self):
        self.year, self.quarter, self.t = 1987, 1, 0
        self.player = SimpleNamespace(researched=['2um'], fabs=[Fab('Fab 1', '2um', 0)], contracts=[])
        self.techs = SimpleNamespace(techs={k: {'kind': v} for k, v in [('2um', 'node'), ('1um', 'node'),
                            ('quality_cert', 'milestone'), ('cowos_pkg', 'packaging'), ('cmp', 'process')]})
        self.history, self.offers = [], []
        self.pending_event = None
        self.unlocks, self.short, self.cancel = [], set(), set()

    @property
    def date(self):
        return f'{self.year} Q{self.quarter}'

    def _check_unlock(self):
        self.player.researched.extend(self.unlocks)
        self.unlocks.clear()
        return True

    def license_tech(self, tid):
        self.player.researched.append(tid)
        return {'tech_id': tid}

    def accept_offer(self, index):
        c = self.offers.pop(index)
        self.player.contracts.append(c)
        return c

    def resolve_event(self, choice):
        if not self.pending_event or not 0 <= choice < len(self.pending_event['choices']):
            raise ValueError('invalid choice')
        self.pending_event = None
        return 'resolved'

    def step_quarter(self):
        for f in self.player.fabs:
            if not f.operational:
                f.remaining -= 1
        for c in self.player.contracts[:]:
            c.shortfalls += int(c.client_name in self.short)
            c.quarters_left -= 1
            if c.quarters_left == 0 or c.client_name in self.cancel:
                self.player.contracts.remove(c)
        result = {'date': self.date}
        self.history.append(result)
        self.t += 1
        self.quarter += 1
        if self.quarter == 5:
            self.year += 1
            self.quarter = 1
        return result


def test_reward_ledger_idempotent():
    l = Ledger()
    assert l.grant('node', '1um', 1, '1987 Q2')
    assert not l.grant('node', '1um', 2, '1987 Q3')
    assert l.grant('fab_node', '1um', 2, '1987 Q3')
    assert l.totals() == {'core': 2, 'plus': 2}
    assert l.rows()[0]['t'] == 1


def test_no_retroactive_awards_and_unique_tech():
    g = FakeEngine()
    l = attach(g)
    assert l.rows() == []
    g.unlocks = ['2um', '1um', 'quality_cert', 'cmp']
    g._check_unlock()
    g.license_tech('1um')
    g.license_tech('cowos_pkg')
    assert l.report()['counts'] == {'enabler': 1, 'node': 1, 'packaging': 1, 'quality': 1}
    assert l.totals() == {'core': 3, 'plus': 4}
    with pytest.raises(ValueError):
        attach(g)


def test_fab_only_on_operation_and_one_per_node():
    g = FakeEngine()
    l = attach(g)
    g.player.fabs += [Fab('Fab 2', '2um', 2), Fab('Fab 3', '2um', 3)]
    g.step_quarter()
    assert l.rows() == []
    g.step_quarter()
    g.step_quarter()
    assert l.report()['counts'] == {'fab_node': 1}
    assert l.rows()[0]['date'] == '1987 Q2'


def test_delivery_expiry_not_cancellation_or_shortfall():
    g = FakeEngine()
    l = attach(g)
    g.offers = [Contract('clean'), Contract('cancelled'), Contract('short'), Contract('tiny', quarters_left=1)]
    while g.offers:
        g.accept_offer(0)
    g.cancel = {'cancelled'}
    g.short = {'short'}
    for _ in range(4):
        g.step_quarter()
    assert [(x['kind'], x['entity']) for x in l.rows()] == [('delivery_client', 'clean')]
    g.offers = [Contract('clean')]
    g.accept_offer(0)
    for _ in range(4):
        g.step_quarter()
    assert l.report()['counts'] == {'annual_delivery': 1, 'delivery_client': 1}
    assert l.totals() == {'core': 1, 'plus': 2}


def test_annual_requires_all_four_clean_quarters():
    g = FakeEngine()
    l = attach(g)
    g.step_quarter()
    g.offers = [Contract('client', quarters_left=7)]
    g.accept_offer(0)
    for _ in range(7):
        g.step_quarter()
    assert l.report()['counts'] == {'annual_delivery': 1, 'delivery_client': 1}
    assert next(x for x in l.rows() if x['kind'] == 'annual_delivery')['entity'] == '1988'


def test_annual_rejects_clean_early_cancellation():
    g = FakeEngine()
    l = attach(g)
    g.offers = [Contract('cancelled'), Contract('clean')]
    while g.offers:
        g.accept_offer(0)
    g.cancel = {'cancelled'}
    for _ in range(4):
        g.step_quarter()
    assert l.report()['counts'] == {'delivery_client': 1}


def test_event_trigger_is_not_resolution_and_repeats_blocked():
    g = FakeEngine()
    l = attach(g)
    e = {'id': 'intel_audit', 'once': True, 'choices': [{}, {}]}
    g.pending_event = e
    assert l.rows() == []
    with pytest.raises(ValueError):
        g.resolve_event(4)
    assert l.rows() == []
    g.resolve_event(1)
    g.pending_event = e
    g.resolve_event(0)
    for event in ('rand_power_outage', 'trust_crisis'):
        g.pending_event = {'id': event, 'once': False, 'choices': [{}]}
        g.resolve_event(0)
    assert l.report()['counts'] == {'decision': 1}
    assert l.rows()[0]['evidence']['choice'] == 1


def test_reject_attach_after_progress():
    g = FakeEngine()
    g.step_quarter()
    with pytest.raises(ValueError):
        attach(g)


def test_actual_engine_reward_observation_smoke(tmp_path):
    root = repo_root()
    result = collect(root, COMPANIES, [1], ['competent'], ['normal'])
    assert result['pairs'] == 8 and result['differences'] == 0
    assert all(x['reward']['tickets']['plus'] >= x['reward']['tickets']['core'] for x in result['rows'])
    data = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    (tmp_path / 'r6_reward_probe.json').write_text(data, encoding='utf-8')
    # Existing pages.yml preserves t20_artifacts after its PR tests. No new workflow.
    if os.getenv('GITHUB_ACTIONS') == 'true':
        target = root / 't20_artifacts' / 'r6_reward_probe.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(data, encoding='utf-8')
