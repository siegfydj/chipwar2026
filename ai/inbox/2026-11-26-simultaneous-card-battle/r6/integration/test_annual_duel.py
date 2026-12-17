"""R6-J fixture, JS parity, and real-engine integration tests."""
import copy
import json
import shutil
import subprocess
from types import SimpleNamespace
import pytest
from annual_duel import Annual, CARD, CFG, RISK, BEATS, compare, start_duel, reveal, advance, support, digest
from collection_bridge import Session, CAPS, HERE
from reward_probe import COMPANIES, repo_root
from test_collection_bridge import encode as old_encode, decode as old_decode
from test_r6_reward_probe import FakeEngine


def test_matchups():
    n=0
    for a in (3,4,5):
        for b in (3,4,5):
            for x in BEATS:
                for y in BEATS:
                    p,r=dict(stars=a,stance=x),dict(stars=b,stance=y)
                    rel,win=compare(p,r)
                    assert win==-compare(r,p)[1]
                    expected=a-b+2*(1 if BEATS[x]==y else -1 if BEATS[y]==x else 0)
                    assert win==(expected>0)-(expected<0);n+=1
    assert n==81
    assert compare(None,None)==('even',0)
    assert compare(None,dict(stars=3,stance='DATA'))==('even',-1)


def test_720_duels_js_parity():
    assert shutil.which('node')
    script="""const G=require('./r6_core').create(require('./catalog.json'),require('./settings.json'));const out=[];
for(const deck of [G.cfg.starter,[...G.cfg.starter,'reliability_qualification','long_term_price']])for(const caps of [[],['fab','node','quality','packaging']])for(const opp of ['umc','samsung','chartered','globalfoundries','smic','intel_foundry'])for(const d of ['easy','normal','hard'])for(let seed=1;seed<=10;seed++){
let s=G.start({...G.init(seed),caps,deck,owned:deck},d,opp,52);let rows=[];while(G.busy(s)){if(s.battle.phase==='select'){rows.push({rng:s.battleRng,handP:s.battle.handP,handR:s.battle.handR,lock:s.battle.rivalLock});let id=s.battle.history.length===1&&seed%2===0?null:s.battle.handP[0];s=G.play(s,id);rows.push(s.battle.last)}else s=G.advance(s)}out.push({rows,net:s.battle.net,support:G.support(s),rng:s.battleRng})}console.log(JSON.stringify(out));"""
    expected=json.loads(subprocess.check_output(['node','-e',script],cwd=HERE,text=True))
    actual=[]
    for deck in (CFG['starter'],CFG['starter']+['reliability_qualification','long_term_price']):
        for caps in ([],['fab','node','quality','packaging']):
            for opp in ('umc','samsung','chartered','globalfoundries','smic','intel_foundry'):
                for d in ('easy','normal','hard'):
                    for seed in range(1,11):
                        state=((seed^0xc8013ea4)*2654435761&0xffffffff) or 1
                        b,state=start_duel(deck,caps,d,opp,52,state);rows=[]
                        while b['phase']!='finished':
                            rows.append(dict(rng=state,handP=b['handP'][:],handR=b['handR'][:],lock=b['rivalLock']))
                            cid=None if len(b['history'])==1 and seed%2==0 else b['handP'][0]
                            b=reveal(b,cid);rows.append(b['history'][-1]);b,state=advance(b,state)
                        actual.append(dict(rows=rows,net=b['net'],support=support(b),rng=state))
    assert len(actual)==720 and actual==expected


def member(client,rival,base):
    return dict(client=client,rival_id=rival,node='1um',support=base,done=rival is None,plays=[],rival_used=[],margin_pct=0.,reserve_pct=0.,max_risk='none')


def fixture_engine():
    g=FakeEngine();g.company='tsmc';g.difficulty='normal';g.game_over=None;g.finance_negotiation=None
    g.cfg={'card_battle':{'rounds':3,'support_clamp':[5,95],'allocation_quarters':2,'penalty_mult':{'none':1,'low':1,'med':1.25,'high':1.5}},'card_rules':{'enabled':False}}
    g.pending_meeting=dict(kind='annual',label='simulated',case_id=None,round=1,used=[],members=[member('A','umc',52),member('B',None,100),member('C','tsmc',74)])
    g.allocations={};g.meeting_log=[];g.messages=[];g.player.cash=100
    g.relation=lambda name:50
    g.log=g.messages.append
    return g


def encode(g):
    return dict(old_encode(g),company=g.company,difficulty=g.difficulty,game_over=g.game_over,finance_negotiation=g.finance_negotiation,cfg=g.cfg,pending_meeting=g.pending_meeting,allocations=g.allocations,meeting_log=g.meeting_log,messages=g.messages,cash=g.player.cash)


def decode(d):
    g=old_decode(d)
    for k in ('company','difficulty','game_over','finance_negotiation','cfg','pending_meeting','allocations','meeting_log','messages'):setattr(g,k,d[k])
    g.player.cash=d['cash'];g.relation=lambda name:50;g.log=g.messages.append
    return g


