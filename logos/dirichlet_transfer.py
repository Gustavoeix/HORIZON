"""Certified operator-level transport from a reversible chain to a physical network."""
from fractions import Fraction

from .morphe import key

FRAGMENT = "reversible_dirichlet_transport"
SCHEME = "dirichlet_extension_operator_v1"
SCOPE = "unique equilibrium for every assignment of real values to the submitted boundary"
MAX_VERTICES = 12
MAX_BUDGET = 300_000


def _int(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError("integer outside supported range")
    return value


def _rational(value, bound=32):
    if type(value) is int and value.bit_length() <= bound:
        return Fraction(value)
    if (type(value) is list and len(value) == 2 and all(
        type(x) is int and x.bit_length() <= bound for x in value
    ) and value[1] > 0):
        return Fraction(*value)
    raise ValueError("expected bounded rational")


def _matrix(rows, width, height, bound=32):
    if type(rows) is not list or len(rows) != height:
        raise ValueError("matrix height")
    if any(type(row) is not list or len(row) != width for row in rows):
        raise ValueError("matrix width")
    return [[_rational(value,bound) for value in row] for row in rows]


def _boundary(values, n):
    if type(values) is not list or not 1 <= len(values) <= n:
        raise ValueError("nonempty boundary required")
    ordered = tuple(_int(i,0,n-1) for i in values)
    if len(set(ordered)) != len(ordered):
        raise ValueError("duplicate boundary vertex")
    return ordered


def _parse(d):
    if type(d) is not dict or set(d) != {"kind","source","target"} or d["kind"] != FRAGMENT:
        raise ValueError("Dirichlet transport fragment")
    s, t = d["source"], d["target"]
    if type(s) is not dict or set(s) != {"kind","transition","measure","boundary"} or s["kind"] != "reversible_chain":
        raise ValueError("expected reversible Markov chain")
    if type(t) is not dict or set(t) != {"kind","vertices","edges","boundary","claim"} or t["kind"] not in ("resistor_network","spring_equilibrium"):
        raise ValueError("expected weighted physical network")
    if t["claim"] != "unique_boundary_extension":
        raise ValueError("unsupported target claim")
    n = _int(t["vertices"],1,MAX_VERTICES)
    P = _matrix(s["transition"],n,n)
    if type(s["measure"]) is not list or len(s["measure"]) != n:
        raise ValueError("source measure dimension")
    m = [_rational(x) for x in s["measure"]]
    source_b = _boundary(s["boundary"],n)
    target_b = _boundary(t["boundary"],n)
    if len(source_b) != len(target_b):
        raise ValueError("boundary dimensions differ")
    c = [[m[i]*P[i][j] if i != j else Fraction(0) for j in range(n)] for i in range(n)]
    a = [[Fraction(0) for _ in range(n)] for _ in range(n)]
    edges = t["edges"]
    if type(edges) is not list or len(edges) > n*(n-1)//2:
        raise ValueError("physical edge bound")
    for edge in edges:
        if type(edge) is not list or len(edge) != 3:
            raise ValueError("weighted edge expects two endpoints and a weight")
        u, v = (_int(i,0,n-1) for i in edge[:2])
        w = _rational(edge[2])
        if u == v or a[u][v] != 0 or w <= 0:
            raise ValueError("physical edges must be distinct, loopless and positive")
        a[u][v] = a[v][u] = w
    return n,P,m,c,a,source_b,target_b


def _anchored(a,b):
    reached = set(b)
    queue = list(b)
    for i in queue:
        for j,w in enumerate(a[i]):
            if w > 0 and j not in reached:
                reached.add(j)
                queue.append(j)
    return len(reached) == len(a)


def _obligations(P,m,c,a,b):
    obligations = []
    if min(m) <= 0:
        obligations.append("source measure is strictly positive")
    if any(sum(row) != 1 or min(row) < 0 for row in P):
        obligations.append("source rows are nonnegative and sum to one")
    if any(c[i][j] != c[j][i] for i in range(len(c)) for j in range(i)):
        obligations.append("source satisfies detailed balance")
    if not _anchored(a,b):
        obligations.append("every target component touches the boundary")
    return obligations


class _Depleted(Exception):
    pass


class _Work:
    def __init__(self,budget):
        self.remaining = self.limit = _int(budget,1,MAX_BUDGET)

    def use(self, amount=1):
        if self.remaining < amount:
            raise _Depleted
        self.remaining -= amount

    @property
    def spent(self):
        return self.limit - self.remaining


def _bridge(c,a,sb,tb,work):
    """Search a weight- and boundary-preserving correspondence, not label equality."""
    n = len(c)
    boundary_source, boundary_target = set(sb), set(tb)

    def signatures(matrix,boundary):
        basic = [(i in boundary, tuple(sorted(w for w in row if w))) for i,row in enumerate(matrix)]
        return [(signature,tuple(sorted((w,basic[j]) for j,w in enumerate(matrix[i]) if w)))
                for i,signature in enumerate(basic)]

    source, target = signatures(c,boundary_source), signatures(a,boundary_target)
    choices = [[j for j in range(n) if target[j] == source[i]] for i in range(n)]
    if any(not row for row in choices):
        return None
    order = sorted(range(n),key=lambda i:(len(choices[i]),-len(source[i][1]),i))
    assigned = {}
    seen = set()

    def visit(depth):
        if depth == n:
            return [assigned[i] for i in range(n)]
        i = order[depth]
        for j in choices[i]:
            work.use()
            if j in seen:
                continue
            good = True
            for u,v in assigned.items():
                work.use()
                if c[i][u] != a[j][v]:
                    good = False
                    break
            if not good:
                continue
            seen.add(j)
            assigned[i] = j
            found = visit(depth+1)
            if found is not None:
                return found
            del assigned[i]
            seen.remove(j)
        return None

    return visit(0)


def _extend(P,b,work):
    """Solve (I-P_II)H_I=P_IB over rationals, for all basis columns at once."""
    n = len(P)
    interior = [i for i in range(n) if i not in b]
    q = len(interior)
    w = len(b)
    mat = [[Fraction(i==j)-P[i][j] for j in interior]+[P[i][j] for j in b] for i in interior]
    for t in range(q):
        pivot = None
        for i in range(t,q):
            work.use()
            if mat[i][t] != 0:
                pivot = i
                break
        if pivot is None:
            raise AssertionError("verified anchored chain has singular interior operator")
        mat[t],mat[pivot] = mat[pivot],mat[t]
        v = mat[t][t]
        work.use(q+w-t)
        mat[t][t:] = [val/v for val in mat[t][t:]]
        for i in range(q):
            work.use()
            if i == t or mat[i][t] == 0:
                continue
            v = mat[i][t]
            work.use(q+w-t)
            mat[i][t:] = [x-v*y for x,y in zip(mat[i][t:],mat[t][t:],strict=True)]
    out = [[] for _ in range(n)]
    for i,u in enumerate(b):
        out[u] = [Fraction(i==j) for j in range(w)]
    for i,u in enumerate(interior):
        out[u] = mat[i][q:]
    return out


def _dump(f):
    return f.numerator if f.denominator == 1 else [f.numerator,f.denominator]


def verify(d, cert):
    """Independent, finite universal-law check; no search or equation solve."""
    try:
        n,P,m,c,a,sb,tb = _parse(d)
        if (
            type(cert) is not dict or set(cert) != {"scheme","scope_key","correspondence","operator"}
            or cert["scheme"] != SCHEME or cert["scope_key"] != key(d)
            or _obligations(P,m,c,a,tb)
        ):
            return "rejected"
        f = cert["correspondence"]
        if type(f) is not list or len(f) != n:
            return "rejected"
        for v in f:
            _int(v,0,n-1)
        if len(set(f)) != n or {f[i] for i in sb} != set(tb):
            return "rejected"
        if any(c[i][j] != a[f[i]][f[j]] for i in range(n) for j in range(n)):
            return "rejected"
        # Explicit target-basis coefficients. Matrix identity verifies every input,
        # including symbolic or real-valued boundary values, by linearity.
        h = _matrix(cert["operator"],len(tb),n,8192)
        for row in h:
            if any(x < 0 for x in row) or sum(row) != 1:
                return "rejected"
        for k,v in enumerate(tb):
            if h[v] != [Fraction(k==j) for j in range(len(tb))]:
                return "rejected"
        for j in range(len(tb)):
            for u in range(n):
                if u not in tb and sum(a[u][v]*(h[u][j]-h[v][j]) for v in range(n)) != 0:
                    return "rejected"
                if u not in sb and h[f[u]][j] != sum(P[u][v]*h[f[v]][j] for v in range(n)):
                    return "rejected"
        return "proved"
    except (KeyError,TypeError,ValueError,IndexError,RecursionError):
        return "rejected"


def solve(d,budget=100000):
    n,P,m,c,a,sb,tb = _parse(d)
    work = _Work(budget)
    obligations = _obligations(P,m,c,a,tb)
    if obligations:
        return dict(status="open",scope=SCOPE,obligations=obligations,work=work.spent)
    phase = "find a boundary-preserving weighted correspondence"
    try:
        f = _bridge(c,a,sb,tb,work)
        if f is None:
            return dict(status="open",scope=SCOPE,obligations=[phase],work=work.spent)
        phase = "construct the exact boundary extension operator"
        h = _extend(P,sb,work)
        src_col = {f[v]:j for j,v in enumerate(sb)}
        out = [[] for _ in range(n)]
        for u in range(n):
            out[f[u]] = [_dump(h[u][src_col[b]]) for b in tb]
        cert = dict(scheme=SCHEME,scope_key=key(d),correspondence=f,operator=out)
        if verify(d,cert) != "proved":
            raise AssertionError("constructed operator failed independent replay")
        return dict(status="proved",scope=SCOPE,certificate=cert,work=work.spent)
    except _Depleted:
        return dict(status="open",scope=SCOPE,obligations=[phase],work=work.spent)

