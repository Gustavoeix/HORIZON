"""Synthesize an intermediate kernel, its arity and a proof of its moment law.

Ordered edges denote evaluations of ONE arbitrary nonnegative kernel on
independent uniform labels. Every proof step decreases the number of factors.
Only the initial interpretation, or a freshly symmetrized star, may reorder
slots. See docs/DISCOVERY.md for the analytic arguments behind the rules.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product, permutations
from math import gcd
from . import correspondence as co, folding
from .logic import need


def _orient(edges):
    # Both target interpretations are symmetric. Orient binary relations so
    # all later restrictions may use arbitrary, nonsymmetric kernels.
    if len(edges[0]) != 2:
        return tuple(map(tuple, edges))
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    side = {}
    for root in sorted(adj):
        if root in side:
            continue
        side[root] = 0
        stack = [root]
        while stack:
            x = stack.pop()
            for y in sorted(adj[x]):
                if y not in side:
                    side[y] = 1-side[x]
                    stack.append(y)
                elif side[y] == side[x]:
                    return tuple(map(tuple, edges))
    return tuple((b,a) if side[a] else (a,b) for a,b in edges)


def _stars(edges, slot):
    if type(slot) is not int or not 0 <= slot < len(edges[0]):
        return
    groups = defaultdict(list)
    satellites = set()
    for e in edges:
        leaf = e[:slot]+e[slot+1:]
        groups[e[slot]].append(leaf)
        satellites.update(leaf)
    if satellites.isdisjoint(groups):
        return list(groups.values())


def _substitute(edges, law, slot):
    groups = _stars(edges, slot)
    if not groups:
        return
    first = sorted(groups[0])
    if law == 'clone' and len(groups) > 1 and all(sorted(g) == first for g in groups):
        root = edges[0][slot]
        return tuple(e for e in edges if e[slot] == root)
    if law == 'integrate' and len(edges[0]) == 2 and len(first) >= 2:
        if all(len(g) == len(first) == len(set(g)) for g in groups):
            return _orient([sorted(v for v, in g) for g in groups])
    # A universal centre makes every required common neighbourhood typical
    # simultaneously, by a weighted bad-tuple estimate and tensor powers.
    if law == 'dominate' and len(edges[0]) == 2 and len(set(edges)) == len(edges):
        if any(set(g) == set().union(*map(set, groups)) for g in groups):
            return (edges[0],)


def _boundary(edges, a, b):
    overlap = a & b
    if max(len(a),len(b)) >= len(edges) or len(overlap) > 1 or not a or not b:
        return False
    root = set().union(*(edges[i] for i in a)) & set().union(*(edges[i] for i in b))
    if overlap:
        return set(edges[next(iter(overlap))]) == root
    if not root:
        return True
    # Restrictions to bad/good roots must address exactly the same slots.
    def positions(ids):
        return {tuple(e.index(v) for v in sorted(root)) for i in ids
                if root.issubset(e := edges[i])}
    return bool(positions(a) & positions(b))


def _splits(edges):
    whole = set(range(len(edges)))
    for root in [(), *((v,) for v in sorted(set().union(*edges))), *edges]:
        inside = {i for i,e in enumerate(edges) if set(e) <= set(root)}
        remaining = whole - inside
        if len(remaining) < 2:
            continue
        part = {min(remaining)}
        todo = list(part)
        while todo:
            i = todo.pop()
            live = set(edges[i])-set(root)
            hits = {j for j in remaining-part if not live.isdisjoint(edges[j])}
            todo.extend(hits)
            part |= hits
        a, b = part | inside, whole-part
        yield (a,b) if _boundary(edges,a,b) else None


def _slice(edges, ids):
    return tuple(edges[i] for i in sorted(ids))


def _prove(s, edges, memo):
    yield
    if len(edges) == 1:
        return {'rule':'one'}
    if edges in memo:
        s.blocked['same_obligation'] += 1
        return memo[edges]
    if 'kernel_substitution' not in s.off:
        for law in ('clone','integrate','dominate'):
            for slot in range(len(edges[0])):
                yield
                new = _substitute(edges, law, slot)
                if new:
                    child = yield from _prove(s, new, memo)
                    if child:
                        memo[edges] = dict(rule=law, slot=slot, child=child)
                        return memo[edges]
    if 'kernel_separation' not in s.off:
        seen = set()
        for cut in _splits(edges):
            yield
            if not cut:
                continue
            a, b = cut
            key = frozenset(map(frozenset, cut))
            if key in seen:
                s.blocked['same_cut'] += 1
                continue
            seen.add(key)
            left = yield from _prove(s, _slice(edges,a), memo)
            if left:
                s.evidence('proved_factors',len(a),'closed a strict rooted subproblem')
                right = yield from _prove(s, _slice(edges,b), memo)
                if right:
                    memo[edges] = dict(rule='join', a=sorted(a), b=sorted(b), left=left, right=right)
                    return memo[edges]
    memo[edges] = None


def _check(edges, tree, laws):
    need(type(tree) is dict)
    law = tree['rule']
    if len(edges) == 1:
        need(tree == {'rule':'one'})
        return
    laws.append(dict(rule=law, arity=len(edges[0]), factors=len(edges)))
    if law == 'join':
        need(set(tree) == {'rule','a','b','left','right'})
        for k in ('a','b'):
            ids = tree[k]
            need(type(ids) is list and all(type(i) is int for i in ids) and sorted(set(ids)) == ids)
        a, b = set(tree['a']), set(tree['b'])
        need(a | b == set(range(len(edges))) and _boundary(edges,a,b), 'unjustified join')
        _check(_slice(edges,a),tree['left'],laws)
        _check(_slice(edges,b),tree['right'],laws)
    else:
        need(set(tree) == {'rule','slot','child'})
        new = _substitute(edges,law,tree['slot'])
        need(new and len(new) < len(edges), 'no valid kernel reduction')
        _check(new,tree['child'],laws)


def _incidence(s, edges):
    tree = yield from _prove(s,_orient(edges),{})
    if tree:
        return dict(rule='kernel',tree=tree)
    s.barrier('irreducible rooted kernel under the available moment laws')


def _lifts(s, a):
    for edges in co._object_steps(a):
        yield
        if edges is None:
            continue
        split = co._split(a,edges)
        if split:
            proof = yield from _incidence(s, edges)
            if proof:
                return dict(proof,edges=edges,split=split)
    s.barrier('no integral incidence section with a closed moment law')


def _fibers(a):
    """Guess an image statistic from opposite columns or primitive rays."""
    cols = list(zip(*a))
    left, right = [], []
    for c in sorted(set(cols)):
        yield
        if any(c) and c > tuple(-x for x in c):
            left.extend(i for i,v in enumerate(cols) if v == c)
            right.extend(i for i,v in enumerate(cols) if v == tuple(-x for x in c))
            if len(left) != len(right):
                break
    else:
        if len(left)*2 == sum(any(v) for v in cols):
            return dict(rule='pairs',blocks=[left,right])
    rays = defaultdict(list)
    for i,c in enumerate(cols):
        yield
        g = gcd(*c)
        if g:
            rays[tuple(x//g for x in c)].append((g,i))
    if len(rays) < 3 or any(map(sum,zip(*rays))):
        return
    blocks = [[i for _,i in sorted(g)] for g in rays.values()]
    if len({tuple(sorted(x for x,_ in g)) for g in rays.values()}) != 1:
        return
    diff = [[int(i==j)-int(j==0) for i in range(1,len(rays))] for j in range(len(rays))]
    inverse = co._solve(list(rays),diff)
    if inverse:
        return dict(rule='fibers', blocks=blocks, inverse=list(map(list,zip(*inverse))))


def _check_fibers(a, c):
    cols = list(zip(*a))
    groups = c['blocks']
    need(type(groups) is list and 2 <= len(groups) <= len(cols))
    need(all(type(g) is list and len(g) == len(groups[0]) > 0 and all(type(i) is int for i in g)
             for g in groups))
    need(sorted(i for g in groups for i in g) == [i for i,v in enumerate(cols) if any(v)])
    if c['rule'] == 'pairs':
        need(set(c) == {'rule','blocks'} and len(groups) == 2)
        need(all(all(x == -y for x,y in zip(cols[i],cols[j])) for i,j in zip(*groups)))
        statistic = [[r[i] for i in groups[0]] for r in a]
    else:
        need(set(c) == {'rule','blocks','inverse'})
        weights = [gcd(*cols[i]) for i in groups[0]]
        rays = [tuple(x//weights[0] for x in cols[g[0]]) for g in groups]
        need(not any(map(sum,zip(*rays))))
        need(all(cols[i] == tuple(w*x for x in ray)
                 for g,ray in zip(groups,rays) for i,w in zip(g,weights)))
        co._table(c['inverse'],len(groups)-1,len(a))
        for i,row in enumerate(c['inverse'],1):
            for j,ray in enumerate(rays):
                need(sum(x*y for x,y in zip(row,ray)) == int(i==j)-int(j==0))
        statistic = [weights]
    return dict(statistic=statistic, copies=len(groups), blocks=groups)


def _column_sums(cols, values, q):
    return tuple(sum(v*x for v,x in zip(values,row)) % q for row in zip(*cols))


def _count(a, q, subset):
    # Meet in the middle with compression of repeated partial sums.
    cols = list(zip(*a))
    mid = len(cols)//2
    def distribution(block):
        counts = Counter({(0,)*len(a):1})
        for col in block:
            nxt = Counter()
            for x,n in counts.items():
                for y in subset:
                    yield
                    nxt[tuple((v+y*w)%q for v,w in zip(x,col))] += n
            counts = nxt
        return counts
    l = yield from distribution(cols[:mid])
    r = yield from distribution(cols[mid:])
    return sum(n*r[tuple(-x%q for x in v)] for v,n in l.items())


def _models(s, a):
    n = len(a[0])
    q = 2
    while q**((n+1)//2) <= 200000:
        total = yield from _count(a,q,range(q))
        # Prefer complements of small sets and intervals. Multiplication by
        # units is a group automorphism even in the presence of torsion.
        tested = set()
        for size in sorted(range(1,q),key=lambda t:min(q-t,t)):
            for subset in combinations(range(q),size):
                yield
                if subset in tested:
                    s.blocked['isomorphic_model'] += 1
                    continue
                tested.update(tuple(sorted(x*k%q for x in subset)) for k in range(1,q) if gcd(k,q)==1)
                num = yield from _count(a,q,subset)
                gap = Fraction(num,total)-Fraction(size,q)**n
                if gap < 0:
                    return dict(rule='cyclic',order=q,subset=list(subset))
        q += 1
    s.barrier('no violation in the tested cyclic groups')


def _recount(a, q, subset):
    cols = list(zip(*a))
    k = len(cols)//2
    def half(block):
        for xs in product(subset,repeat=len(block)):
            yield _column_sums(block,xs,q)
    counts = Counter(half(cols[:k]))
    return sum(counts[tuple(-v%q for v in x)] for x in half(cols[k:]))


def _reuse(s, a):
    # Reinterpret a proved graph bound via the symmetric sum kernel. Try
    # bijections of equation coordinates, pruning by the annihilator.
    for source in s.transfers:
        p = source['problem']
        if p['kind'] != folding.KIND or len(p['edges']) != len(a[0]):
            continue
        vertices = sorted(set().union(*p['edges']))
        base = [sorted(vertices.index(v) for v in e) for e in p['edges']]
        for chosen in permutations(base):
            yield
            if any(sum(row[i] for i,e in enumerate(chosen) if v in e)
                   for row in a for v in range(len(vertices))):
                continue
            edges = list(chosen)
            split = co._split(a,edges)
            if split:
                return dict(rule='transport',edges=edges,split=split,source=source)
    s.barrier('no integral transport of supplied graph inequalities')


def prepare(s, p):
    if p['kind'] == folding.KIND:
        folding.parse(p)
        s.add('moment',_incidence(s,p['edges']))
        return Fraction(1,2)
    a = co.parse(p)
    if s.transfers:
        s.add('transport',_reuse(s,a))
    s.add('fiber_identity',_fibers(a))
    s.add('finite_attack',_models(s,a))
    s.add('moment',_lifts(s,a))
    return Fraction(1,3)


def verify(p, c):
    need(type(c) is dict)
    law = c['rule']
    graph = p['kind'] == folding.KIND
    if graph:
        folding.parse(p)
        need(law == 'kernel' and set(c) == {'rule','tree'})
        edges = p['edges']
    else:
        a = co.parse(p)
        if law == 'cyclic':
            q, sub = c['order'], c['subset']
            need(set(c) == {'rule','order','subset'} and type(q) is int and 2 <= q <= 447)
            need(q**((len(a[0])+1)//2) <= 200000 and type(sub) is list and 0 < len(sub) < q)
            need(all(type(x) is int and 0 <= x < q for x in sub) and sorted(set(sub)) == sub)
            num, den = _recount(a,q,sub), _recount(a,q,range(q))
            need(num*q**len(a[0]) < den*len(sub)**len(a[0]),'not a strict counterexample')
            return dict(accepted=True,polarity='refutation',scope=co.SCOPE,
                        counterexample=dict(order=q,subset=sub,favorable=num,total=den))
        if law in ('pairs','fibers'):
            info = _check_fibers(a,c)
            return dict(accepted=True,polarity='proof',scope=co.SCOPE,theory=dict(rule=law,**info))
        need(law in ('kernel','transport'))
        edges = c['edges']
        co._check_split(a,edges,c['split'])
        if law == 'transport':
            from .engine import verify as replay
            src = c['source']
            need(set(c) == {'rule','edges','split','source'} and set(src) == {'problem','certificate'})
            problem = src['problem']
            folding.parse(problem)
            vertices = sorted(set().union(*problem['edges']))
            need(sorted(edges) == sorted(sorted(vertices.index(v) for v in e) for e in problem['edges']))
            verdict = replay(problem,src['certificate'])
            need(verdict['accepted'] and verdict['polarity'] == 'proof')
            return dict(accepted=True,polarity='proof',scope=co.SCOPE,
                        theory=dict(rule=law,kernel='indicator of sum in S',edges=edges))
        need(set(c) == {'rule','tree','edges','split'})
    laws = []
    _check(_orient(edges), c['tree'], laws)
    scope = 'graph homomorphism density at least edge density to the edge count' if graph else co.SCOPE
    return dict(accepted=True,polarity='proof',scope=scope,theory=dict(rule=law,laws=laws))