def finish_fixture(g):
    """Test double only; actual CI below uses production negotiation.finish_meeting."""
    rs=[]
    for m in g.pending_meeting['members']:
        a=dict(share=round(m['support']/100,6),price_mult=round(1-m['margin_pct']/100,6),reserve=round(m['reserve_pct']/100,6),penalty_mult=g.cfg['card_battle']['penalty_mult'][m['max_risk']],until_t=g.t+2,rival_id=m['rival_id'])
        g.allocations[m['client']]=a;rs.append(dict(client=m['client'],**a))
    r=dict(results=rs);g.meeting_log.append(r);g.pending_meeting=None;g.log('meeting settled');return r


def fixture():
    return Annual(Session(fixture_engine(),17),encode,finish_fixture,CARD)


def test_atomic_simultaneous_and_multimember_settle():
    a=fixture();g=a.session.engine;before=digest(encode(g));w=a.session.wallet.export();b=a.battles[0];view=a.public()
    assert 'rivalLock' not in view and 'handR' not in view and 'aiCards' not in view and view['history']==[]
    locked=b['rivalLock'];cid=view['hand'][0]['id'];r=a.submit(cid,0)
    assert r['history'][-1]['r']==locked and r['history'][-1]['p']==cid
    assert digest(encode(g))==before and a.session.wallet.export()==w
    with pytest.raises(ValueError,match='stale'):a.submit(cid,0)
    with pytest.raises(ValueError,match='not selecting'):a.submit(cid,1)
    with pytest.raises(ValueError,match='incomplete'):a.settle(1)
    a.next(1);res=a.auto()
    assert len(res['results'])==3 and g.pending_meeting is None and g.allocations['B']['share']==1
    assert len(a.battles)==2 and all(len(b['history'])==3 for b in a.battles.values())
    assert all(abs(support(b)-b['base'])<=9 for b in a.battles.values())
    assert g.allocations['A']['price_mult']==pytest.approx(1-a.members[0]['margin_pct']/100)
    assert g.allocations['A']['reserve']==pytest.approx(a.members[0]['reserve_pct']/100)
    assert g.allocations['A']['penalty_mult']==g.cfg['card_battle']['penalty_mult'][a.members[0]['max_risk']]
    assert g.player.cash==100-a.cash
    snap=digest(encode(g));assert len(g.meeting_log)==1
    with pytest.raises(ValueError):a.settle(len(a.commands))
    assert digest(encode(g))==snap


def test_resume_in_select_reveal_and_ready():
    a=fixture();a.submit(a.public()['hand'][0]['id'],0)
    for _ in range(3):
        raw=a.save();b=Annual.restore(raw,encode,decode,finish_fixture,CARD)
        assert b.save()==raw and b.public()==a.public() and b.battles==a.battles and b.state==a.state
        if a.phase=='revealed':a.next(len(a.commands))
        else:a.submit(None,len(a.commands))
    while a.phase!='ready':
        if a.phase=='select':a.submit(None,len(a.commands))
        else:a.next(len(a.commands))
    b=Annual.restore(a.save(),encode,decode,finish_fixture,CARD)
    assert a.settle(len(a.commands))==b.settle(len(b.commands))
    assert digest(encode(a.session.engine))==digest(encode(b.session.engine))


def test_invalid_card_state_change_and_corruption():
    a=fixture();raw=a.save()
    with pytest.raises(ValueError):a.submit('unknown',0)
    assert a.save()==raw
    bad=json.loads(raw);bad['commands']=[{'op':'next'}]
    with pytest.raises(ValueError,match='checksum'):Annual.restore(json.dumps(bad),encode,decode,finish_fixture,CARD)
    a.session.engine.player.cash+=1
    with pytest.raises(ValueError,match='changed'):a.submit(None,0)
    for mutate in (lambda g:setattr(g,'pending_event',{'id':'x'}),lambda g:g.pending_meeting.update(kind='scripted'),lambda g:g.cfg['card_rules'].update(enabled=True),lambda g:g.pending_meeting.update(used=['price_quote'])):
        g=fixture_engine();mutate(g)
        with pytest.raises(ValueError):Annual(Session(g,1),encode,finish_fixture,CARD)


def test_staged_finish_failure_and_log_failure_rollback():
    a=fixture();g=a.session.engine
    while a.phase!='ready':
        if a.phase=='select':a.submit(None,len(a.commands))
        else:a.next(len(a.commands))
    before=digest(encode(g));original=a.finish
    def fail(stage):
        finish_fixture(stage);raise RuntimeError('injected staging failure')
    a.finish=fail
    with pytest.raises(RuntimeError):a.settle(len(a.commands))
    assert digest(encode(g))==before and a.phase=='ready'
    a.finish=original
    def fail_log(msg):
        g.messages.append(msg);raise RuntimeError('injected log failure')
    g.log=fail_log
    with pytest.raises(RuntimeError):a.settle(len(a.commands))
    assert digest(encode(g))==before and a.phase=='ready'
    g.log=lambda msg:g.messages.append(msg)
    a.settle(len(a.commands));assert a.phase=='settled'


