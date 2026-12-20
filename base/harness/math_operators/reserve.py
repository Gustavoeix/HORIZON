"""Synthesize an exact affine reserve for the induction steps supplied, not an all-graph theorem."""
from collections import Counter
from fractions import Fraction
import re

def _q(v, label):
    if type(v) is int: ans = Fraction(v)
    elif type(v) is str and len(v) <= 128 and re.fullmatch(r'-?\d+(?:/[1-9]\d*)?', v): ans = Fraction(v)
    else: raise ValueError(label + ": expected an integer or rational string (e.g. 3/2)")
    return ans

def _noneg(v, label):
    x = _q(v, label)
    if x < 0: raise ValueError(label + ": must be nonnegative")
    return x

def _vertices(v):
    if type(v) is not list or not v or any(type(x) is not str or not x for x in v) or len(set(v)) != len(v):
        raise ValueError("vertices must be distinct nonempty strings")
    return set(v)

def _edges(items, vertices):
    if type(items) is not list or not items: raise ValueError("edge lists must be nonempty")
    result=set()
    for pair in items:
        if type(pair) is not list or len(pair)!=2 or any(type(x) is not str or x not in vertices for x in pair) or pair[0]==pair[1]:
            raise ValueError("invalid simple edge")
        edge=tuple(sorted(pair))
        if edge in result: raise ValueError("duplicate undirected edge")
        result.add(edge)
    return result

def solve(data):
    if not isinstance(data, dict) or type(data.get('splits')) is not list or not data['splits']:
        raise ValueError("at least one explicit split is required")
    slope=_noneg(data.get('slope',1), 'slope')
    raw=data.get('reserve')
    if type(raw) is not dict or not raw: raise ValueError("missing reserve table")
    rv={}
    for k,v in raw.items():
        if type(k) is not str or not re.fullmatch(r'[1-9]\d*', k): raise ValueError("reserve keys must be positive decimal size strings")
        rv[int(k)]=_noneg(v,'reserve')
    lo=Fraction(0); hi=None; inequalities=[]; splits=[]; sizes=set()
    for i,s in enumerate(data['splits']):
        if type(s) is not dict: raise ValueError("invalid split")
        vs=_vertices(s.get('vertices')); edges=_edges(s.get('edges'),vs)
        if type(s.get('children')) is not list or not s['children']: raise ValueError("missing children")
        seen=set(); ns=[]; occ=Counter()
        for child in s['children']:
            ce=_edges(child,vs)
            if seen & ce: raise ValueError("children share an edge")
            seen.update(ce)
            cv={v for e in ce for v in e}; ns.append(len(cv)); occ.update(cv)
            if len(cv)>=len(vs): raise ValueError("child must have strictly fewer vertices")
        if seen != edges: raise ValueError("children do not partition parent edges")
        n=len(vs); sizes.update([n,*ns])
        if any(j not in rv for j in [n,*ns]): raise ValueError("missing reserve value for an observed size")
        c=_noneg(s.get('overhead',0),'overhead')
        # lambda * (sum r(children)-r(parent)) >= slope*(sum n_i-n) + overhead.
        a=sum((rv[j] for j in ns),Fraction(0))-rv[n]; b=slope*(sum(ns)-n)+c
        inequalities.append((f'split:{i}',a,b))
        splits.append(dict(n=n, child_sizes=ns, overhead=str(c), overlap_mass=sum(x-1 for x in occ.values()),
                           omitted_isolates=n-len(occ), repeated_vertices={v:cnt for v,cnt in sorted(occ.items()) if cnt>1},
                           coefficient_multiplier=str(a), required_payment=str(b)))
    for j in sorted(sizes): inequalities.append((f'nonnegative-budget:{j}', -rv[j], -slope*j))
    impossible=[]
    for label,a,b in inequalities:
        if a>0: lo=max(lo,b/a)
        elif a<0: hi=b/a if hi is None else min(hi,b/a)
        elif b>0: impossible.append(label)
    interval_empty=bool(impossible or hi is not None and lo>hi)
    c=_noneg(data['coefficient'],'coefficient') if 'coefficient' in data else lo
    failures=[label for label,a,b in inequalities if a*c < b]
    good=not interval_empty and not failures
    out=dict(status='feasible' if good else 'infeasible',scope='finite_supplied_splits',
             proof_credit=False, launches=False, interval=dict(lower=str(lo),upper=None if hi is None else str(hi),empty=interval_empty),
             splits=splits,zero_multiplier_obstructions=impossible, 
             bound_constraints=[dict(label=k,multiplier=str(a),minimum=str(b)) for k,a,b in inequalities],
             obligations=['Establish the base cases and child cost bounds for the chosen potential.',
                          'Justify the reconstruction overhead for the target cost and every allowed split.',
                          'Prove such a strict split exists for every nonbase graph in the intended class.'])
    if good:
        out['coefficient']=str(c)
        for row in splits:
            ns=row['child_sizes']; n=row['n']; parent=slope*n-c*rv[n]
            children=sum((slope*j-c*rv[j] for j in ns),Fraction(0))
            row.update(parent_budget=str(parent),children_budget=str(children),
                       slack=str(parent-children-Fraction(row['overhead'])))
    else: out.update(tried_coefficient=str(c),violated_constraints=failures)
    return out
