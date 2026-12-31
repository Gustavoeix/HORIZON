"""Invent latent incidence objects, compare theories and learn rooted statistics.

The arithmetic input specifies no graph, arity, quotient or intermediate law.
Search uses small cyclic models to criticize proposals. Replay uses integer
identities and explicit changes of variables, never extrapolation from samples.
"""
from itertools import combinations, permutations, product
import re

from .logic import Fuel, Limit, need

KIND = "additive_density"
SCOPE = ("All finite abelian groups G and subsets S. Among solutions of Mx=0, "
         "the fraction in S^m is at least (|S|/|G|)^m. Repetitions allowed.")
ERRORS = (ValueError, KeyError, TypeError, IndexError, ArithmeticError)


def parse(p):
    need(type(p) is dict and set(p) == {"kind", "equations"} and p["kind"] == KIND)
    a = p["equations"]
    need(type(a) is list and 1 <= len(a) <= 8 and type(a[0]) is list and 4 <= len(a[0]) <= 10)
    need(all(type(row) is list and len(row) == len(a[0]) and any(row) and
             all(type(x) is int and abs(x) <= 32 for x in row) for row in a), "invalid integer equations")
    return a


def related(statement):
    # Only suggest a separate test. Context may impose additional constraints.
    match = re.search(r'(?<![\w+])([a-z](?:\s*\+\s*[a-z]){1,4})\s*=\s*'
                      r'([a-z](?:\s*\+\s*[a-z]){1,4})(?!\w|\s*\+)', statement)
    if match and not statement[:match.start()].rstrip().endswith("+"):
        left, right = (re.findall("[a-z]", group) for group in match.groups())
        if len(left) == len(right) and len(set(left+right)) == 2*len(left):
            return dict(kind=KIND, equations=[[1]*len(left) + [-1]*len(right)])


def _matrix(edges):
    return [[int(i in e) for i in range(1+max(map(max, edges)))] for e in edges]


def _integers(a):
    if all(x.is_Integer and abs(x) <= 10**6 for x in a):
        return [[int(x) for x in row] for row in a.tolist()]


def _solve(a, y):
    """One rational solution with free coordinates zero. Reject nonintegral lifts."""
    from sympy import Matrix, zeros
    a, y = Matrix(a), Matrix(y)
    reduced, pivots = a.row_join(y).rref()
    if any(i >= a.cols for i in pivots):
        return None
    ans = zeros(a.cols, y.cols)
    for j, i in enumerate(pivots):
        ans[i, :] = reduced[j, a.cols:]
    return _integers(ans)


def _split(a, edges):
    from sympy import Matrix, eye
    m, b = Matrix(a), Matrix(_matrix(edges))
    # I = B C + D M. Solve first for a projection fixing ker M.
    rows = m.T.rref()[1]
    independent = m[list(rows), :]
    cols = independent.rref()[1]
    d = Matrix.zeros(m.cols, m.rows)
    block = independent[:, list(cols)].inv()
    for i, u in enumerate(cols):
        for j, v in enumerate(rows):
            d[u, v] = block[i, j]
    c = _solve(b, eye(m.cols)-d*m)
    if c is not None and _integers(d) is not None:
        return dict(section=c, correction=_integers(d))


def _table(a, n, m):
    need(type(a) is list and len(a) == n and all(type(row) is list and len(row) == m and
         all(type(x) is int and abs(x) <= 10**6 for x in row) for row in a), "invalid integer lift")


def _check_split(a, edges, split):
    """Replay both inclusions with plain integer arithmetic."""
    n = len(a[0])
    need(type(edges) is list and len(edges) == n and type(edges[0]) is list)
    k = len(edges[0])
    need(2 <= k <= 4 and all(type(e) is list and len(e) == k and
         all(type(v) is int and 0 <= v < 16 for v in e) and sorted(set(e)) == e for e in edges))
    need(len(set(map(tuple, edges))) == n, "repeated edge")
    vertices = set().union(*edges)
    need(vertices == set(range(len(vertices))))
    need(set(split) == {"section", "correction"})
    c, d = split["section"], split["correction"]
    _table(c, len(vertices), n)
    _table(d, n, len(a))
    for row in a:
        for v in vertices:
            need(sum(row[i] for i,e in enumerate(edges) if v in e) == 0, "forward image fails")
    for i,e in enumerate(edges):
        for j in range(n):
            value = sum(c[v][j] for v in e) + sum(x*r[j] for x,r in zip(d[i],a))
            need(value == int(i == j), "no integral inverse on solutions")


