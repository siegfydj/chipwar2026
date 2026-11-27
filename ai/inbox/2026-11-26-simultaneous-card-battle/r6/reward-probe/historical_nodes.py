"""Replay a verified T20 artifact; infer only new-node reward counts, not total earned tickets."""
import argparse
import hashlib
import json
import statistics as st
import zipfile
from pathlib import Path

ARTIFACT_SHA256 = '7766a14c73ab9097a344b32187e722c05a489c35013aa9dde93fbff16d6fdc66'
BASE_REF = '0244cc57df43d7c311fda0242f8292a163f0d491'
NODES = '2um 1.5um 1um 0.8um 0.5um 0.35um 0.25um 0.18um 0.13um 90nm 65nm 40nm 28nm 16nm 10nm 7nm 5nm 3nm 2nm'.split()
STARTS = {'tsmc': (1987, 0), 'umc': (1990, 2), 'chartered': (1987, 0),
          'samsung': (2005, 10), 'globalfoundries': (2009, 11), 'smic': (2000, 7),
          'intel_foundry': (2021, 16), 'startup': (1987, 0)}
SOURCES = {'chipwar/data/tech_nodes.json': 'fa41da16fe7c6fcb6a0a4201bd7e0d3299521466',
           'chipwar/data/tech_tree.json': '71a373411433d1a4016d408033d422c3e093e91c',
           'chipwar/data/companies.json': 'd00702845f32e88a845d7cff7146e0df6e01e55a',
           'chipwar/engine.py': '4f9e7bcbe6d2dfa3781000b769c753a93053fd43',
           'tools/t20_compare.py': '45ababa09802de480510633f97dd4f98b16e1eea'}


def analyze(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARTIFACT_SHA256:
        raise ValueError('unexpected artifact SHA256')
    with zipfile.ZipFile(path) as z:
        comparison = json.loads(z.read('comparison.json'))
        baseline = json.loads(z.read('baseline.json'))
        current = json.loads(z.read('current.json'))
    assert comparison['base_ref'] == BASE_REF and comparison['seeds'] == list(range(1, 51))
    assert comparison['total_pairs'] == 200 and comparison['difference_count'] == 0
    assert baseline == current and set(baseline) == set(comparison['companies'])
    rows, groups = [], []
    for company in comparison['companies']:
        start, rank = STARTS[company]
        group = []
        assert len(baseline[company]) == 50
        for seed, run in zip(comparison['seeds'], baseline[company]):
            count = NODES.index(run['node']) - rank
            y, q = run['year'].split(' Q')
            quarters = (int(y) - start) * 4 + int(q)
            assert 0 <= count <= len(NODES) - rank - 1 and quarters > 0
            assert count < 25  # true for this node chain; no UR hard pity reached by node-only draws
            group.append(dict(company=company, seed=seed, final_node=run['node'], end=run['year'],
                              outcome=run['outcome'], quarters=quarters, new_nodes=count,
                              probability_UR=1 - .95**count))
        rows.extend(group)
        n = [x['new_nodes'] for x in group]
        survivors = [x['new_nodes'] for x in group if x['outcome'] == 'term']
        groups.append(dict(company=company, runs=len(group), term=len(survivors), mean=st.mean(n),
                           median=st.median(n), min=min(n), max=max(n), term_median=st.median(survivors),
                           mean_per_active_year=4 * sum(n) / sum(x['quarters'] for x in group),
                           mean_probability_UR=st.mean(x['probability_UR'] for x in group)))
    return {'scope': 'Derived node-only counts; not actual draw or reward telemetry. T20 competent/normal/FX off/history none.',
            'artifact_id': 15129412528, 'workflow_run_id': 45841894905, 'artifact_sha256': ARTIFACT_SHA256,
            'base_ref': BASE_REF, 'source_blobs': SOURCES, 'node_chain': NODES,
            'companies': {k: dict(start_year=y, start_node=NODES[i], max_new_nodes=len(NODES)-1-i)
                          for k, (y, i) in STARTS.items()}, 'groups': groups, 'rows': rows}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('artifact', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    report = analyze(a.artifact)
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report['groups'], indent=2))
