"""Fixture, exact JS parity and live-engine save/resume checks for R6-I."""
import copy
import json
import hashlib
import shutil
import subprocess
import zipfile
from pathlib import Path
import pytest
from collection_bridge import Wallet, Session, CARD, CFG, CAPS, HERE, draw_once, initial, digest
from resumable_probe import attach
from reward_probe import attach as observe, COMPANIES, repo_root
from test_r6_reward_probe import FakeEngine, Contract, Fab


def encode(g):
    return dict(year=g.year,quarter=g.quarter,t=g.t,history=copy.deepcopy(g.history),
                researched=list(g.player.researched),fabs=[vars(f).copy() for f in g.player.fabs],
                contracts=[vars(c).copy() for c in g.player.contracts],pending=copy.deepcopy(g.pending_event))


def decode(d):
    g=FakeEngine()
    g.year,g.quarter,g.t=d['year'],d['quarter'],d['t']
    g.history=d['history']
    g.player.researched=d['researched']
    g.player.fabs=[Fab(**f) for f in d['fabs']]
    g.player.contracts=[Contract(**c) for c in d['contracts']]
    g.pending_event=d['pending']
    return g


def grant(w,kind,entity,t=0):
    return w.apply(dict(op='grant',row=dict(kind=kind,entity=entity,t=t,date='1987 Q1',evidence={})))


@pytest.mark.parametrize('model,expected',[('core',1),('plus',2)])
def test_model_reward_idempotency(model,expected):
    w=Wallet(1,model)
    assert grant(w,'node','1um') and grant(w,'enabler','cmp')
    assert not grant(w,'node','1um')
    before=w.export()
    with pytest.raises(ValueError,match='conflicting'):
        grant(w,'node','1um',1)
    assert w.export()==before and w.state['tickets']==expected
    assert Wallet.restore(w.export()).export()==w.export()


def test_unfunded_and_invalid_roster_atomic():
    w=Wallet(1)
    before=w.export()
    for op in [{'op':'draw'},{'op':'redeem','id':'capacity_flexibility'},
               {'op':'deck','ids':['price_quote']},{'op':'caps','values':['dual_site']},
               {'op':'grant','row':{}},{'op':'nope'}]:
        with pytest.raises(ValueError):
            w.apply(op)
        assert w.export()==before


def test_journal_restore_rejects_forged_balances_and_duplicate_operation():
    w=Wallet(1);grant(w,'node','1um');w.apply({'op':'draw'})
    for field in ('tickets','points','urMiss','drawRng'):
        bad=w.export();bad['state'][field]+=1
        with pytest.raises(ValueError): Wallet.restore(bad)
    bad=w.export();bad['journal'].append(copy.deepcopy(bad['journal'][0]))
    with pytest.raises(ValueError): Wallet.restore(bad)
    assert Wallet.restore(w.export()).export()==w.export()


def test_pending_contract_and_annual_delivery_survive_resume():
    g=FakeEngine();s=Session(g,7);g.offers=[Contract('client')];g.accept_offer(0)
    for _ in range(2): g.step_quarter()
    s=Session.restore(s.save(encode),decode);g=s.engine
    assert s.ledger.checkpoint()['durations']==[4]
    assert s.wallet.state['tickets']==0
    for _ in range(2): g.step_quarter()
    s.sync()
    assert s.wallet.state['tickets']==2
    assert {x['kind'] for x in s.ledger.rows()}=={'delivery_client','annual_delivery'}
    s.draw();raw=s.save(encode);q=Session.restore(raw,decode)
    assert q.save(encode)==raw and q.wallet.state['tickets']==1
    assert q.draw()==s.draw()
    assert q.wallet.export()==s.wallet.export()
    q.sync();assert q.wallet.state['tickets']==0


def test_shortfall_persists_and_migration_does_not_backfill():
    g=FakeEngine();s=Session(g,1);g.offers=[Contract('client')];g.accept_offer(0)
    g.short={'client'};g.step_quarter();g.short.clear()
    q=Session.restore(s.save(encode),decode)
    for _ in range(3): q.engine.step_quarter()
    q.sync();assert q.wallet.state['tickets']==0
    old=FakeEngine();old.offers=[Contract('old')];old.accept_offer(0);old.step_quarter()
    legacy=Session(old,1,legacy=True)
    assert legacy.wallet.state['tickets']==0 and legacy.ledger.checkpoint()['durations']==[None]
    for _ in range(3): old.step_quarter()
    legacy.sync();assert legacy.wallet.state['tickets']==0


def test_legacy_without_explicit_opt_in_is_rejected():
    g=FakeEngine();g.step_quarter()
    with pytest.raises(ValueError,match='migration'): Session(g,1)
    assert not getattr(g,'_r6_shadow_attached',False)