def _objects(a, fuel):
    for event in _object_steps(a):
        if event is None:
            fuel.take()
        else:
            yield event


def _object_steps(a):
    """Synthesize a uniform relation by assembling sparse compatible supports."""
    n = len(a[0])
    supports = []
    for size in range(1, n):
        for block in combinations(range(n), size):
            yield None
            if all(sum(r[i] for i in block) == 0 for r in a):
                supports.append(block)
    # Each input coordinate must see exactly k latent objects. Branch first
    # on its full missing neighbourhood, then seal that coordinate.
    def complete(k, chosen, remaining, unfilled):
        yield None
        if not unfilled:
            edges = [[j for j,b in enumerate(chosen) if i in b] for i in range(n)]
            if len(set(map(tuple, edges))) == n:
                yield edges
            return
        i = min(unfilled, key=lambda j:(unfilled[j],j))
        choices = [b for b in remaining if i in b]
        for batch in combinations(choices, unfilled[i]):
            yield None
            if len(chosen)+len(batch) > 16:
                continue
            rem = {j:t-sum(j in b for b in batch) for j,t in unfilled.items()}
            if min(rem.values()) < 0:
                continue
            want = {j:t for j,t in rem.items() if t}
            rest = [b for b in remaining if set(b) <= want.keys()]
            if all(sum(j in b for b in rest) >= t for j,t in want.items()):
                yield from complete(k, chosen+batch, rest, want)

    for k in range(2, 5):
        yield from complete(k, (), supports, dict.fromkeys(range(n), k))


def _partitions(ids, width, fuel):
    if not ids:
        yield []
        return
    for extra in combinations(ids[1:], width-1):
        fuel.take()
        piece = [ids[0], *extra]
        for rest in _partitions([i for i in ids if i not in piece], width, fuel):
            yield [piece, *rest]


def _vertices(edges, ids):
    return set().union(*(edges[i] for i in ids))


def _transport(edges, first, target, boundary, fuel):
    """A bijection keyed by edge membership, pointwise fixed on the boundary."""
    def shape(order):
        classes = {}
        for v in sorted(_vertices(edges, order)):
            key = (v if v in boundary else -1, tuple(v in edges[i] for i in order))
            classes.setdefault(key, []).append(v)
        return classes

    model = shape(first)
    for order in permutations(target):
        fuel.take()
        trial = shape(order)
        if model.keys() == trial.keys() and all(len(model[t]) == len(trial[t]) for t in model):
            mapping = {x:y for t in model for x,y in zip(model[t],trial[t])}
            return [mapping[v] for v in sorted(mapping)]


