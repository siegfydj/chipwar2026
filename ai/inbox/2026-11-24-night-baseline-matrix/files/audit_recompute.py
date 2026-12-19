import csv, re, sys, math, statistics, collections
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+os.sep
rows=list(csv.DictReader(open(D+'files/matrix.csv',encoding='utf-8',newline='')))
print('rows',len(rows),'cols',list(rows[0].keys()))
print('variants',collections.Counter(r['variant'] for r in rows))
print('outcomes',collections.Counter(r['outcome'] for r in rows))
keys=collections.Counter((r['company'],r['offset'],r['policy']) for r in rows)
print('groups',len(keys),'n set',set(keys.values()))
uniq=collections.Counter((r['company'],r['offset'],r['policy'],r['seed']) for r in rows)
print('dup keys',sum(1 for v in uniq.values() if v>1))
seeds=collections.defaultdict(set)
for r in rows: seeds[(r['company'],r['offset'],r['policy'])].add(int(r['seed']))
print('seed sets all 1-200',all(s==set(range(1,201)) for s in seeds.values()))
print('blank fields',{k:sum(1 for r in rows if r[k]=='') for k in rows[0]})
z=1.9599639845
def wilson(k,n):
    p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0,c-h),min(1,c+h)
f={}
N={}
for r in rows:
    g=(r['company'],r['offset'],r['policy']); N[g]=N.get(g,0)+1
    f[g]=f.get(g,0)+(r['outcome']!='term')
# parse report
rep=open(D+'report_completed.md',encoding='utf-8').read().split('\n')
mism=[]
cnt=0
for l in rep:
    m=re.match(r'\| (\w+) \| (\w+) \| (competent|spam) \| (\d+)/(\d+) \| ([\d.]+)% \| \[([\d.]+)%, ([\d.]+)%\] \|',l)
    if m:
        cnt+=1
        c,o,p,k,n,rate,lo,hi=m.groups();g=(c,o,p)
        L,H=wilson(f[g],N[g])
        exp=(f[g],N[g],f'{100*f[g]/N[g]:.2f}',f'{100*L:.2f}',f'{100*H:.2f}')
        got=(int(k),int(n),rate,lo,hi)
        if exp!=got: mism.append(('A',g,exp,got))
print('A rows parsed',cnt)
cnt=0
for l in rep:
    m=re.match(r'\| (\w+) \| (small|mid|big) \| (\d+)/200 \| (\d+)/200 \| ([+-][\d.]+) \|',l)
    if m:
        cnt+=1
        c,o,kx,k0,d=m.groups()
        dd=100*(f[(c,o,'competent')]-f[(c,'none','competent')])/200
        if (int(kx),int(k0),f'{dd:+.2f}')!=(f[(c,o,'competent')],f[(c,'none','competent')],d): mism.append(('B',c,o,kx,k0,d,dd))
print('B rows parsed',cnt)
# C
def d(c): return 100*(f[(c,'mid','competent')]-f[(c,'none','competent')])/200
for l in rep:
    if '| tsmc，competent，mid 失敗率' in l: print('C tsmc',100*f[('tsmc','mid','competent')]/200, l[-4:])
    m=re.match(r'\| (\w+)，competent，mid−none.*\| (是|否) \|',l)
    if m:
        c=m.group(1); ok=abs(d(c))<=10
        if ok!=(m.group(2)=='是'): mism.append(('C',c,d(c),m.group(2)))
        print('C',c,f'{d(c):+.2f}',m.group(2),'ok' if ok==(m.group(2)=='是') else 'MISMATCH')
cs=0
for l in rep:
    m=re.match(r'\| (\w+)，spam，(\w+) 仍有失敗.*\| (是|否) \|',l)
    if m:
        cs+=1
        ok=f[(m.group(1),m.group(2),'spam')]>0
        if ok!=(m.group(3)=='是'): mism.append(('Cspam',m.groups()))
print('C spam rows',cs)
# D
def q(v):
    return statistics.quantiles(v,n=4,method='inclusive')
def fmt(x): return f'{x:.2f}' if x!=int(x) or True else x
dcnt=0
for l in rep:
    m=re.match(r'\| (全部 8 家合併|\w+) \| (none|small|mid|big) \| (\d+) \| (.*) \|$',l)
    if not m or not re.match(r'\d+$',m.group(3)) or '失敗局數' in l: continue
    sc,o,fn,rest=m.groups()
    if sc.startswith('全部'):
        sel=[r for r in rows if r['policy']=='competent' and r['offset']==o and r['outcome']!='term']
    else:
        sel=[r for r in rows if r['policy']=='competent' and r['offset']==o and r['company']==sc and r['outcome']!='term']
    dcnt+=1
    ys=[int(re.search(r'(\d{4})',r['year']).group(1)) for r in sel]
    oc=collections.Counter(r['outcome'] for r in sel)
    if len(sel)!=int(fn): mism.append(('D count',sc,o,len(sel),fn)); continue
    if sel:
        q1,_,q3=q(ys)
        exp=[str(min(ys)),f'{q1:.2f}',(f'{statistics.median(ys):.2f}' if False else None),f'{q3:.2f}',str(max(ys))]
        med=statistics.median(ys)
        parts=[p.strip() for p in rest.split('|')]
        gotmed=parts[2]
        medok = (float(gotmed)==med)
        if parts[0]!=str(min(ys)) or parts[1]!=f'{q1:.2f}' or not medok or parts[3]!=f'{q3:.2f}' or parts[4]!=str(max(ys)): mism.append(('D stats',sc,o,parts[:5],(min(ys),q1,med,q3,max(ys))))
        for i,t in enumerate(['bankruptcy','delisting','acquisition']):
            e=f'{oc[t]}/{len(sel)} ({100*oc[t]/len(sel):.2f}%)'
            if parts[5+i]!=e: mism.append(('D type',sc,o,t,parts[5+i],e))
print('D rows parsed',dcnt)
# year format sample
print('year samples',collections.Counter(r['year'][:4] for r in rows).most_common(3), rows[0]['year'])
# fact lines
comp=[r for r in rows if r['policy']=='competent']; sp=[r for r in rows if r['policy']=='spam']
print('comp fail',sum(r['outcome']!='term' for r in comp),len(comp),'spam',sum(r['outcome']!='term' for r in sp),len(sp))
print('outcomes',collections.Counter(r['outcome'] for r in rows))
print('big fails',{o:sum(r['outcome']!='term' for r in comp if r['offset']==o) for o in ['none','small','mid','big']})
print('MISMATCHES',len(mism))
for m in mism: print(m)
# repro
rr=list(csv.DictReader(open(D+'files/repro_check.csv',encoding='utf-8',newline='')))
print('repro rows',len(rr))
idx={(r['variant'],r['company'],r['offset'],r['policy'],r['seed']):r for r in rows}
bad=0
for r in rr:
    o=idx[(r['variant'],r['company'],r['offset'],r['policy'],r['seed'])]
    if o!=r: bad+=1;print('DIFF',r,o)
print('repro diffs',bad)