def test_pending_event_and_fab_resume_idempotency():
    g=FakeEngine();s=Session(g,3)
    g.pending_event={'id':'intel_audit','once':True,'choices':[{}]}
    g.player.fabs.append(Fab('Fab 2','1um',2))
    q=Session.restore(s.save(encode),decode);g=q.engine
    assert q.wallet.state['tickets']==0
    g.resolve_event(0);g.step_quarter();g.step_quarter();q.sync()
    assert q.wallet.state['tickets']==2
    assert 'fab' in q.wallet.state['caps']
    raw=q.save(encode);bad=json.loads(raw);bad['wallet']['state']['tickets']+=1
    with pytest.raises(ValueError,match='checksum'): Session.restore(json.dumps(bad),decode)
    assert Session.restore(raw,decode).wallet.export()==q.wallet.export()


def test_contract_checkpoint_alignment_and_future_flag():
    g=FakeEngine();s=Session(g,1);g.offers=[Contract('client')];g.accept_offer(0)
    raw=json.loads(s.save(encode));raw['observer']['durations']=[]
    raw['checksum']=digest({k:v for k,v in raw.items() if k!='checksum'})
    with pytest.raises(ValueError,match='alignment'): Session.restore(json.dumps(raw),decode)
    raw=json.loads(s.save(encode));raw['observer']['annual']={'1987':{'1':True}}
    raw['checksum']=digest({k:v for k,v in raw.items() if k!='checksum'})
    with pytest.raises(ValueError,match='future'): Session.restore(json.dumps(raw),decode)


def test_draw_and_exchange_replay_and_roster_limits():
    w=Wallet(8);w.apply({'op':'caps','values':sorted(CAPS)})
    # Synthetic, uniquely identified grants only for this state-machine test.
    for i in range(150): grant(w,'enabler',str(i),i)
    while w.state['tickets']: w.apply({'op':'draw'})
    for c in CARD.values():
        if c['side']=='player' and not c['gate'] and c['id'] not in w.state['owned']:
            w.apply({'op':'redeem','id':c['id']})
    high=[c['id'] for c in CARD.values() if c['stars']==5 and c['id'] in w.state['owned']]
    assert len(high)>=2
    before=w.export()
    with pytest.raises(ValueError,match='roster'):
        w.apply({'op':'deck','ids':CFG['starter']+high[:2]})
    assert w.export()==before
    assert Wallet.restore(w.export()).export()==w.export()


def test_10000_draws_exact_js_parity():
    if not shutil.which('node'): pytest.fail('Node required for cross-language parity')
    code="""const C=require('./r6_core'),G=C.create(require('./catalog.json'),require('./settings.json'));
let s={...G.init(20261129),caps:['fab','node','packaging','quality'],tickets:10000};const out=[];
for(let i=0;i<10000;i++){s=G.draw(s);out.push([s.lastDraw.id,s.lastDraw.stars,s.lastDraw.duplicate,s.points,s.srMiss,s.urMiss,s.drawRng,s.tickets])}
console.log(JSON.stringify(out));"""
    expected=json.loads(subprocess.check_output(['node','-e',code],cwd=HERE,text=True))
    s=dict(initial(20261129),caps=sorted(CAPS),tickets=10000)
    actual=[]
    for _ in range(10000):
        s=draw_once(s);a=s['lastDraw']
        actual.append([a['id'],a['stars'],a['duplicate'],s['points'],s['srMiss'],s['urMiss'],s['drawRng'],s['tickets']])
    assert actual==expected


def test_actual_engine_sidecar_resume(tmp_path):
    root=repo_root()
    from chipwar import SemiconductorEngine
    from chipwar.save import to_dict
    from tools.simulate import POLICIES
    results=[]
    for company in COMPANIES:
        plain=SemiconductorEngine(seed=2,company=company,difficulty='normal',offset='none')
        observed=observe(plain)
        session=Session(SemiconductorEngine(seed=2,company=company,difficulty='normal',offset='none'),2)
        quarters=0
        while quarters<16 and not plain.game_over:
            for g in (plain,session.engine): POLICIES['competent'](g)
            assert bool(plain.pending_event)==bool(session.engine.pending_event)
            if plain.pending_event: continue
            a,b=plain.step_quarter(),session.engine.step_quarter()
            assert digest(a)==digest(b)
            quarters+=1
            session.sync()
            if session.wallet.state['tickets']: session.draw()
            if quarters in (2,7,13):
                session=Session.restore(session.save())
            assert digest(to_dict(plain))==digest(to_dict(session.engine))
            assert digest(observed.rows())==digest(session.ledger.rows())
        results.append(dict(company=company,quarters=quarters,draws=session.wallet.state['draws'],
                            tickets=session.wallet.state['tickets'],grants=len(session.wallet.entries),
                            equal_engine=True,equal_ledger=True))
    p=root/'t20_artifacts'/'r6_sidecar_resume.json';p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    assert len(results)==8
