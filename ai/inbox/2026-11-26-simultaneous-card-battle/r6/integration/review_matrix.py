"""Reconcile completed R6-I CI evidence; no new campaign or simulated draws."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
from statistics import mean, median
import zipfile
from reward_probe import COMPANIES, CORE, PLUS
from test_reward_matrix import POLICIES, DIFFICULTIES, SEEDS, summarize

EXPECTED_SHA='f7bab7c20dca0f013c30f9da100d7e1105256f48183d5fe2842edb08353e8b9d'


def review(path):
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    assert sha==EXPECTED_SHA,'unexpected evidence archive'
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        d=json.loads(z.read('r6_reward_matrix.json'))
        t20=json.loads(z.read('comparison.json'))
        resume=json.loads(z.read('r6_sidecar_resume.json'))
        assert json.loads(z.read('current.json'))==json.loads(z.read('baseline.json'))
    rows=d['rows'];keys={(r['company'],r['policy'],r['difficulty'],r['seed']) for r in rows}
    assert keys==set(itertools.product(COMPANIES,POLICIES,DIFFICULTIES,SEEDS)) and len(rows)==480
    assert d['completed']==d['expected']==480 and d['status_counts']=={'match':480}
    assert all(r['status']=='match' for r in rows)
    assert d['groups']==summarize(rows)
    for r in rows:
        reward=r['reward'];grants=reward['rows'];counts=Counter(x['kind'] for x in grants)
        assert len({(x['kind'],x['entity']) for x in grants})==len(grants)
        assert counts==reward['counts']
        assert all(x['kind'] in PLUS for x in grants)
        for model,kinds in [('core',CORE),('plus',PLUS)]:
            selected=[x for x in grants if x['kind'] in kinds]
            assert reward['tickets'][model]==len(selected)
            for n in (5,10,25):assert reward['threshold_dates'][model][str(n)]==(selected[n-1]['date'] if len(selected)>=n else None)
    assert t20['total_pairs']==200 and t20['difference_count']==0 and t20['differences']==[]
    assert len(resume)==8 and {x['company'] for x in resume}==set(COMPANIES)
    assert all(x['equal_engine'] and x['equal_ledger'] and x['grants']==x['draws']+x['tickets'] for x in resume)
    def group(a):
        out=dict(runs=len(a),quarters=sum(r['quarters'] for r in a),outcomes=dict(Counter(r['outcome'] for r in a)))
        for model in ('core','plus'):
            ns=[r['reward']['tickets'][model] for r in a]
            out[model]=dict(total=sum(ns),mean=mean(ns),median=median(ns),min=min(ns),max=max(ns),per_year=4*sum(ns)/out['quarters'],reached={str(n):sum(x>=n for x in ns) for n in (5,10,25)})
        return out
    return dict(artifact_id=15296728762,run_id=46228948564,artifact_sha256=sha,source_blobs=d['source_blobs'],status_counts=d['status_counts'],t20_pairs=200,
        overall=group(rows),by_policy={k:group([r for r in rows if r['policy']==k]) for k in POLICIES},
        by_company={k:group([r for r in rows if r['company']==k]) for k in COMPANIES},
        by_difficulty={k:group([r for r in rows if r['difficulty']==k]) for k in DIFFICULTIES},
        term=group([r for r in rows if r['outcome']=='term']),resume=resume,
        competent_plus_under25=[dict(company=r['company'],difficulty=r['difficulty'],seed=r['seed'],outcome=r['outcome'],quarters=r['quarters'],tickets=r['reward']['tickets']) for r in rows if r['policy']=='competent' and r['reward']['tickets']['plus']<25],
        strata=d['groups'])


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path);ap.add_argument('--out',type=Path,default=Path('matrix_review.json'));args=ap.parse_args()
    out=review(args.archive);args.out.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8');print('PASS: 480 unique matched cases, 48 strata, all reward rows and thresholds, 8 resume cases, 200 T20 pairs')
