"""Compile word avoidance and packing into one extremal set problem.

Construct a cyclic quotient from below. From above, generate finite
obstructions on sparse, possibly very wide windows. Only literal translate
inequalities and the repeated word cross the verification boundary.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, count
from math import gcd, ceil
from . import density, infinite, correlations
from .logic import need


def _shapes(p):
    if p['kind'] == density.KIND:
        density.patterns(p)
        return 0, sorted(set(map(tuple,p['shapes'])))
    alphabet, patterns = infinite.parse(p)
    sets = {c:set() for c in alphabet}
    for pat in patterns:
        tokens = set(pat)-{'?'}
        if len(tokens) != 1 or '?' in (pat[0],pat[-1]):
            return len(alphabet), []
        sets[tokens.pop()].add(tuple(i for i,c in enumerate(pat) if c != '?'))
    common = set.intersection(*sets.values())
    return len(alphabet), sorted(common) if all(x == common for x in sets.values()) else []


def _edges(shapes, window):
    live = set(window)
    for i in window:
        for shape in shapes:
            if i+shape[-1] in live and all(i+j in live for j in shape):
                yield tuple(i+j for j in shape)


def _holes(edges):
    # Any transversal of h points must cover all edges. Count possible
    # incidences even when points cover some of the same edges.
    needed = len(edges)
    if not needed:
        return 0
    loads = Counter(x for e in edges for x in e)
    for h,degree in enumerate(sorted(loads.values(),reverse=True),1):
        needed -= degree
        if needed <= 0:
            return h


def _branch(edges, h):
    """Try to exclude a transversal of size < h. A surviving branch is
    a genuine local obstruction to this proposed upper bound."""
    for _ in range(1+len(edges)//12):
        yield
    if h <= _holes(edges):
        return {}
    if not edges:
        return None
    weights = Counter(x for e in edges for x in e)
    edge = max(edges,key=lambda e:sum(weights[v] for v in e))
    children = []
    for v in edge:
        sub = yield from _branch([e for e in edges if v not in e], h-1)
        if sub is None:
            return None
        children.append(sub)
    return dict(pivot=list(edge),children=children)


def _windows(shapes):
    yield from shapes
    distances = [e[-1] for e in shapes if len(e)==2]
    for a,b in combinations(distances,2):
        yield (0,a,a+b)
        yield tuple(range(0,a+b,gcd(a,b)))
    for e,f in combinations(shapes,2):
        yield tuple(sorted(set(e)|set(f)))
        for d in e[1:]:
            yield tuple(sorted(set(e)|{d+i for i in f}))
    g = gcd(*(v for e in shapes for v in e)) or 1
    for n in count(2):
        if n > 512:
            return
        yield tuple(range(0,n*g,g))


def _match(s, k):
    if k:
        if s.upper*k < 1:
            return s.hints['upper_proof']
    elif s.lower == s.upper:
        return dict(s.hints['upper_proof'], period=s.hints.get('period','0'))


def _bounds(s, k, shapes):
    seen = set()
    for window in _windows(shapes):
        yield
        n = len(window)
        if window in seen:
            s.blocked['same_window'] += 1
            continue
        seen.add(window)
        required = n+1-ceil(s.upper*n)
        if required > n or (not k and Fraction(n-required,n) < s.lower):
            continue
        for _ in range(n*len(shapes)//16):
            yield
        edges = list(_edges(shapes,window))
        if not edges:
            continue
        h = _holes(edges)
        if h >= required:
            tree = {}
        else:
            # Do not let an exponential search on the first difficult window
            # starve all the alternative windows. Save it for iterative search.
            s.hints.setdefault('delayed',[]).append((window,required))
            continue
        result = _improve(s,k,window,h,tree)
        if result:
            return result
    s.barrier('sparse incidence bounds leave a gap')


def _improve(s,k,window,h,tree):
    cap = Fraction(len(window)-h,len(window))
    if cap < s.upper:
        s.upper = cap
        s.hints['upper_proof'] = dict(window=dict(vertices=list(window),holes=h,tree=tree))
        s.evidence('excluded_fraction',1-cap,'translated finite obstruction')
        return _match(s,k)


def _strengthen(s,k,shapes):
    # Interleave exact branching with inexpensive degree bounds.
    queue = []
    while 'local_bounds' in s.active or queue or s.hints.get('delayed'):
        yield
        if s.hints.get('delayed'):
            window,h = s.hints['delayed'].pop(0)
            queue.append((window,h,_branch(list(_edges(shapes,window)),h)))
        if not queue:
            continue
        window,h,work = queue.pop(0)
        n = len(window)
        if Fraction(n-h,n) >= s.upper:
            s.blocked['obsolete_bound'] += 1
            continue
        try:
            next(work)
            queue.append((window,h,work))
        except StopIteration as stop:
            if stop.value is None:
                s.blocked['local_counterexample'] += 1
            else:
                result = _improve(s,k,window,h,stop.value)
                if result:
                    return result
                if h < n:
                    s.hints['delayed'].append((window,h+1))


def _maps(shapes, s):
    # A large forbidden offset can induce a very small quotient. Also try
    # identifying pairs of forbidden steps with opposite rotations.
    ds = [e[-1] for e in shapes if len(e)==2]
    for a,b in combinations(ds,2):
        g = gcd(a,b)
        if any(v%g for e in shapes for v in e):
            continue
        q = (a+b)//g
        yield q, (pow(a//g,-1,q)*(q//2))%q, g
    g = gcd(*(v for e in shapes for v in e)) or 1
    proposed = 0
    for q in count(2):
        if q*g > 8192:
            return
        if s.upper.denominator > proposed:
            proposed = s.upper.denominator
            if 1 < proposed <= 8192//g:
                for a in range(1,proposed//2+1):
                    yield proposed,a,g
        for a in range(1,q//2+1):
            if gcd(q,a)==1:
                yield q,a,g


def _periods(s, k, shapes):
    seen = set()
    for q,a,g in _maps(shapes,s):
        yield
        if (q,a,g) in seen:
            s.blocked['same_quotient'] += 1
            continue
        seen.add((q,a,g))
        width = q
        for e in shapes:
            pts = sorted({(v//g)*a%q for v in e})
            # The shortest circular arc containing this shape has diameter
            # q-largest_gap. A block with that many sites is still safe.
            width = min(width,q-max(y-x for x,y in zip(pts,pts[1:]+[q+pts[0]])))
            if (k and k*width < q) or (not k and Fraction(width+gcd(a,q)-1,q) <= s.lower):
                break
        else:
            if k:
                word = ''.join(str((i*a%q)*k//q)*g for i in range(q))
                return dict(period=word)
            word = ''.join(str(int(i*a%q < width))*g for i in range(q))
            rate = Fraction(word.count('1'),len(word))
            if rate > s.lower:
                s.lower = rate
                s.hints['period'] = word
                s.evidence('attained_density',rate,'cyclic projection')
                result = _match(s,k)
                if result:
                    return result
    s.barrier('no matching cyclic projection')


def _reuse(s,k,shapes):
    for source in s.transfers:
        yield
        c = source['certificate']['receipt']
        if c.get('method') != 'laboratory/1':
            continue
        window = c['derivation'].get('window')
        if window:
            try:
                cap = _replay_window(shapes,window)
            except (ValueError, KeyError, TypeError):
                continue
            if cap < s.upper:
                s.upper = cap
                s.hints['upper_proof'] = dict(window=window)
                s.evidence('excluded_fraction',1-cap,'replayed source obstruction on target')
                result = _match(s,k)
                if result:
                    return result


def prepare(s, p):
    k,shapes = _shapes(p)
    if not shapes:
        return 1
    if s.transfers:
        s.add('transport',_reuse(s,k,shapes))
    s.add('local_bounds',_bounds(s,k,shapes))
    if 'local_bounds' not in s.off:
        s.add('strengthening',_strengthen(s,k,shapes))
    s.add('period_synthesis',_periods(s,k,shapes))
    s.add('correlations',correlations.experiment(s,k,shapes))
    return Fraction(3,4) if max(map(max,shapes)) <= 10 else Fraction(1,12)


def _replay_window(shapes,c):
    need(type(c) is dict and set(c) == {'vertices','holes','tree'})
    v,h = c['vertices'],c['holes']
    need(type(v) is list and 1 <= len(v) <= 512 and all(type(x) is int and 0 <= x <= 65536 for x in v))
    need(sorted(set(v)) == v and type(h) is int and 1 <= h <= len(v))
    available = set(v)
    edges = [frozenset(x+j for j in shape) for shape in shapes for x in v
             if all(x+j in available for j in shape)]

    def prove(rows, needed, tree):
        need(type(tree) is dict)
        if not tree:
            counts = Counter(x for e in rows for x in e)
            need(needed <= 0 or sum(d for _,d in counts.most_common(needed-1)) < len(rows),
                 'incidence bound fails')
            return
        need(set(tree) == {'pivot','children'} and needed > 0)
        pivot, children = tree['pivot'], tree['children']
        need(type(pivot) is list and all(type(i) is int for i in pivot))
        need(sorted(set(pivot)) == pivot and frozenset(pivot) in rows)
        need(type(children) is list and len(children) == len(pivot))
        for x,sub in zip(pivot,children):
            prove([e for e in rows if x not in e],needed-1,sub)
    prove(edges,h,c['tree'])
    return Fraction(len(v)-h,len(v))


def _upper(shapes,c):
    if 'window' in c:
        return _replay_window(shapes,c['window'])
    return correlations.bound(shapes,c['cancellation'])


def verify(p, c):
    k,shapes = _shapes(p)
    need(shapes and type(c) is dict)
    key = 'window' if 'window' in c else 'cancellation'
    if k and set(c) == {key}:
        cap = _upper(shapes,c)
        need(cap*k < 1, 'color classes can still cover the window')
        return dict(accepted=True,polarity='refutation',scope='every coloring of N hits a pattern',
                    upper=str(cap),colors=k)
    need(set(c) == ({'period'} if k else {key,'period'}))
    word = c['period']
    need(type(word) is str and 1 <= len(word) <= 8192 and set(word) <= set('01234567'[:k or 2]))
    for shape in shapes:
        for i in range(len(word)):
            if k or word[i] == '1':
                need(any(word[(i+j)%len(word)] != word[i] for j in shape),'forbidden translate')
    if k:
        return dict(accepted=True,polarity='proof',scope='periodic coloring of N')
    cap = _upper(shapes,c)
    need(Fraction(word.count('1'),len(word)) == cap,'bounds do not meet')
    return dict(accepted=True,polarity='proof',scope='maximum upper asymptotic density on N',
                density=str(cap))
