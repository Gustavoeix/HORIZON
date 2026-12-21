"""Small exact LPs with independent weak-duality replay."""
from fractions import Fraction as F
from itertools import combinations


def _r(x, limit):
    if type(x) is int and x.bit_length() <= limit:
        return F(x)
    if (type(x) is list and len(x) == 2 and all(type(t) is int and t.bit_length() <= limit for t in x)
            and x[1] > 0):
        return F(*x)
    raise ValueError("expected an exact bounded rational")


def _vec(xs, n, lim):
    if type(xs) is not list or len(xs) != n:
        raise ValueError("rational vector dimension")
    return tuple(_r(x,lim) for x in xs)


def _read(spec):
    if type(spec) is not dict or set(spec) != {"objective","lower","upper","rows"}:
        raise ValueError("objective, finite box and rows are required")
    cs = spec["objective"]
    if type(cs) is not list or not 1 <= len(cs) <= 5:
        raise ValueError("LP uses 1..5 variables")
    n = len(cs)
    lo,hi = _vec(spec["lower"],n,24),_vec(spec["upper"],n,24)
    if any(a > b for a,b in zip(lo,hi)):
        raise ValueError("inconsistent variable bounds")
    c = _vec(cs,n,24)
    if type(spec["rows"]) is not list or len(spec["rows"]) > 24:
        raise ValueError("LP row limit")
    A,b=[],[]
    for row in spec["rows"]:
        if type(row) is not dict or set(row)!={"a","b"}:
            raise ValueError("row requires a, b for a·x≤b")
        A.append(_vec(row["a"],n,24)); b.append(_r(row["b"],24))
    for j in range(n):
        A.append(tuple(F(i == j) for i in range(n))); b.append(hi[j])
        A.append(tuple(F(-(i == j)) for i in range(n))); b.append(-lo[j])
    return c,A,b


def _dot(a,b):
    return sum((x*y for x,y in zip(a,b)),F(0))


def _solve_square(matrix, rhs):
    n=len(rhs)
    m=[list(row)+[value] for row,value in zip(matrix,rhs)]
    for j in range(n):
        k=next((i for i in range(j,n) if m[i][j]),None)
        if k is None:
            return None
        m[j],m[k]=m[k],m[j]
        value=m[j][j]
        m[j]=[e/value for e in m[j]]
        for i in range(n):
            if i != j and (a:=m[i][j]):
                m[i]=[x-a*y for x,y in zip(m[i], m[j])]
    return tuple(row[-1] for row in m)


def _wire(q):
    return [q.numerator,q.denominator]


def solve(spec,budget=100000):
    c,A,b=_read(spec)
    if type(budget) is not int or not 1<=budget<=100000:
        raise ValueError("LP active-set probe budget")
    n=len(c)
    spent=0
    for I in combinations(range(len(A)),n):
        if spent==budget:
            return dict(status="open",probes=spent,reason="active-set probe budget")
        spent+=1
        B=[A[i] for i in I]
        x=_solve_square(B,[b[i] for i in I])
        if x is None or any(_dot(row,x)>v for row,v in zip(A,b)):
            continue
        u=_solve_square(tuple(zip(*B)),c)
        if u is None or any(q<0 for q in u):
            continue
        z=[F(0)]*len(A)
        for i,v in zip(I,u): z[i]=v
        cert=dict(point=list(map(_wire,x)),multipliers=list(map(_wire,z)),value=_wire(_dot(c,x)))
        if verify(spec,cert)!="proved":
            raise AssertionError("exact primal-dual replay failed")
        return dict(status="proved",probes=spent,certificate=cert,scope="maximum of the submitted bounded rational linear program")
    return dict(status="open",probes=spent,reason="no certified primal-dual active set; infeasibility not certified")


def verify(spec,cert):
    c,A,b=_read(spec)
    try:
        if type(cert) is not dict or set(cert)!={"point","multipliers","value"}:
            return "rejected"
        x=_vec(cert["point"],len(c),1024)
        y=_vec(cert["multipliers"],len(A),1024)
        v=_r(cert["value"],1024)
        if (any(q<0 for q in y) or any(_dot(row,x)>z for row,z in zip(A,b))
            or any(_dot(col,y)!=q for col,q in zip(zip(*A),c))
            or _dot(c,x)!=v or _dot(b,y)!=v):
            return "rejected"
    except (ValueError,TypeError):
        return "rejected"
    return "proved"
