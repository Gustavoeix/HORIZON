"""Replay the recorded primary decisions. No discovery procedure is called."""
from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

from benchmarks.research_lock import BASE, PRIMARY, LOW, systems, challenge
from frontier.forge import engine
from frontier.forge.inquiry54 import replay
from frontier.forge.strategy import semantic_key

HERE = Path(__file__).resolve().parent


def require(flag, case):
    if not flag:
        raise ValueError(f'failed audit of {case}')


def brute(a, order, subset=None):
    """Literal enumeration in a cyclic group, with no convolution or split."""
    counts = Counter()
    for x in product(range(order),repeat=len(a[0])):
        if all(sum(v*t for v,t in zip(row,x))%order == 0 for row in a):
            counts[frozenset(x)] += 1
    den = sum(counts.values())
    if subset is not None:
        return sum(n for key,n in counts.items() if key<=set(subset)),den
    for flags in product([0,1],repeat=order):
        inside = sum(n for key,n in counts.items() if all(flags[t] for t in key))
        require(inside*order**len(a[0]) >= den*sum(flags)**len(a[0]),(a,flags))
    return 2**order


def audit():
    data = json.loads((HERE/'research_results.json').read_text())
    locked = json.loads((HERE/'research_results.inputs.json').read_text())
    seed = int(data['tree'][:16],16)
    require(locked.items() <= data.items() and data['baseline']==BASE and str(seed)==data['seed'],'lock')
    require(dict(systems()) | dict(challenge(seed)) == data['cases'],'inputs')
    old,new = (data['runs'][k] for k in ('baseline','full'))
    require(set(old)==set(new)==set(data['cases']),'paired questions')
    count = Counter()
    seen = {}
    for key,p in data['cases'].items():
        q = semantic_key(p,{})
        require(new[key]['semantic_key']==q,key)
        seen.setdefault(q,[]).append(key)
        for label,rows in [('baseline',old),('full',new)]:
            row = rows[key]
            if not row['certificate']:
                require(not row['verdict'],key)
                continue
            v = engine.verify(p,row['certificate'])
            require(v['accepted'] and v['polarity']==row['verdict'] and
                    v.get('density')==row.get('density'),key)
            count[label+'_replayed'] += 1
            if label=='full' and p['kind']=='additive_density':
                if v['polarity']=='refutation':
                    w = v['counterexample']
                    n,total = brute(p['equations'],w['order'],w['subset'])
                    require((n,total)==(w['favorable'],w['total']) and
                            Fraction(n,total)<Fraction(len(w['subset']),w['order'])**len(p['equations'][0]),key)
                    count['explicit_cyclic_violations'] += 1
                else:
                    for m in (2,3,4):
                        count['finite_additive_controls'] += brute(p['equations'],m)
        claims = set()
        for name,run in data['runs'].items():
            r = run[key]
            require(0<=r['work']<=(LOW if '_low' in name else PRIMARY),key)
            if r['verdict']:
                claims.add((r['verdict'],r.get('density')))
            if name.endswith('_repeat'):
                original = data['runs'][name[:-7]][key]
                require(all(original.get(f)==r.get(f) for f in ('verdict','work','density')),key)
        require(len(claims)<=1,key)
    for name,run in data['runs'].items():
        for subset in ('development','prospective'):
            rows = [run[k] for k in data[subset]]
            closed = [r for r in rows if r['verdict']]
            require(data['summary'][name][subset] == dict(closed=len(closed),
                proof=sum(r['verdict']=='proof' for r in closed),
                work=sum(r['work'] for r in rows),ns=sum(r['ns'] for r in rows),
                within_250ms=sum(r['ns']<=250000000 for r in closed)),name)
    spec = json.loads((HERE.parent/'examples/inquiry54_erdos60.json').read_text())['spec']
    for mode,r in data['pilot'].items():
        require(r['text_status']=='open' and replay(spec,r['checkpoint'])['accepted'],mode)
    case = data['controls']['transfer']
    require(engine.verify(case['problem'],case['results']['supplied']['certificate'])['accepted'],'transport')
    return dict(count,unique=len(seen),aliases=[g for g in seen.values() if len(g)>1],
                gains=[k for k in new if new[k]['verdict'] and not old[k]['verdict']],
                losses=[k for k in old if old[k]['verdict'] and not new[k]['verdict']])


if __name__ == '__main__':
    print(json.dumps(audit(),indent=2))
