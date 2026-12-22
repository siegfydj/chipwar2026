"""R6-J research-only adapter for an existing, untouched annual meeting.
No patch to production engine. The existing committee and allocation writer are
used; old AP/effects and new star resolution are mutually exclusive.
"""
from __future__ import annotations
import copy
import math
import json
from types import SimpleNamespace
from collection_bridge import CARD, CARDS, CFG, Session, rng, require, eligible, digest

BEATS = {'DATA': 'TRUST', 'TRUST': 'TERMS', 'TERMS': 'DATA'}
RISK = ('none', 'low', 'med', 'high')
RIVALS = {'tsmc','umc','chartered','samsung','globalfoundries','smic','intel_foundry'}
FORMAT = 'chipwar-r6-annual-research-v1'


def compare(a, b):
    if a is None or b is None:
        return ('even', int(a is not None)-int(b is not None))
    relation = 'even' if a['stance']==b['stance'] else 'win' if BEATS[a['stance']]==b['stance'] else 'lose'
    n = a['stars']-b['stars'] + CFG['counterBonus']*({'even':0,'win':1,'lose':-1}[relation])
    return relation, (n>0)-(n<0)


def shuffle(seq, state):
    seq=list(seq)
    for i in range(len(seq)-1,0,-1):
        state,j=rng(state,i+1)
        seq[i],seq[j]=seq[j],seq[i]
    return state,seq


def card(b,cid):
    if cid is None: return None
    return CARD.get(cid) or next(c for c in b['aiCards'] if c['id']==cid)


def lock(b,state):
    prev=b['history'][-1]['r'] if b['history'] else None
    prior=dict(DATA=2,TRUST=1,TERMS=2)
    if 'node' in b['caps']: prior=dict.fromkeys(prior,2)
    d=b['difficulty']
    for row in b['history'] if d=='hard' else b['history'][-1:]:
        c=card(b,row['p'])
        if c: prior[c['stance']]+=1
    weights=[]
    for cid in b['handR']:
        c=card(b,cid)
        if d=='easy': weight=12 if prev is not None and card(b,prev)['stance']==c['stance'] else 1
        else:
            score=sum(prior[k]*compare(c,dict(stars=3,stance=k))[1] for k in BEATS)
            weight=max(1,(3 if d=='hard' else 2)+score)*(c['stars']-2 if d=='hard' else 1)
        weights.append(weight)
    chosen=None
    if weights:
        state,n=rng(state,sum(weights))
        for cid,w in zip(b['handR'],weights):
            if n<w:
                chosen=cid;break
            n-=w
    b['rivalLock']=chosen
    b['phase']='select'
    return state


def start_duel(deck,caps,difficulty,opponent,base,state):
    require(difficulty in CFG['difficulty'] and opponent in RIVALS and math.isfinite(base) and 0<=base<=100,'invalid duel')
    require(CFG['minDeck']<=len(deck)<=CFG['maxDeck'] and len(set(deck))==len(deck) and all(cid in CARD and eligible(CARD[cid],dict(caps=caps)) for cid in deck),'invalid deck')
    require(len({CARD[x]['stance'] for x in deck})==3 and sum(CARD[x]['stars']>=4 for x in deck)<=2 and sum(CARD[x]['stars']==5 for x in deck)<=1,'invalid roster')
    state,p=shuffle(deck,state)
    # R6-C provisional shared capability gates; TSMC rival uses generic templates.
    pool=[c for c in CARDS if c['side']=='rival' and opponent in (c['rivals'] or []) and (not c['gate'] or c['gate'] in caps)]
    pool += [dict(c,id='ai_'+c['id'],side='rival') for c in CARDS if eligible(c,dict(caps=caps))]
    state,pool=shuffle(pool,state)
    target=CFG['difficulty'][difficulty]['deck']
    budget=0 if difficulty=='easy' else 1 if difficulty=='normal' or 'packaging' in caps else 2
    top=1 if difficulty=='hard' and 'packaging' in caps else 0
    out=[]
    for stance in BEATS:
        c=next((c for c in pool if c['stars']==3 and c['stance']==stance),None)
        if c: out.append(c)
    for c in [c for c in pool if c['stars']==5][:top]:
        if len(out)<target and c not in out: out.append(c)
    for c in (c for c in pool if c['stars']==4):
        if len(out)>=target or sum(x['stars']==4 for x in out)>=budget: break
        if c not in out: out.append(c)
    for c in (c for c in pool if c['stars']==3):
        if len(out)>=target: break
        if c not in out: out.append(c)
    require(len(out)==target,'insufficient opponent pool')
    state,r=shuffle([c['id'] for c in out],state)
    n=CFG['difficulty'][difficulty]['hand'];h=CFG['handSize']
    b=dict(difficulty=difficulty,opponent=opponent,base=base,caps=list(caps),aiCards=out,
           handP=p[:h],deckP=p[h:],handR=r[:n],deckR=r[n:],history=[],net=0,phase='select',rivalLock=None)
    state=lock(b,state)
    return b,state


