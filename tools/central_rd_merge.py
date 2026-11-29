"""Validate and merge original RD checkpoint ZIP with verified cloud shards.

Usage: python tools/central_rd_merge.py CHECKPOINT.zip night-rd-*.zip --out NEW_DIRECTORY
Optional --baseline paths point to the eight complete V1 baseline CSV files.
No engine imports or changes; no automatic upload or network access.
"""
import argparse, csv, hashlib, io, itertools, json, statistics, zipfile
from collections import defaultdict
from pathlib import Path

SOURCE = '4061c34d8971b44f4ae8364d308aca2e52eb2797'
COMPANIES = ('tsmc','umc','chartered','samsung','globalfoundries','smic','intel_foundry','startup')
VALUES = ('0','0.1','0.15','0.2','0.25','0.3','0.35')
VARIANTS = ['config.rd_early_penalty_per_year='+v for v in VALUES]
OFFSETS = ('none','mid')
OUTCOMES = {'term','bankruptcy','delisting','acquisition'}
CHECKPOINT_SHA = 'e8f8d4c902e897800dd9757c0388e06c8f054d7c159c9e3a3078b3d4da14cd40'
EXPECTED_REPLAY = '618743b36fbd9099dc46f601dc1f12c3538be7a9a46587520546bb63028c888f'
PREFIX='ai/inbox/2026-11-24-night-rd-penalty-sweep/'

def require(cond,msg):
    if not cond: raise ValueError(msg)

