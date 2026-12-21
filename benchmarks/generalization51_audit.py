"""Independent, locked public-interface controls (no fitting, no host calls)."""
import argparse
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'benchmarks/generalization51_audit_lock.json'
SHA = 'e5562b646b93d8af730f26a69ed84f8d7387bff49607c6e76d238de6a546f582'


def dataset():
    raw = LOCK.read_bytes()
    if sha256(raw).hexdigest() != SHA:
        raise ValueError('locked controls changed')
    return json.loads(raw)


def launch(repo, cmd, p):
    start = perf_counter_ns()
    proc = subprocess.run([sys.executable, '-B', '-m', 'frontier.harness', 'FRONTIER '+cmd, '-'],
                          input=json.dumps(p), text=True, capture_output=True,
                          timeout=40, cwd=repo)
    elapsed = perf_counter_ns() - start
    if proc.returncode:
        raise ValueError(f'{cmd}: command returned {proc.returncode}: {proc.stderr[-460:]}')
    return json.loads(proc.stdout), elapsed


def solve(repo, p, b):
    return launch(repo, 'RESEARCH', dict(forge=p, budget=b, evaluation=True))


def replay(repo, p, c):
    return launch(repo, 'VERIFY', dict(forge=p,certificate=c))[0].get('accepted') is True


def evaluate(polynomial, point):
    return sum(F(a) * point[0]**i * point[1]**j for a,(i,j) in polynomial)


def universal_grid(packet, poly):
    # No basis/kernel/pullback implementation imported. Degree on either axis
    # <= d * largest map degree; interpolation twice gives the identity on Q².
    degree = packet['degree']
    assert all(i+j <= degree for _,(i,j) in poly)
    max_map_degree = max(i+j for m in packet['maps'].values() for c in m for _,(i,j) in c)
    grid = range(degree*max(1,max_map_degree)+1)
    hit = 0
    for point in product(grid,repeat=2):
        val = evaluate(poly,point)
        for m in packet['maps'].values():
            image = [evaluate(q,point) for q in m]
            if evaluate(poly,image) != val: return False, hit
            hit += 1
    ends = packet['separate']
    return evaluate(poly,ends['initial']) != evaluate(poly,ends['target']), hit


def polynomial_case(repo,r,b):
    p = r['packet']
    result,_ = solve(repo,p,b)
    cert = result['certificate']; inner = cert['receipt']
    assert result['status']=='verified' and inner['claim']=='unreachable'
    checks = [universal_grid(p,poly) for poly in inner['invariants']]
    assert checks and all(v for v,_ in checks)
    assert replay(repo,p,cert)
    altered = deepcopy(p)
    q = p['separate']['initial']
    altered['separate']['target'] = [int(evaluate(c,q)) for c in p['maps']['up']]
    assert not replay(repo,altered,cert)
    bad = deepcopy(cert); bad['receipt']['invariants'] = [[[1,[1,0]]]]
    assert not replay(repo,p,bad)
    outcomes = []
    linear = deepcopy(p); linear['degree'] = 1
    for data, fuel in [(altered,b),(linear,b),(p,1)]:
        o,_ = solve(repo,data,fuel)
        assert o.get('status')=='open' and o.get('certificate') is None
        outcomes.append(o['status'])
    return dict(name=r['name'],status=result['status'],work=result['work'],
                interpolation_identities_checked=sum(n for _,n in checks),replay=True,
                rejected=['replaced invariant by u','changed endpoints'],
                negative_statuses=outcomes)


def transition(a,s,inputs):
    op = a['operations'][s]
    assert op['arity'] == len(inputs)
    idx=0
    for i in inputs: idx=idx*a['states']+i
    return op['table'][idx]


def pairs_oracle(a,b):
    # Enumerate all *pairs* denoted by ground terms until closure. At most m*n.
    known=set(); heights=[]
    while True:
        fresh=set()
        for s,op in a['operations'].items():
            for leaves in product(known,repeat=op['arity']):
                x=transition(a,s,[pair[0] for pair in leaves])
                y=transition(b,s,[pair[1] for pair in leaves])
                fresh.add((x,y))
        if fresh <= known: break
        known |= fresh; heights.append(len(known))
    agree = all(a['observe'][x]==b['observe'][y] for x,y in known)
    return agree, heights


def minimum_lower_bound(a):
    # The four terms empty,edge(empty),edge²(empty),edge³(empty) are
    # pairwise separated by one-hole contexts edge^j(-), 0<=j<=3.
    step=lambda x:transition(a,'edge',[x])
    x=transition(a,'empty',[]); signatures=[]
    for _ in range(4):
        v=x; trace=[]
        for j in range(4):
            trace.append(a['observe'][v]); v=step(v)
        signatures.append(tuple(trace)); x=step(x)
    return len(set(signatures))


