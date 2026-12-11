"""Replay prior real engine reward rows in the isolated collection sidecar.
All four mapped capabilities are enabled at replay start, solely to exercise the
wallet; these are not observed live draws and do not measure campaign card access.
"""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from collection_bridge import Wallet, CAPS
from resumable_probe import Ledger

EXPECTED = '475eb5ef68a5aba30fb69667f838939edfe045fe1c5a4c0cbea2f9d1a634cb0f'


def replay(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError('unexpected prior CI artifact')
    with zipfile.ZipFile(path) as z:
        source=json.loads(z.read('r6_reward_probe.json'))
    assert source['pairs']==8 and source['differences']==0
    result=[]
    for row in source['rows']:
        for model in ('core','plus'):
            w=Wallet(row['seed'],model); ledger=Ledger()
            for v in row['reward']['rows']:
                ledger.grant(v['kind'],v['entity'],v['t'],v['date'],**v['evidence'])
            w.sync(ledger,sorted(CAPS));w.sync(ledger,sorted(CAPS))
            assert w.state['tickets']==row['reward']['tickets'][model]
            draws=w.state['tickets']
            for i in range(draws):
                w.apply({'op':'draw'})
                if i==draws//2:
                    saved=w.export();w=Wallet.restore(saved);assert w.export()==saved
            assert w.state['tickets']==0 and w.state['draws']==draws
            assert Wallet.restore(w.export()).export()==w.export()
            result.append(dict(company=row['company'],model=model,tickets=draws,draws=w.state['draws'],
                unique=len(w.state['owned']),points=w.state['points'],
                wallet_sha256=hashlib.sha256(json.dumps(w.export(),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()))
    return dict(scope='real CI reward ledger rows, offline wallet replay, all four mapped caps enabled for replay only; not observed campaign draws',
                source_artifact=15162595490,rows=result)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('artifact',type=Path);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); result=replay(a.artifact)
    a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('PASS',len(result['rows']),'replays',sum(r['draws'] for r in result['rows']),'draws')