def _factor(edges, ids, fuel):
    """Find a rooted object with conditionally independent copies."""
    if len(ids) == 1:
        return dict(single=ids[0])
    for width in range(1, len(ids)//2+1):
        if len(ids) % width:
            continue
        for parts in _partitions(ids, width, fuel):
            sets = [_vertices(edges, piece) for piece in parts]
            boundary = sets[0] & sets[1]
            if not boundary or any(x & y != boundary for x,y in combinations(sets, 2)):
                continue
            maps = []
            for piece in parts[1:]:
                mapping = _transport(edges, parts[0], piece, boundary, fuel)
                if not mapping:
                    break
                maps.append(mapping)
            else:
                sub = _factor(edges, parts[0], fuel)
                if sub:
                    return dict(parts=parts, maps=maps, child=sub)
    # A variable present once makes that factor average to the density.
    for i in ids:
        rest = [j for j in ids if j != i]
        private = set(edges[i]) - _vertices(edges, rest)
        if private:
            sub = _factor(edges, rest, fuel)
            if sub:
                return dict(peel=i, private=min(private), child=sub)
    return None


def _check_factor(edges, ids, proof, laws):
    need(type(proof) is dict)
    if len(ids) == 1:
        need(set(proof) == {"single"} and type(proof["single"]) is int and proof["single"] == ids[0])
        return
    if "peel" in proof:
        need(set(proof) == {"peel","private","child"})
        i, v = proof["peel"], proof["private"]
        need(type(i) is int and i in ids and type(v) is int and v in edges[i])
        rest = [j for j in ids if j != i]
        need(v not in _vertices(edges,rest))
        return _check_factor(edges, rest, proof["child"], laws)
    need(set(proof) == {"parts","maps","child"})
    parts, maps = proof["parts"], proof["maps"]
    need(type(parts) is list and 2 <= len(parts) <= len(ids) and
         all(type(row) is list and row and all(type(i) is int for i in row) for row in parts))
    need(sorted(i for row in parts for i in row) == sorted(ids))
    need(type(maps) is list and len(maps)+1 == len(parts))
    base = sorted(_vertices(edges, parts[0]))
    boundary = set(base) & _vertices(edges, parts[1])
    need(boundary, "independent copies supply no shared observable")
    seen = set(base)
    for piece, mapping in zip(parts[1:], maps):
        need(type(mapping) is list and len(mapping) == len(base) and
             all(type(v) is int for v in mapping) and len(set(mapping)) == len(base))
        f = dict(zip(base,mapping))
        need(set(mapping) & seen == boundary and all(f[v] == v for v in boundary))
        need({frozenset(f[v] for v in edges[i]) for i in parts[0]} ==
             {frozenset(edges[j]) for j in piece}, "wrong rooted copy")
        seen.update(mapping)
    laws.append(dict(boundary=sorted(boundary), prototype=parts[0], copies=len(parts),
                     inputs=ids, interiors=sorted(set(base)-boundary)))
    _check_factor(edges, parts[0], proof["child"], laws)


def _extension(edges, law, q, subset, point, fuel):
    """Count interior assignments extending a fixed boundary in Z/q."""
    boundary, inside = law["boundary"], law["interiors"]
    labels = dict(zip(boundary, point))
    total = 0
    fuel.take(q**len(inside))
    for values in product(range(q), repeat=len(inside)):
        labels.update(zip(inside,values))
        total += all(sum(labels[v] for v in edges[i]) % q in subset for i in law["prototype"])
    return total


def _forms(n):
    for size in range(n+1):
        for chosen in combinations(range(n), size):
            for signs in product((1,-1), repeat=max(0,size-1)):
                values = dict(zip(chosen, (1,*signs)))
                yield [values.get(i,0) for i in range(n)]


def _value(form, point, q):
    return sum(x*y for x,y in zip(form, point)) % q


def _lift(edges, law, form):
    # Collapse the boundary to one coordinate. Solve for an interior
    # translation that preserves every edge sum under that collapse.
    pivot = law["boundary"][form.index(1)]
    inside = [[int(v in edges[i]) for v in law["interiors"]] for i in law["prototype"]]
    delta = [[int(v in edges[i])-int(pivot in edges[i])*x
              for v,x in zip(law["boundary"],form)] for i in law["prototype"]]
    return _solve(inside, delta)


def _columns(edges, law, vertices):
    return [[int(v in edges[i]) for v in vertices] for i in law["prototype"]]


def _dimension(edges, law):
    # With S={0}, extension is positive exactly on the inverse image of
    # im(C). The rational ranks persist modulo every sufficiently large prime.
    from sympy import Matrix
    inside, boundary = law["interiors"], law["boundary"]
    return (Matrix(_columns(edges,law,inside+boundary)).rank()
            - Matrix(_columns(edges,law,inside)).rank())


def _propose(edges, law, fuel):
    """Conjecture a sufficient statistic, attack it, then seek a universal lift."""
    width = len(law["boundary"])
    if not (2 <= width <= 4 and 1 <= len(law["interiors"]) <= 4):
        return
    forms = list(_forms(width))
    rejected, panel = [], {}
    for form in forms:
        fuel.take()
        for q in (2,3,4):
            if q not in panel:
                subset = list(range(q-1))
                panel[q] = [(list(pt), _extension(edges,law,q,subset,pt,fuel))
                            for pt in product(range(q),repeat=width)]
            representatives = {}
            for pt, count in panel[q]:
                value = _value(form,pt,q)
                prev, old = representatives.setdefault(value,(pt,count))
                if count != old:
                    rejected.append(dict(form=form, order=q, points=[prev,pt], counts=[old,count]))
                    break
            else:
                continue
            break
        else:
            if sum(map(abs,form)) < 2:
                continue
            lift = _lift(edges,law,form)
            if lift is not None and rejected:
                pivot = law["boundary"][form.index(1)]
                return dict(statistic=[form], pivots=[pivot], translations=lift, failed=rejected[:8])

    # Scalar hypotheses failed. Change the representation to a tuple.
    dimension = _dimension(edges,law)
    inside, boundary = law["interiors"], law["boundary"]
    if rejected and 1 < dimension < width:
        for pivots in combinations(boundary,dimension):
            fuel.take()
            solution = _solve(_columns(edges,law,inside+list(pivots)), _columns(edges,law,boundary))
            if solution:
                return dict(statistic=solution[len(inside):], pivots=list(pivots),
                            translations=solution[:len(inside)], failed=rejected[:8])


def _check_statistic(edges, law, packet):
    need(set(packet) == {"statistic","translations","failed","pivots"})
    form, translation, failed = packet["statistic"], packet["translations"], packet["failed"]
    boundary, inside = law["boundary"], law["interiors"]
    need(2 <= len(boundary) <= 4 and 1 <= len(inside) <= 4)
    def valid(row):
        return (type(row) is list and len(row) == len(boundary) and
                all(type(v) is int and abs(v) <= 1 for v in row))
    pivots = packet["pivots"]
    d = _dimension(edges,law)
    need(1 <= d < len(boundary) and type(pivots) is list and len(pivots) == d and
         all(type(v) is int and v in boundary for v in pivots) and len(set(pivots)) == d)
    _table(form,d,len(boundary))
    need(all(row[boundary.index(p)] == int(i == j) for i,row in enumerate(form)
             for j,p in enumerate(pivots)), "quotient not normalized")
    _table(translation,len(inside),len(boundary))
    for i in law["prototype"]:
        for j,v in enumerate(boundary):
            change = sum(row[j] for u,row in zip(inside,translation) if u in edges[i])
            projected = sum(row[j] for p,row in zip(pivots,form) if p in edges[i])
            need(int(v in edges[i]) == projected + change, "incorrect quotient")
    need(type(failed) is list and 1 <= len(failed) <= 8)
    seen = set()
    for attack in failed:
        need(set(attack) == {"form","order","points","counts"})
        row, q = attack["form"], attack["order"]
        need(valid(row) and tuple(row) not in seen and type(q) is int and 2 <= q <= 4)
        seen.add(tuple(row))
        pts = attack["points"]
        need(type(pts) is list and len(pts) == 2 and all(type(pt) is list and len(pt) == len(boundary)
             and all(type(x) is int and 0 <= x < q for x in pt) for pt in pts))
        need(_value(row,pts[0],q) == _value(row,pts[1],q))
        counts = [_extension(edges,law,q,list(range(q-1)),pt,Fuel(256)) for pt in pts]
        need(attack["counts"] == counts and all(type(x) is int for x in attack["counts"])
             and counts[0] != counts[1], "invalid counterexample")
    need(tuple([0]*len(boundary)) in seen, "no evidence the observable varies")
    return dict(coefficients=form, boundary=boundary, pivots=pivots, interior=inside,
                translations=translation, refuted=failed,
                minimum_linear_dimension=d,
                law="F(b) equals F with Qb on the pivots and zeros elsewhere, for every group and subset")


def _grow(edges, root):
    """Adjoin one more independent copy with exactly the learned boundary."""
    prototype, boundary = root["prototype"], root["boundary"]
    fresh = 1 + max(map(max,edges))
    f = {v:v for v in boundary}
    f.update({v:fresh+i for i,v in enumerate(root["interiors"])})
    additional = [sorted(f[v] for v in edges[i]) for i in prototype]
    return edges+additional, [f[v] for v in sorted(f)]


def _equations(edges):
    from sympy import Matrix
    basis = Matrix(_matrix(edges)).T.nullspace()
    if basis:
        return _integers(Matrix.hstack(*basis).T)


def extension(problem, receipt):
    """Materialize the generated system with a standalone proof, without search."""
    verdict = verify(problem,receipt)
    need(verdict["accepted"] and "prediction" in receipt, "no checked extension")
    larger, mapping = _grow(receipt["edges"], verdict["theory"]["moments"][0])
    new = list(range(len(receipt["edges"]),len(larger)))
    step, prediction = receipt["factor"], receipt["prediction"]
    proof = dict(parts=step["parts"]+[new], maps=step["maps"]+[mapping], child=step["child"])
    result = dict(edges=larger, factor=proof, split=prediction["split"])
    if "quotient" in receipt:
        result["quotient"] = receipt["quotient"]
    target = dict(kind=KIND,equations=prediction["equations"])
    need(verify(target,result)["accepted"], "extension replay failed")
    return target,result


def _synthesize(edges, split, fuel):
    ids = list(range(len(edges)))
    proof = _factor(edges, ids, fuel)
    if not proof or "parts" not in proof:
        return
    laws = []
    _check_factor(edges, ids, proof, laws)
    receipt = dict(edges=edges, split=split, factor=proof)
    try:
        proposal = _propose(edges, laws[0], fuel)
        if proposal:
            receipt["quotient"] = proposal
        # Predict a different system from the new construction. Keep it
        # only if the reverse correspondence is integral as well.
        larger, _ = _grow(edges,laws[0])
        if len(larger) <= 10 and max(map(max,larger)) < 16:
            fuel.take(len(larger))
            equations = _equations(larger)
            if equations:
                parse(dict(kind=KIND, equations=equations))
                section = _split(equations,larger)
                if section:
                    receipt["prediction"] = dict(equations=equations, split=section)
    except ValueError:
        pass
    return receipt


def discover(problem, *, budget=10000):
    fuel = Fuel(budget)
    candidates = 0
    try:
        a = parse(problem)
        for edges in _objects(a, fuel):
            if candidates >= 128:
                raise Limit("incidence candidate limit")
            fuel.take()
            candidates += 1
            split = _split(a, edges)
            if split:
                receipt = _synthesize(edges, split, fuel)
                if receipt:
                    return dict(work=fuel.used, certificate=receipt, candidates=candidates)
    except ERRORS as exc:
        return dict(work=fuel.used, certificate=None, candidates=candidates, reason=str(exc)[:160])
    return dict(work=fuel.used, certificate=None, candidates=candidates,
                reason="No integral representation with a certified moment decomposition found.")


def verify(problem, receipt):
    try:
        a = parse(problem)
        need(type(receipt) is dict and set(receipt) - {"quotient","prediction"} == {"edges","split","factor"})
        edges = receipt["edges"]
        _check_split(a, edges, receipt["split"])
        laws = []
        _check_factor(edges, list(range(len(edges))), receipt["factor"], laws)
        need(laws and len(laws[0]["inputs"]) == len(edges))
        root = laws[0]
        theory = dict(incidence=edges, arity=len(edges[0]),
                      relation="R(y) iff the sum of the latent vertex labels in y belongs to S",
                      correspondence="Uniform solutions of Mx=0 are the edge sums of independent uniform labels",
                      observable="F(b) = probability of satisfying the prototype given boundary b",
                      moments=laws, principle="For any r >= 2 rooted copies, density = E F^r >= (E F)^r",
                      strengthening="density >= alpha^m + (E F)^(r-2) Var(F)",
                      alpha="|S|/|G|", m=len(edges), r=root["copies"], scope=SCOPE)
        if "quotient" in receipt:
            theory["quotient"] = _check_statistic(edges,root,receipt["quotient"])
        if "prediction" in receipt:
            extra = receipt["prediction"]
            need(type(extra) is dict and set(extra) == {"equations","split"})
            new = parse(dict(kind=KIND, equations=extra["equations"]))
            larger, _ = _grow(edges,root)
            _check_split(new, larger, extra["split"])
            theory["prediction"] = dict(equations=new, copies=root["copies"]+1,
                                        exponent=len(larger), status="proved_for_the_generated_system")
        return dict(accepted=True, polarity="proof", scope=SCOPE, theory=theory)
    except ERRORS as exc:
        return dict(accepted=False, reason=str(exc)[:160])


def dual(pattern, budget):
    """Reverse the construction starting from a graph, with an exact return test."""
    fuel = Fuel(budget)
    try:
        edges = [sorted(e) for e in pattern["edges"]]
        if not 4 <= len(edges) <= 10:
            return None, 0
        fuel.take(len(edges))
        a = _equations(edges)
        if a:
            p = dict(kind=KIND, equations=a)
            parse(p)
            split = _split(a, edges)
            if split:
                receipt = _synthesize(edges, split, fuel)
                if receipt:
                    return dict(problem=p,receipt=receipt), fuel.used
    except ERRORS:
        pass
    return None, fuel.used