def support(b):
    lo,hi=CFG['supportBounds']
    return max(lo,min(hi,b['base']+CFG['supportDelta']*b['net']))


def reveal(b,cid):
    require(b['phase']=='select' and (cid is None or cid in b['handP']),'illegal play')
    b=copy.deepcopy(b); r=b['rivalLock']
    require(r is None or r in b['handR'],'invalid lock')
    rel,win=compare(card(b,cid),card(b,r)); before=support(b)
    if cid is not None: b['handP'].remove(cid)
    if r is not None: b['handR'].remove(r)
    b['net']+=win
    b['history'].append(dict(p=cid,r=r,relation=rel,win=win,before=before,after=support(b)))
    b['phase']='revealed';b['rivalLock']=None
    return b


def advance(b,state):
    require(b['phase']=='revealed','not revealed')
    b=copy.deepcopy(b)
    if len(b['history'])==CFG['exchanges']:
        b['phase']='finished';return b,state
    for side,n in [('P',CFG['handSize']),('R',CFG['difficulty'][b['difficulty']]['hand'])]:
        a=b['hand'+side]+b['deck'+side];b['hand'+side],b['deck'+side]=a[:n],a[n:]
    state=lock(b,state)
    return b,state


class Annual:
    """Explicit opt-in research session, not a replacement for old web/CLI APIs.

    Existing engine stays frozen during exchange; validate an anchor each time.
    No old AP or legacy card effects are applied. Commit the existing allocation
    writer's output once; staged cash / concessions apply even on a loss.
    """
    def __init__(self, session, encode=None, finish=None, authority=None):
        if encode is None:
            from chipwar.save import to_dict as encode
        if finish is None or authority is None:
            from chipwar import negotiation as nego
            if finish is None: finish=nego.finish_meeting
            if authority is None: authority=nego.cards(session.engine)
        self.session=session;g=session.engine;mt=g.pending_meeting
        require(mt and mt.get('kind')=='annual' and not g.pending_event and not g.game_over and not g.finance_negotiation,'not an available annual meeting')
        require(not g.cfg.get('card_rules',{}).get('enabled') and not mt.get('global'),'old specials enabled')
        require(g.cfg['card_battle']['rounds']==CFG['exchanges'] and list(g.cfg['card_battle']['support_clamp'])==CFG['supportBounds'],'meeting rule mismatch')
        require(mt.get('round')==1 and not mt.get('used') and all(not m['plays'] and not m.get('rival_used') and not m['margin_pct'] and not m['reserve_pct'] and m['max_risk']=='none' for m in mt['members']),'meeting already played')
        require(all(m['done']==(m['rival_id'] is None) and (m['rival_id'] is None or m['rival_id'] in RIVALS) and math.isfinite(m['support']) and 0<=m['support']<=100 for m in mt['members']) and any(not m['done'] for m in mt['members']),'invalid contested members')
        require(len({m['client'] for m in mt['members']})==len(mt['members']),'duplicate committee client')
        for cid,c in CARD.items():
            raw=authority.get(cid)
            require(raw is not None and all(raw.get(k)==c[k] for k in ('side','stance','cost','requires','rivals')),'catalog authority mismatch: '+cid)
        self.encode=encode;self.finish=finish;self.authority=authority
        session.sync();self.wallet=copy.deepcopy(session.wallet.state)
        self.anchor=self._fingerprint()
        self.members=copy.deepcopy(mt['members']);self.battles={};self.cash=0;self.commands=[];self.phase='select'
        self.indices=[i for i,m in enumerate(self.members) if not m['done']]
        self.cursor=0
        self.state=int(digest(['R6-J',session.wallet.seed,g.company,g.t])[:8],16) or 1
        self._open()

    def _fingerprint(self):
        return digest([self.encode(self.session.engine),self.session.wallet.export(),self.session.ledger.checkpoint()])

    def _guard(self,revision):
        require(type(revision) is int and revision==len(self.commands),'stale revision')
        require(self.phase!='settled' and self._fingerprint()==self.anchor,'meeting state changed')

    def _open(self):
        idx=self.indices[self.cursor];m=self.members[idx]
        b,self.state=start_duel(self.wallet['deck'],self.wallet['caps'],self.session.engine.difficulty,m['rival_id'],m['support'],self.state)
        self.battles[idx]=b;self.phase='select'

    def _cost(self,cid):
        return self.authority[cid]['cost']

    def _allowed(self,cid):
        g=self.session.engine;m=self.members[self.indices[self.cursor]];c=self.authority[cid];req=c['requires'];ct='idm' if g.company in ('samsung','intel_foundry') else 'pure_play'
        return ((not req.get('tech') or req['tech'] in g.player.researched) and req.get('company_type','any') in ('any',ct)
                and g.relation(m['client'])>=req.get('min_relationship',0) and self.cash+self._cost(cid)['cash']<=g.player.cash+1e-9)

    def public(self):
        out=dict(phase=self.phase,revision=len(self.commands),cash_reserved=self.cash,members=[dict(client=m['client'],rival_id=m['rival_id'],support=m['support'],done=m['done']) for m in self.members])
        if self.phase in ('select','revealed'):
            idx=self.indices[self.cursor];b=self.battles[idx]
            out.update(member=idx,exchange=len(b['history'])+(1 if self.phase=='select' else 0),support=support(b),net=b['net'],
                       hand=[dict(id=x,playable=self._allowed(x)) for x in b['handP']],rival_locked=b['rivalLock'] is not None,
                       history=copy.deepcopy(b['history']))
        return out

    def submit(self,cid,revision):
        self._guard(revision);require(self.phase=='select','not selecting')
        idx=self.indices[self.cursor];b=self.battles[idx]
        require(cid is None or (isinstance(cid,str) and cid in b['handP'] and self._allowed(cid)),'unplayable card')
        b=reveal(b,cid);m=copy.deepcopy(self.members[idx]);cost=0
        row=b['history'][-1];round_no=len(b['history'])
        if cid is not None:
            c=self._cost(cid);cost=c['cash'];m['margin_pct']+=c['margin_pct'];m['reserve_pct']+=c['reserve_capacity_pct'];m['max_risk']=max((m['max_risk'],c['penalty_risk']),key=RISK.index)
        for side,key in [('player','p'),('rival','r')]:
            if row[key] is not None:
                # Legacy summary readers use canonical card IDs. Keep virtual IDs in
                # the separate duel history, not in the legacy allocation log.
                cid_log=row[key].removeprefix('ai_') if side=='rival' else row[key]
                m['plays'].append(dict(side=side,card=cid_log,round=round_no))
        m['support']=support(b)
        self.cash+=cost;self.members[idx]=m;self.battles[idx]=b;self.phase='revealed';self.commands.append(dict(op='play',id=cid))
        return self.public()

    def next(self,revision):
        self._guard(revision);require(self.phase=='revealed','not revealed')
        idx=self.indices[self.cursor];b,self.state=advance(self.battles[idx],self.state);self.battles[idx]=b
        self.commands.append(dict(op='next'))
        if b['phase']=='finished':
            self.members[idx]['done']=True;self.cursor+=1
            if self.cursor==len(self.indices): self.phase='ready'
            else: self._open()
        else: self.phase='select'
        return self.public()

    def auto(self):
        while self.phase in ('select','revealed'):
            if self.phase=='revealed': self.next(len(self.commands));continue
            v=self.public();idx=self.indices[self.cursor];b=self.battles[idx];weights=dict.fromkeys(BEATS,1)
            for row in b['history']:
                c=card(b,row['r'])
                if c: weights[c['stance']]+=1
            def key(cid):
                c=CARD[cid];score=sum(weights[k]*compare(c,dict(stars=3,stance=k))[1] for k in BEATS)
                return (-score,-c['stars'],cid)
            options=[c['id'] for c in v['hand'] if c['playable'] and self._cost(c['id'])['cash']<=0.2*max(0,self.session.engine.player.cash-self.cash)]
            self.submit(min(options,key=key) if options else None,len(self.commands))
        return self.settle(len(self.commands))

    def settle(self,revision):
        self._guard(revision);require(self.phase=='ready' and all(m['done'] for m in self.members),'meeting incomplete')
        g=self.session.engine;mt=copy.deepcopy(g.pending_meeting);mt['members']=copy.deepcopy(self.members)
        messages=[]
        # Existing writer operates on a staged facade: an exception before commit
        # cannot change the real engine, observer, wallet, or primary RNG.
        stage=SimpleNamespace(cfg=copy.deepcopy(g.cfg),t=g.t,date=g.date,pending_meeting=mt,
                              allocations=copy.deepcopy(g.allocations),meeting_log=copy.deepcopy(g.meeting_log),log=messages.append)
        result=self.finish(stage)
        require(stage.pending_meeting is None and len(result['results'])==len(self.members),'invalid settlement')
        old=(g.player.cash,g.pending_meeting,g.allocations,g.meeting_log,list(g.messages))
        try:
            g.player.cash-=self.cash;g.pending_meeting=None;g.allocations=stage.allocations;g.meeting_log=stage.meeting_log
            for msg in messages:g.log(msg)
        except Exception:
            g.player.cash,g.pending_meeting,g.allocations,g.meeting_log,g.messages=old
            raise
        self.phase='settled'
        return copy.deepcopy(result)

    def save(self):
        self._guard(len(self.commands))
        body=dict(format=FORMAT,session=self.session.save(self.encode),commands=copy.deepcopy(self.commands))
        return json.dumps(dict(body,checksum=digest(body)),ensure_ascii=False,allow_nan=False)

    @classmethod
    def restore(cls,raw,encode=None,decode=None,finish=None,authority=None):
        body=json.loads(raw);require(isinstance(body,dict) and set(body)=={'format','session','commands','checksum'} and body['format']==FORMAT,'invalid meeting save')
        checksum=body.pop('checksum');require(checksum==digest(body),'meeting checksum mismatch')
        require(isinstance(body['commands'],list) and len(body['commands'])<=128,'invalid commands')
        session=Session.restore(body['session'],decode);a=cls(session,encode,finish,authority)
        for cmd in body['commands']:
            require(isinstance(cmd,dict) and 'op' in cmd,'invalid command')
            if set(cmd)=={'op','id'} and cmd['op']=='play': a.submit(cmd['id'],len(a.commands))
            elif set(cmd)=={'op'} and cmd['op']=='next': a.next(len(a.commands))
            else: raise ValueError('invalid command')
        return a
