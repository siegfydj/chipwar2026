"""480 paired actual-engine reward measurements; retain incomplete/error rows."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import Counter
from pathlib import Path
import itertools
import json
import os
import statistics
import traceback

import pytest
from reward_probe import COMPANIES, repo_root, run_game, source_blobs

POLICIES = ('competent', 'spam')
DIFFICULTIES = ('easy', 'normal', 'hard')
SEEDS = tuple(range(1, 11))


def pair(args):
    root, company, policy, difficulty, seed = args
    key = dict(company=company, policy=policy, difficulty=difficulty, seed=seed)
    try:
        a = run_game(root, company, seed, policy, difficulty, False)
        b = run_game(root, company, seed, policy, difficulty, True)
        if a != {k: v for k, v in b.items() if k != 'reward'}:
            return dict(**key, status='difference', plain=a, observed=b)
        return dict(**b, status='match')
    except Exception:
        return dict(**key, status='error', traceback=traceback.format_exc()[-8000:])


def summarize(rows):
    groups = []
    for key in itertools.product(COMPANIES, POLICIES, DIFFICULTIES):
        group = [r for r in rows if (r['company'],r['policy'],r['difficulty']) == key]
        matched = [r for r in group if r['status'] == 'match']
        out = dict(zip(('company','policy','difficulty'),key), expected=len(SEEDS),
                   observed=len(group), matches=len(matched), errors=Counter(r['status'] for r in group),
                   outcomes=Counter(r['outcome'] for r in matched))
        for model in ('core','plus'):
            counts = [r['reward']['tickets'][model] for r in matched]
            quarters = sum(r['quarters'] for r in matched)
            out[model] = dict(mean=statistics.mean(counts) if counts else None,
                              median=statistics.median(counts) if counts else None,
                              min=min(counts,default=None), max=max(counts,default=None),
                              total=sum(counts), quarters=quarters,
                              reached={str(n):sum(x>=n for x in counts) for n in (5,10,25)},
                              per_year=4*sum(counts)/quarters if quarters else None)
        groups.append(out)
    return groups


def run_matrix(root, target, jobs=4):
    tasks = [(root,*key) for key in itertools.product(COMPANIES,POLICIES,DIFFICULTIES,SEEDS)]
    rows=[]
    target.parent.mkdir(parents=True,exist_ok=True)
    blobs=source_blobs(root)
    def checkpoint():
        ordered=sorted(rows,key=lambda r:(r['company'],r['policy'],r['difficulty'],r['seed']))
        result=dict(scope='read-only paired actual-engine telemetry, offset none',source_blobs=blobs,
                    expected=len(tasks), completed=len(rows), status_counts=Counter(r['status'] for r in rows),
                    groups=summarize(ordered), rows=ordered)
        temp=target.with_suffix('.tmp')
        temp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        temp.replace(target)
        return result
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        fs=[pool.submit(pair,x) for x in tasks]
        for f in as_completed(fs):
            rows.append(f.result())
            if len(rows)%24==0:
                checkpoint()
    return checkpoint()


def test_matrix_summary_keeps_failures():
    fake=dict(company='tsmc',policy='competent',difficulty='normal',seed=1,status='match',
              outcome='bankruptcy',quarters=4,reward={'tickets':{'core':1,'plus':2}})
    groups=summarize([fake,dict(fake,seed=2,status='error')])
    row=next(g for g in groups if g['company']=='tsmc' and g['policy']=='competent' and g['difficulty']=='normal')
    assert row['observed']==2 and row['matches']==1 and row['outcomes']=={'bankruptcy':1}
    assert row['core']['mean']==1 and row['plus']['reached']=={'5':0,'10':0,'25':0}
    assert sum(g['expected'] for g in groups)==480


@pytest.mark.skipif(os.getenv('GITHUB_ACTIONS')!='true' and os.getenv('R6_RUN_MATRIX')!='1',reason='explicit full campaign run')
def test_actual_engine_reward_matrix():
    root=repo_root()
    result=run_matrix(root,root/'t20_artifacts'/'r6_reward_matrix.json',min(4,os.cpu_count() or 1))
    assert result['completed']==result['expected']==480
    assert result['status_counts']=={'match':480},result['status_counts']
    assert all(r['reward']['tickets']['plus']>=r['reward']['tickets']['core'] for r in result['rows'])


if __name__=='__main__':
    root=repo_root()
    result=run_matrix(root,root/'t20_artifacts'/'r6_reward_matrix.json',min(4,os.cpu_count() or 1))
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
    raise SystemExit(0 if result['status_counts']=={'match':480} else 1)