def exact_term_case(repo,r,b):
    p=r['packet']; out,_=solve(repo,p,b); cert=out['certificate']; raw=cert['receipt']
    assert cert and replay(repo,p,cert)
    if p['kind']=='finite_term_synthesis':
        a=p['algebra']; expected=r['minimal']; assert minimum_lower_bound(a)==expected
        # Explicit upper bound: canonical four-state thresholded count reducer.
        operations={'empty':{'arity':0,'table':[0]},'leaf':{'arity':0,'table':[1]},
                    'edge':{'arity':1,'table':[1,2,3,3]},
                    'join':{'arity':2,'table':[min(x+y,3) for x,y in product(range(4),repeat=2)]}}
        other=dict(states=4,observe=['under']*3+['enough'],operations=operations)
        agree, heights=pairs_oracle(a,other); assert agree
        assert out['status']=='verified'
        assert raw['program']['states']==4 and pairs_oracle(a,raw['program'])[0]
        bad=deepcopy(cert); bad['receipt']['program']['observe'][0]+='X'
        mutated=deepcopy(p); mutated['algebra']['observe'][transition(a,'leaf',[])]='enough'
    else:
        a=p['left']; other=p['right']; agree,heights=pairs_oracle(a,other)
        expected='verified' if agree else 'refuted'
        assert out['status']==r['expected']==expected
        bad=deepcopy(cert)
        if agree:
            bad['receipt']['pairs'].pop()
        else:
            bad['receipt']['root']=0  # empty has identical labels in both models.
            def counterterm(algebra):
                values=[]
                for sym,children in raw['nodes']:
                    values.append(transition(algebra,sym,[values[i] for i in children]))
                return algebra['observe'][values[raw['root']]]
            assert counterterm(a)!=counterterm(other)
            def obs(algebra):
                leaf=transition(algebra,'leaf',[]);root=transition(algebra,'join',[leaf,leaf])
                return algebra['observe'][root]
            assert obs(a)!=obs(other)
        mutated=deepcopy(p); mutated['right']['observe'][transition(other,'leaf',[])]='enough'
    assert not replay(repo,mutated,cert)
    assert not replay(repo,p,dict(cert,receipt={})) and not replay(repo,p,bad)
    zero,_=solve(repo,p,1); assert zero['status']=='open' and not zero.get('certificate')
    return dict(name=r['name'],status=out['status'],work=out['work'],replay=True,
                denotable_pairs_at_successive_saturation_steps=heights,agrees_with_oracle=True,
                rejected=['incomplete receipt','altered output observation','altered mathematical witness'],one_unit='open')


def matched(root, baseline):
    # Existing expensive action_recurrence benchmark; paired fresh processes,
    # identical problem; includes setup in wall time. Not causal host comparison.
    fingerprints={
        'frontier/forge_runtime.py':'1e50102807d023d0782a983c78cf4947a768d3cda4bcd7ebf9a72d813c54eb61',
        'frontier/forge/invent52.py':'084b9aaaddc3f12131d97b8e4bc22a77a13a0200f60d8f0ee17b1dbfacc85a00',
        'frontier/forge/explore_routes.py':'02a8352a57a48d78155edda04b2c7908bb7db029b7231c3b058aa28bfed3c7d6',
    }
    if any(sha256((baseline/path).read_bytes()).hexdigest()!=expected for path,expected in fingerprints.items()):
        raise ValueError('control source does not match the pinned baseline')
    def independent_words(program):
        matrices={k:[[F(c) for c in row] for row in M] for k,M in program['actions'].items()}
        obs=list(map(F,program['observe'])); y=list(map(F,program['initial']))
        current=[((1,0),y)];count=0
        for _ in range(9):
            next_level=[]
            for (u,v),y in current:
                assert sum(a*b for a,b in zip(obs,y))==u
                count+=1
                for op,x in [('a',(u+v,v)),('b',(u,u+v))]:
                    next_level.append((x,[sum(a*b for a,b in zip(row,y)) for row in matrices[op]]))
            current=next_level
        return count
    d=10
    def make(top,k):
        A=[[0]*d for _ in range(d)]
        A[0][:2],A[1][:2]=top
        for j in range(2,d): A[j][j]=A[j][j-1]=1
        A[2][0]=k; return A
    x=[1]+[0]*9
    p={'kind':'action_recurrence','actions':{'a':make([[1,1],[0,1]],1),'b':make([[1,0],[1,1]],2)},'seed':x,'observation':x}
    stats={k:{'wall_ns':[],'logical_work':[]} for k in ('candidate','baseline')}
    for i in range(4):
        order=[('candidate',root),('baseline',baseline)]
        for label,repo in (order[::-1] if i%2 else order):
            out,ns=solve(repo,p,100000)
            assert out['status']=='verified' and out['minimal_dimension']==2 and replay(repo,p,out['certificate'])
            assert independent_words(out['program'])==511
            stats[label]['wall_ns'].append(ns);stats[label]['logical_work'].append(out['work'])
    for v in stats.values():v['median_wall_ns']=int(median(v['wall_ns']))
    return dict(problem='existing exact 10-dimensional two-letter benchmark, minimal dimension 2',
                accepted_each=True,word_checks_per_program=511,repeats=4,results=stats,
                limits='Local fresh CLI timing includes startup and worker dispatch; no tokens or host calls.')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--baseline',type=Path,required=True)
    ap.add_argument('--output',type=Path)
    a=ap.parse_args(); data=dataset(); b=data['budget']
    rows=[polynomial_case(ROOT,r,b) for r in data['invariants']]
    rows.extend(exact_term_case(ROOT,r,b) for r in data['finite_terms'])
    output=dict(lock_sha=SHA,source=data['baseline'],rows=rows,matched_legacy=matched(ROOT,a.baseline.resolve()),
        host_tokens=None,host_runs=0,scope='Feature-aware controls, independently specified before evaluating; not a blind broad benchmark or a calibrated 8/10 score.')
    text=json.dumps(output,indent=2)+'\n'
    if a.output: a.output.write_text(text)
    else: print(text,end='')


if __name__=='__main__': main()