def test_cost_reservation_insufficient_cash_and_once(monkeypatch):
    # Current official catalog has zero cash costs; exercise the general path
    # with a controlled synthetic cost (not a change to actual data).
    monkeypatch.setitem(CARD['price_quote']['cost'],'cash',60)
    g=fixture_engine();g.player.cash=50;a=Annual(Session(g,17),encode,finish_fixture,CARD)
    while 'price_quote' not in a.battles[0]['handP']:
        a.submit(a.battles[0]['handP'][0],len(a.commands));a.next(len(a.commands))
    before=a.save()
    assert next(x for x in a.public()['hand'] if x['id']=='price_quote')['playable'] is False
    with pytest.raises(ValueError,match='unplayable'):a.submit('price_quote',len(a.commands))
    assert a.save()==before
    g=fixture_engine();a=Annual(Session(g,17),encode,finish_fixture,CARD)
    while 'price_quote' not in a.battles[0]['handP']:
        a.submit(a.battles[0]['handP'][0],len(a.commands));a.next(len(a.commands))
    a.submit('price_quote',len(a.commands));assert a.cash==60 and g.player.cash==100
    while a.phase!='ready':
        if a.phase=='select':a.submit(None,len(a.commands))
        else:a.next(len(a.commands))
    a.settle(len(a.commands));assert g.player.cash==40


def test_actual_engine_annual_campaign():
    """Full actual campaigns with explicit experimental annual adapter. No production patch.
    Not a final balance gate: one seed per company, competent/normal/offset none.
    """
    root=repo_root()
    from chipwar import SemiconductorEngine
    from chipwar.save import to_dict
    from tools.simulate import POLICIES
    rows=[]
    for company in COMPANIES:
        for enabled in (False,True):
            g=SemiconductorEngine(seed=1,company=company,difficulty='normal',offset='none')
            s=Session(g,1,'plus'); meetings=[];original=g.auto_meeting
            def draw_available():
                s.sync()
                while s.wallet.state['tickets']:s.draw()
            def auto():
                if not enabled or not g.pending_meeting or g.pending_meeting.get('kind')!='annual':return original()
                draw_available()
                # Deterministic three-stance deck, prefer rarity within R6-C caps.
                owned=sorted(s.wallet.state['owned'],key=lambda x:(-CARD[x]['stars'],x));deck=[]
                def can(x):return x not in deck and (CARD[x]['stars']==3 or sum(CARD[k]['stars']>=4 for k in deck)<2 and (CARD[x]['stars']!=5 or not any(CARD[k]['stars']==5 for k in deck)))
                for stance in BEATS:deck.append(next(x for x in owned if CARD[x]['stance']==stance and can(x)))
                for x in owned:
                    if len(deck)>=CFG['maxDeck']:break
                    if can(x):deck.append(x)
                s.wallet.apply(dict(op='deck',ids=deck))
                a=Annual(s);before_rng=g.rng.getstate();before_draw=s.wallet.export();before=digest(to_dict(g))
                # Restore from genuine engine/collection snapshot after first reveal;
                # compare state on a detached copy, not swap engine inside the bot.
                if not meetings:
                    v=a.public();a.submit(next((x['id'] for x in v['hand'] if x['playable']),None),v['revision'])
                    b=Annual.restore(a.save());assert b.public()==a.public() and b.battles==a.battles and b.state==a.state
                    assert digest(to_dict(b.session.engine))==before
                result=a.auto();assert g.rng.getstate()==before_rng and s.wallet.export()==before_draw
                assert g.pending_meeting is None and all(m['done'] for m in a.members)
                for m,r in zip(a.members,result['results']):
                    assert g.allocations[m['client']]['share']==r['share']==round(m['support']/100,6)
                    assert r['price_mult']==round(1-m['margin_pct']/100,6) and r['reserve']==round(m['reserve_pct']/100,6)
                meetings.append(dict(t=g.t,date=g.date,duels=[dict(client=a.members[i]['client'],opponent=b['opponent'],base=b['base'],net=b['net'],support=support(b),history=b['history']) for i,b in a.battles.items()],result=result))
                return result
            if enabled:g.auto_meeting=auto
            while not g.game_over:
                POLICIES['competent'](g)
                if g.pending_event:continue
                g.step_quarter();draw_available()
            s.sync();h=g.history[-1];outcome=(g.end_state_result or {}).get('kind') or ('bankruptcy' if g.game_over=='公司破產' else 'term')
            rows.append(dict(company=company,enabled=enabled,seed=1,quarters=len(g.history),outcome=outcome,end=h['date'],node=g.player.best_node,mcap=h['market_cap'],cash=h['cash'],tickets=s.wallet.state['tickets'],draws=s.wallet.state['draws'],owned=len(s.wallet.state['owned']),meetings=meetings,save_sha256=digest(to_dict(g))))
    p=root/'t20_artifacts'/'r6_annual_campaign.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert len(rows)==16 and any(x['meetings'] for x in rows if x['enabled'])
