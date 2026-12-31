"""Search for a cancellation of all unknown translation-invariant moments.

Only the proposer optionally uses a numerical optimizer. The receipt is a
positive integer combination of elementary inequalities. Its checker rebuilds
the linear forms from the input and eliminates every auxiliary symbol exactly.
"""
from collections import Counter
from fractions import Fraction
from math import lcm
from .logic import need


def _rows(shapes, radius):
    # Index 0 denotes hole density p, -1 the constant, j>0 the mean h_i h_{i+j}.
    for j in range(1,radius+1):
        yield [-1,j,0], {j:1}
        yield [-1,j,1], {0:1,j:-1}
    for k,e in enumerate(shapes):
        for shift in range(-radius,radius-max(e)+1):
            row = Counter(abs(x+shift) for x in e)
            row[0] -= 1
            yield [k,shift,0], row
            other = {j:-v for j,v in row.items()}
            other[0] += len(e)
            other[-1] = -1
            yield [k,shift,1], other


def bound(shapes, proof):
    need(type(proof) is list and proof)
    terms = Counter()
    for term in proof:
        need(type(term) is list and len(term) == 4 and all(type(x) is int for x in term))
        k,t,side,w = term
        need(w > 0 and side in (0,1) and abs(t) <= 65536)
        if k == -1:
            need(t > 0)
            terms[t] += w if not side else -w
            terms[0] += w*side
        else:
            need(0 <= k < len(shapes))
            # h_0 (sum h_{t+j}-1) >= 0 or (1-h_0) times the same slack.
            coeff = -w if side else w
            for j in shapes[k]:
                terms[abs(t+j)] += coeff
            terms[0] += -coeff + side*w*len(shapes[k])
            terms[-1] -= side*w
    a, b = terms.pop(0,0), terms.pop(-1,0)
    need(a > 0 and -a <= b < 0 and not any(terms.values()),'uncancelled moment')
    return 1 + Fraction(b,a)


def _proposal(rows,radius):
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    i,j,v = zip(*((i,j,-v) for i,(_,row) in enumerate(rows) for j,v in row.items() if j>=0))
    a = coo_matrix((v,(i,j)),shape=(len(rows),radius+1)).tocsr()
    opt = linprog([1]+[0]*radius,a,[r.get(-1,0) for _,r in rows],bounds=(None,None),
                  method='highs-ds',options={'presolve':True})
    if not opt.success:
        return
    weights = [(key,Fraction(float(-x)).limit_denominator(100000))
               for (key,_),x in zip(rows,opt.ineqlin.marginals) if x < -1e-9]
    scale = lcm(*(w.denominator for _,w in weights))
    if scale.bit_length() <= 1024:
        return [key+[int(w*scale)] for key,w in weights if w]


def experiment(s, k, shapes):
    from .windows import _match
    radius = max(map(max,shapes))
    if not radius:
        return
    while radius <= 65536:
        rows = []
        for key,row in _rows(shapes,radius):
            yield
            rows.append((key,row))
        try:
            proof = _proposal(rows,radius)
        except (ImportError, RuntimeError, OSError):
            s.barrier('optional scipy optimizer unavailable')
            return
        if proof:
            try:
                cap = bound(shapes,proof)
            except ValueError:
                s.blocked['inexact_dual'] += 1
            else:
                if cap < s.upper:
                    s.upper = cap
                    s.hints['upper_proof'] = dict(cancellation=proof)
                    s.evidence('excluded_fraction',1-cap,'all pair correlations eliminated')
                    result = _match(s,k)
                    if result:
                        return result
                else:
                    s.blocked['non_improving'] += 1
        radius *= 2