def sha(b): return hashlib.sha256(b).hexdigest()
def read(b): return list(csv.DictReader(io.StringIO(b.decode('utf-8'))))
def key(r): return (r['variant'],r['company'],r['offset'],r['policy'],int(r['seed']))
def replay_hash(rows): return sha(json.dumps(sorted(rows,key=key),sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
def grid(companies, policy, seeds): return set(itertools.product(VARIANTS,companies,OFFSETS,[policy],seeds))
def check(rows, expected):
    require(len(rows)==len(expected) and set(map(key,rows))==expected,'Duplicate, missing or unexpected samples')
    require(all(r['outcome'] in OUTCOMES and r['year'] and r['mcap'] and r['cash'] for r in rows),'Invalid outcome or fields')

def table(head, data):
    return '\n'.join(['| '+' | '.join(head)+' |','| '+' | '.join(['---']*len(head))+' |']+['| '+' | '.join(map(str,r))+' |' for r in data])+'\n\n'

def failures(rows): return [r for r in rows if r['outcome']!='term']
def rate(rows): return 100*len(failures(rows))/len(rows)
def fmt(rows): return f'{len(failures(rows))}/{len(rows)} ({rate(rows):.1f}%)'
def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(sorted(rows,key=key))

def main():
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('artifacts',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',type=Path,nargs='*',default=[]);a=p.parse_args()
    require(not a.out.exists(),'Use a new output directory; no overwriting')
    require(sha(a.checkpoint.read_bytes())==CHECKPOINT_SHA,'Original checkpoint ZIP digest mismatch')
    with zipfile.ZipFile(a.checkpoint) as z:
        require(z.testzip() is None,'Checkpoint CRC failure')
        m=json.loads(z.read(PREFIX+'checkpoint_manifest.json'));require(m['source_sha']==SOURCE,'Wrong checkpoint source')
        for f in m['files']:
            b=z.read(PREFIX+f['path']);require(len(b)==f['bytes'] and sha(b)==f['sha256'],'Checkpoint evidence digest mismatch')
        competent=read(z.read(PREFIX+'files/competent.partial.csv'));spam=read(z.read(PREFIX+'files/spam.csv'))
    check(competent,grid(['tsmc'],'competent',range(1,101))|grid(COMPANIES[1:],'competent',range(1,21)))
    check(spam,grid(COMPANIES,'spam',range(1,51)))
    require(replay_hash([r for r in competent+spam if r['seed']=='1'])==EXPECTED_REPLAY,'Original replay digest mismatch')
    basecount=len(competent)+len(spam);shards={};replay_verified=False;evidence=[]
    for f in a.artifacts:
        with zipfile.ZipFile(f) as z:
            require(z.testzip() is None,'Artifact CRC failure')
            if 'replay.csv' in z.namelist() and 'manifest.json' not in z.namelist():
                rows=read(z.read('replay.csv'));check(rows,grid(COMPANIES,'competent',[1])|grid(COMPANIES,'spam',[1]))
                require(replay_hash(rows)==EXPECTED_REPLAY,'Cloud replay digest mismatch')
                replay_verified=True;continue
            m=json.loads(z.read('manifest.json'));c=m['company']
            require(m['status']=='PASS' and m['mode']=='rd' and m['source_sha']==SOURCE and c in COMPANIES[1:] and c not in shards,'Invalid or repeated shard')
            b=z.read(m['file']);require(sha(b)==m['sha256'] and m['rows']==1120,'Shard checksum or rows mismatch')
            require(z.read('source_sha.txt').decode().strip()==SOURCE and z.read('python_version.txt').decode().strip()=='Python 3.13.5','Wrong runtime/source')
            rows=read(b);check(rows,grid([c],'competent',range(21,101)))
            require(rows[0].keys()==competent[0].keys(),'CSV schema mismatch')
            shards[c]=rows;evidence.append({'company':c,'rows':len(rows),'csv_sha256':sha(b),'zip_sha256':sha(f.read_bytes())})
    require(replay_verified,'Actual cloud replay artifact required')
    for rows in shards.values(): competent.extend(rows)
    check(competent,grid(['tsmc'],'competent',range(1,101))|grid(COMPANIES[1:],'competent',range(1,21))|grid(shards,'competent',range(21,101)))
    complete=len(shards)==7; rows=competent+spam
    require(len(set(map(key,rows)))==len(rows),'Duplicate merged keys')
    lines=[f'# RD sweep — {"COMPLETE GRID" if complete else "PARTIAL GRID"}\n\n',f'Source SHA: `{SOURCE}`. Failure = outcome != term. Python 3.13.5 replay 224/224 verified. Original files unchanged.\n\n',f'Rows: {len(rows)}/16800; original {basecount}; new {len(rows)-basecount}; missing {16800-len(rows)}.\n\n']
    groups=defaultdict(list)
    for r in rows: groups[r['variant'],r['company'],r['policy'],r['offset']].append(r)
    lines+=['## Coverage\n\n',table(['Company','Competent n/cell','Spam n/cell'],[(c,len(groups[VARIANTS[0],c,'competent','none']),50) for c in COMPANIES])]
    if complete:
        check(competent,grid(COMPANIES,'competent',range(1,101)))
        lines+=['## A. TSMC competent\n\n',table(['Coefficient','none','mid','Delta pp'],[(v,fmt(groups[q,'tsmc','competent','none']),fmt(groups[q,'tsmc','competent','mid']),f"{rate(groups[q,'tsmc','competent','mid'])-rate(groups[q,'tsmc','competent','none']):+.1f}") for v,q in zip(VALUES,VARIANTS)])]
        lines+=['## B. Other companies — mid minus none (pp), n=100 each\n\n',table(['Coefficient',*COMPANIES[1:]],[(v,*[f"{rate(groups[q,c,'competent','mid'])-rate(groups[q,c,'competent','none']):+.1f}" for c in COMPANIES[1:]]) for v,q in zip(VALUES,VARIANTS)])]
        lines+=['## C. Spam — n=50 per company and offset\n\n',table(['Coefficient','Company','none','mid'],[(v,c,fmt(groups[q,c,'spam','none']),fmt(groups[q,c,'spam','mid'])) for v,q in zip(VALUES,VARIANTS) for c in COMPANIES])]
        targets=[]
        for v,q in zip(VALUES,VARIANTS):
            t=rate(groups[q,'tsmc','competent','mid']);d=max(abs(rate(groups[q,c,'competent','mid'])-rate(groups[q,c,'competent','none'])) for c in COMPANIES[1:]);s=sum(len(failures(groups[q,c,'spam',o])) for c in COMPANIES for o in OFFSETS)
            targets.append((v,f'{t:.1f}%',f'{d:.1f}',f'{s}/800','YES' if 5<=t<=15 else 'NO','YES' if d<=10+1e-9 else 'NO'))
        lines+=['## D. Target comparison (no recommendation)\n\n',table(['Coefficient','TSMC mid','Max other abs delta pp','Spam fails','TSMC 5–15%','Other ≤10pp'],targets)]
        lines+=['## E. Competent mid failure year and outcome distribution\n\n',table(['Coefficient','Company','Failures','Median year','Bankruptcy','Delisting','Acquisition'],[(v,c,len(f),statistics.median([int(r['year'].split()[0]) for r in f]) if f else '—',sum(r['outcome']=='bankruptcy' for r in f),sum(r['outcome']=='delisting' for r in f),sum(r['outcome']=='acquisition' for r in f)) for v,q in zip(VALUES,VARIANTS) for c in COMPANIES for f in [failures(groups[q,c,'competent','mid'])]])]
    else:
        lines+=['Final cross-company target comparison withheld until all seven shards exist.\n\n']
    baseline_status='NOT RUN — baseline CSV absent'
    if a.baseline:
        br=[]
        for f in a.baseline: br+=read(f.read_bytes())
        expected=set(itertools.product(['base'],COMPANIES,['none','small','mid','big'],['competent','spam'],range(1,201)))
        require(len(br)==12800 and set(map(key,br))==expected,'Incomplete baseline')
        idx={key(r)[1:]:r for r in br}
        target=[r for r in rows if r['variant']==VARIANTS[-1]]
        mismatches=[]
        for r in target:
            k=key(r)[1:];other=idx.get(k)
            if other is None or {x:y for x,y in r.items() if x!='variant'}!={x:y for x,y in other.items() if x!='variant'}:mismatches.append(k)
        baseline_status=f'{len(target)-len(mismatches)}/{len(target)} match; mismatches={len(mismatches)}'
        require(not mismatches,baseline_status)
    lines+=[f'## Baseline 0.35 cross-check\n\n{baseline_status}\n\n']
    a.out.mkdir(parents=True)
    if complete:
        write_csv(a.out/'competent.csv',competent);write_csv(a.out/'spam.csv',spam)
    (a.out/'report.md').write_text(''.join(lines),encoding='utf-8')
    status={'source_sha':SOURCE,'rows':len(rows),'complete_grid':complete,'replay_verified':True,'shards':evidence,'baseline_check':baseline_status,'checkpoint_zip_sha256':CHECKPOINT_SHA}
    (a.out/'merge_manifest.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    print(json.dumps(status,indent=2))
    return 0 if complete else 1

if __name__=='__main__': raise SystemExit(main())
