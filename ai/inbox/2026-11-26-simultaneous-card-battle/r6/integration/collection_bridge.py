"""R6-I research collection sidecar. No production engine or UI mutation.

All grants come from the trusted observer, never a player-submitted claim API.
An event journal deterministically rebuilds the wallet; checksums detect corruption,
not malicious modification or rollback. No paid currency or victory rewards.
"""
import copy
import hashlib
import json
from pathlib import Path
from resumable_probe import attach, CORE, PLUS, digest

HERE = Path(__file__).resolve().parent
CARDS = json.loads((HERE/'catalog.json').read_text(encoding='utf-8'))
CFG = json.loads((HERE/'settings.json').read_text(encoding='utf-8'))
CARD = {c['id']: c for c in CARDS}
RULE_HASH = digest([CARDS, CFG, 'R6-C-roster', 'cap-map-v1'])
MASK = 0xffffffff
CAPS = {'fab', 'node', 'quality', 'packaging'}
TIERS = (3, 4, 5)
FORMAT = 'chipwar-r6-research-v1'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rng(state, n):
    require(type(state) is int and 1 <= state <= MASK and type(n) is int and 1 <= n <= MASK, 'invalid RNG')
    limit = MASK - MASK % n
    while True:
        state ^= (state << 13) & MASK
        state ^= state >> 17
        state ^= (state << 5) & MASK
        if state <= limit:
            return state, (state-1) % n


def engine_caps(g):
    done = set(g.player.researched)
    nodes = {t for t in done if g.techs.techs[t]['kind'] == 'node'}
    return sorted(k for k, yes in (('fab', any(f.operational for f in g.player.fabs)),
        ('node', bool(nodes-{'2um'})), ('quality', 'quality_cert' in done),
        ('packaging', any(g.techs.techs[t]['kind']=='packaging' for t in done))) if yes)


def initial(seed):
    require(type(seed) is int and 0 <= seed <= MASK, 'invalid seed')
    return dict(owned=list(CFG['starter']), deck=list(CFG['starter']), tickets=0, points=0,
                srMiss=0, urMiss=0, draws=0, drawRng=((seed ^ 0xa341316c)*2654435761 & MASK) or 1,
                caps=[], lastDraw=None)


def eligible(card, s):
    return card['side']=='player' and (not card['gate'] or card['gate'] in s['caps'])


def draw_once(s):
    """Exact integer draw algorithm and catalog order from R6-C JS."""
    require(s['tickets']>0, 'no ticket')
    tiers = {k:[c for c in CARDS if c['stars']==k and eligible(c,s)] for k in TIERS}
    require(all(tiers.values()), 'incomplete pool')
    r = {int(k):v for k,v in CFG['rates'].items()}
    if s['urMiss']>=CFG['urPity']-1:
        r={3:0,4:0,5:10000}
    elif s['srMiss']>=CFG['srPity']-1:
        r={3:0,4:10000-r[5],5:r[5]}
    st, n = rng(s['drawRng'],10000)
    k = 5 if n<r[5] else 4 if n<r[5]+r[4] else 3
    st, i = rng(st,len(tiers[k]))
    cid=tiers[k][i]['id']
    dup=cid in s['owned']
    points=CFG['duplicate'][str(k)] if dup else 0
    return dict(s, tickets=s['tickets']-1, draws=s['draws']+1, drawRng=st,
                owned=s['owned'] if dup else sorted(s['owned']+[cid]), points=s['points']+points,
                srMiss=s['srMiss']+1 if k==3 else 0, urMiss=0 if k==5 else s['urMiss']+1,
                lastDraw=dict(id=cid,stars=k,duplicate=dup,points=points))


