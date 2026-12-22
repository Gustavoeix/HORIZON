"""Exact real quadratic positivity. The constructor and checker use separate algorithms."""
from fractions import Fraction as F
from math import gcd, lcm

from .ir import digest

KIND = "quadratic_nonnegative"


def need(ok):
    if not ok:
        raise ValueError("invalid quadratic contract or witness")


def matrix(p):
    need(type(p) is dict and set(p) == {"kind","matrix"} and p["kind"] == KIND)
    a = p["matrix"]
    need(type(a) is list and 1 <= len(a) <= 32)
    for row in a:
        need(type(row) is list and len(row) == len(a))
        need(all(type(x) is int and abs(x) <= 10**9 for x in row))
    need(all(a[i][j] == a[j][i] for i in range(len(a)) for j in range(i)))
    return a


def primitive(row):
    scale = lcm(*(x.denominator for x in row))
    ints = [int(x*scale) for x in row]
    g = gcd(*ints) or 1
    return [x//g for x in ints], F(g, scale)


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def discover(problem, *, budget):
    used = 0
    try:
        # Fraction-free symmetric elimination. The exact residual is a/scale.
        a = matrix(problem)
        scale = 1
        n = len(a)
        indices = range(n)
        pivots, squares = [], []
        while True:
            if used >= budget:
                return dict(work=used, certificate=None, reason="pivot budget")
            used += 1
            active = [i for i in indices if any(a[i])]
            if not active:
                receipt = dict(squares=squares, pivots=pivots)
                break
            bad = next((i for i in active if a[i][i] <= 0), None)
            if bad is not None:
                x = [F(0)]*n
                x[bad] = F(1)
                if not a[bad][bad]:
                    j = next(j for j in indices if a[bad][j])
                    x[j] = F(1)
                    x[bad] = F(-abs(a[j][j])-1,2*a[bad][j])
                # Lift a negative direction through the eliminated coordinates.
                for i, (_, _, v) in reversed(list(zip(pivots,squares))):
                    x[i] -= F(dot(v,x),v[i])
                receipt = dict(counterexample=primitive(x)[0])
                break
            i = min(active, key=lambda j: (sum(map(bool,a[j])), a[j][j]))
            row = a[i]
            g = gcd(*row)
            v = [t//g for t in row]
            weight = F(g*g, scale*row[i])
            squares.append([weight.numerator, weight.denominator, v])
            pivots.append(i)
            pivot = row[i]
            a = [[(pivot*t-y*z)//scale for t,z in zip(line,row)] for line,y in zip(a,row)]
            scale = pivot
        receipt["contract"] = digest(problem)
        return dict(work=used, certificate=receipt)
    except (ValueError, TypeError, KeyError) as exc:
        return dict(work=used, certificate=None, reason=str(exc))


def verify(problem, c):
    """Reconstruct all coefficients and check a rank lower bound by a minor."""
    try:
        a = matrix(problem)
        n = len(a)
        need(type(c) is dict and c.get("contract") == digest(problem))
        def integer(x):
            return type(x) is int and x.bit_length() <= 2048
        def vector(v):
            need(type(v) is list and len(v) == n and all(map(integer,v)))
        if set(c) == {"contract","counterexample"}:
            x = c["counterexample"]
            vector(x)
            value = sum(t*dot(row,x) for t,row in zip(x,a))
            need(value < 0)
            return dict(accepted=True, polarity="refutation", work=1,
                        value=value, scope="integer witness with x^T A x < 0")
        need(set(c) == {"contract","squares","pivots"})
        terms, ids = c["squares"], c["pivots"]
        need(type(terms) is list and type(ids) is list and len(terms) <= 512)
        need(all(type(i) is int and 0 <= i < n for i in ids))
        need(len(set(ids)) == len(ids) <= len(terms))
        scale = 1
        for term in terms:
            need(type(term) is list and len(term) == 3)
            num,den,v = term
            vector(v)
            need(integer(num) and integer(den) and num > 0 and den > 0)
            scale = lcm(scale,den)
            need(scale.bit_length() <= 65536)
        gram = [[0]*n for _ in range(n)]
        for num,den,v in terms:
            weight = num*(scale//den)
            support = [(i,b) for i,b in enumerate(v) if b]
            for i,b in support:
                for j,d in support:
                    gram[i][j] += weight*b*d
        need(all(x == scale*y for left,right in zip(gram,a) for x,y in zip(left,right)))
        # An invertible triangular minor in the coefficient vectors proves
        # rank >= len(ids) because all weights are strictly positive.
        for k,i in enumerate(ids):
            v = terms[k][2]
            need(v[i] and all(v[j]==0 for j in ids[:k]))
        return dict(accepted=True, polarity="proof", work=len(terms)+1,
                    lower_bound=len(ids), minimum=len(ids)==len(terms),
                    scope="all real vectors, counting positive weighted squares of linear forms")
    except (TypeError, ValueError, KeyError, ArithmeticError):
        return dict(accepted=False)


def sharpen(a, squares, direction):
    """Find the best c in x'Ax >= c(d'x)^2 by dual coordinates.

    Returns an integral matrix for the residual and a vector attaining equality.
    The caller must recheck positivity and the nontrivial contact independently.
    """
    n = len(a)
    residual = list(map(F,direction))
    data = []
    for num,den,v in squares:
        # Earlier pivot columns are zero. Choose an independent column by
        # recovering the triangular order from the remaining rows.
        later = squares[len(data)+1:]
        i = next(i for i in range(n) if v[i] and all(not r[2][i] for r in later))
        coeff = residual[i]/v[i]
        residual = [b-coeff*t for b,t in zip(residual,v)]
        data.append((i,v,coeff/F(num,den),coeff))
    x = [F(0)]*n
    if any(residual):
        x[next(j for j,t in enumerate(residual) if t)] = F(1)
        c = F(0)
    else:
        c = 1/sum(t*s for _,_,t,s in data)
    for i,v,t,_ in reversed(data):
        x[i] += ((t if c else 0)-dot(v,x))/v[i]
    contact = primitive(x)[0]
    b = [[c.denominator*y-c.numerator*direction[i]*direction[j]
          for j,y in enumerate(row)] for i,row in enumerate(a)]
    return b, [c.numerator,c.denominator], contact


def base(p):
    need(type(p) is dict and set(p) == {"kind","matrix","direction"}
         and p["kind"] == "quadratic_sharp")
    a = matrix(dict(kind=KIND,matrix=p["matrix"]))
    d = p["direction"]
    need(type(d) is list and len(d) == len(a) and any(d)
         and all(type(t) is int and abs(t) <= 1000 for t in d))
    return a,d


def discover_bound(problem, *, budget):
    """Compute the optimal real coefficient for a PSD input and a nonzero direction."""
    spent = 0
    try:
        a,d = base(problem)
        initial = discover(dict(kind=KIND,matrix=a),budget=budget)
        spent = initial["work"]
        first = initial["certificate"] or {}
        if "squares" not in first:
            return dict(work=spent,certificate=None,reason="positive input required or insufficient budget")
        b,c,x = sharpen(a,first["squares"],d)
        residual = discover(dict(kind=KIND,matrix=b),budget=budget-spent)
        spent += residual["work"]
        if residual["certificate"]:
            return dict(work=spent,certificate=dict(contract=digest(problem),coefficient=c,
                        contact=x,residual=residual["certificate"]))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        pass
    return dict(work=spent,certificate=None,reason="outside bounded sharp search or budget")


def verify_bound(p,c):
    try:
        a,d = base(p)
        need(type(c) is dict and set(c)=={"contract","coefficient","contact","residual"}
             and c["contract"] == digest(p))
        pair,x = c["coefficient"],c["contact"]
        need(type(pair) is list and len(pair)==2 and type(x) is list and len(x)==len(a))
        need(all(type(z) is int and z.bit_length() <= 2048 for z in pair+x))
        u,v = pair
        need(u >= 0 and v > 0 and gcd(u,v)==1 and dot(d,x)!=0)
        need(v*sum(t*dot(row,x) for t,row in zip(x,a)) == u*dot(d,x)**2)
        residual = [[v*t-u*r*s for t,s in zip(row,d)] for row,r in zip(a,d)]
        verdict = verify(dict(kind=KIND,matrix=residual),c["residual"])
        need(verdict.get("accepted") and verdict.get("polarity")=="proof")
        return dict(accepted=True,polarity="proof",work=verdict["work"]+1,
                    scope="largest c with x^T A x >= c (d^T x)^2 for all real x")
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return dict(accepted=False)