class Wallet:
    def __init__(self, seed, model='plus'):
        require(model in ('core','plus'),'invalid reward model')
        self.seed,self.model=seed,model
        self.state=initial(seed)
        self.entries={}
        self.journal=[]

    def apply(self, op):
        op=copy.deepcopy(op)
        require(isinstance(op,dict) and 'op' in op,'invalid operation')
        s=self.state
        kind=op['op']
        if kind=='caps':
            require(set(op)=={'op','values'} and isinstance(op['values'],list) and
                    all(isinstance(x,str) and x in CAPS for x in op['values']),'invalid capabilities')
            values=sorted(set(s['caps'])|set(op['values']))
            if values==s['caps']:
                return False
            op['values']=values
            s=dict(s,caps=values)
        elif kind=='grant':
            require(set(op)=={'op','row'},'invalid grant')
            row=op['row']
            require(isinstance(row,dict) and set(row)=={'kind','entity','t','date','evidence'} and
                    row['kind'] in PLUS and isinstance(row['entity'],str) and bool(row['entity']) and
                    type(row['t']) is int and row['t']>=0 and isinstance(row['date'],str) and
                    isinstance(row['evidence'],dict),'invalid reward row')
            key=(row['kind'],row['entity'])
            if key in self.entries:
                require(self.entries[key]==row,'conflicting reward evidence')
                return False
            self.entries[key]=row
            s=dict(s,tickets=s['tickets']+int(row['kind'] in (CORE if self.model=='core' else PLUS)))
        elif kind=='draw':
            require(set(op)=={'op'},'invalid draw')
            s=draw_once(s)
        elif kind=='redeem':
            require(set(op)=={'op','id'} and isinstance(op['id'],str),'invalid exchange')
            c=CARD.get(op['id'])
            require(c is not None and eligible(c,s) and c['id'] not in s['owned'],'unavailable exchange')
            cost=CFG['exchange'][str(c['stars'])]
            require(s['points']>=cost,'not enough points')
            s=dict(s,points=s['points']-cost,owned=sorted(s['owned']+[c['id']]))
        elif kind=='deck':
            ids=op.get('ids')
            require(set(op)=={'op','ids'} and isinstance(ids,list) and all(isinstance(x,str) for x in ids) and
                    CFG['minDeck']<=len(ids)<=CFG['maxDeck'] and len(set(ids))==len(ids) and
                    all(x in s['owned'] for x in ids),'invalid deck')
            require(len({CARD[x]['stance'] for x in ids})==3 and sum(CARD[x]['stars']>=4 for x in ids)<=2 and
                    sum(CARD[x]['stars']==5 for x in ids)<=1,'invalid roster')
            s=dict(s,deck=ids)
        else:
            raise ValueError('unknown operation')
        self.state=s
        self.journal.append(op)
        return True

    def sync(self, ledger, caps):
        self.apply(dict(op='caps',values=caps))
        for row in ledger.rows():
            self.apply(dict(op='grant',row=row))

    def export(self):
        return copy.deepcopy(dict(version=1,rule_hash=RULE_HASH,seed=self.seed,model=self.model,
                                  journal=self.journal,state=self.state))

    @classmethod
    def restore(cls, data):
        require(isinstance(data,dict) and set(data)=={'version','rule_hash','seed','model','journal','state'} and
                type(data['version']) is int and data['version']==1 and data['rule_hash']==RULE_HASH and
                isinstance(data['journal'],list) and len(data['journal'])<=100000,'invalid wallet save')
        w=cls(data['seed'],data['model'])
        for op in data['journal']:
            require(w.apply(op),'duplicate or noncanonical operation')
        require(digest(w.export())==digest(data),'wallet replay mismatch')
        return w


class Session:
    def __init__(self, engine, seed, model='plus', legacy=False):
        self.engine=engine
        self.wallet=Wallet(seed,model)
        ck=dict(entries=[],durations=[None]*len(engine.player.contracts),annual={}) if legacy else None
        self.ledger=attach(engine,ck)
        self.sync()

    def sync(self):
        self.wallet.sync(self.ledger,engine_caps(self.engine))

    def draw(self):
        self.sync()
        self.wallet.apply({'op':'draw'})
        return copy.deepcopy(self.wallet.state['lastDraw'])

    def save(self, encode=None):
        if encode is None:
            from chipwar.save import to_dict as encode
        self.sync()
        body=dict(format=FORMAT,engine=copy.deepcopy(encode(self.engine)),wallet=self.wallet.export(),
                  observer=self.ledger.checkpoint())
        return json.dumps(dict(body,checksum=digest(body)),ensure_ascii=False,allow_nan=False)

    @classmethod
    def restore(cls, raw, decode=None):
        if decode is None:
            from chipwar.save import from_dict as decode
        body=json.loads(raw)
        require(isinstance(body,dict) and set(body)=={'format','engine','wallet','observer','checksum'} and
                body['format']==FORMAT,'invalid envelope')
        checksum=body.pop('checksum')
        require(checksum==digest(body),'save checksum mismatch')
        w=Wallet.restore(body['wallet'])
        require(digest(sorted(w.entries.values(),key=lambda r:(r['t'],r['kind'],r['entity'])))==
                digest(body['observer']['entries']),'wallet and observer diverged')
        g=decode(copy.deepcopy(body['engine']))
        obj=cls.__new__(cls)
        obj.engine,obj.wallet,obj.ledger=g,w,attach(g,body['observer'])
        before=digest(w.export())
        obj.sync()
        require(digest(w.export())==before,'capabilities diverged on restore')
        return obj
