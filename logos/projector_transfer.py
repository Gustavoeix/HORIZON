"""Proof-carrying transfer of complex orthogonal projections to real geometry."""

from dataclasses import dataclass
from fractions import Fraction as F

from .morphe import key

FRAGMENT = "hermitian_to_real_projection"
SCHEME = "faithful_realification_projector_v1"
SCOPE = "unique Euclidean nearest point in the submitted real kernel, for every real input point"
MAX_DIM = 6
MAX_WORK = 200_000


@dataclass(frozen=True)
class G:
    """Exact Gaussian rational; multiplication by i is not floating point."""
    r: F = F(0)
    i: F = F(0)

    def __bool__(self):
        return bool(self.r or self.i)

    def __add__(self, other):
        return G(self.r + other.r, self.i + other.i)

    def __sub__(self, other):
        return G(self.r - other.r, self.i - other.i)

    def __mul__(self, other):
        return G(self.r * other.r - self.i * other.i, self.r * other.i + self.i * other.r)

    def __truediv__(self, other):
        n = other.r * other.r + other.i * other.i
        return G((self.r * other.r + self.i * other.i) / n,
                 (self.i * other.r - self.r * other.i) / n)

    def conjugate(self):
        return G(self.r,-self.i)


G0, G1, R0, R1 = G(), G(F(1)), F(0), F(1)


def _int(value,lo,hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError("integer outside supported range")
    return value


def _real(value, bits=24):
    if type(value) is int and value.bit_length() <= bits:
        return F(value)
    if (type(value) is list and len(value) == 2 and all(
        type(x) is int and x.bit_length() <= bits for x in value
    ) and value[1] > 0):
        return F(*value)
    raise ValueError("expected bounded rational")


def _complex(value, bits=24):
    if type(value) is not list or len(value) != 2:
        raise ValueError("complex entries need an explicit [real, imaginary] pair")
    return G(*(_real(v,bits) for v in value))


def _matrix(data, h, w, reader, bits=24):
    if type(data) is not list or len(data) != h:
        raise ValueError("matrix height")
    if any(type(row) is not list or len(row) != w for row in data):
        raise ValueError("matrix width")
    return [[reader(x,bits) for x in row] for row in data]


def _parse(d):
    if type(d) is not dict or set(d) != {"kind","source","target"} or d["kind"] != FRAGMENT:
        raise ValueError("projector transfer fragment")
    s,t = d["source"],d["target"]
    if type(s) is not dict or set(s) != {"kind","dimension","constraints"} or s["kind"] != "complex_hilbert_kernel":
        raise ValueError("expected a complex Hermitian kernel")
    if (type(t) is not dict or set(t) != {"kind","coordinates","constraints","claim"}
        or t["kind"] != "real_euclidean_kernel" or t["coordinates"] != "interleaved"
        or t["claim"] != "unique_nearest_feasible"
    ):
        raise ValueError("expected real Euclidean projection in interleaved coordinates")
    n = _int(s["dimension"],1,MAX_DIM)
    if type(s["constraints"]) is not list or type(t["constraints"]) is not list:
        raise ValueError("constraint matrices")
    m = _int(len(s["constraints"]),1,MAX_DIM)
    p = _int(len(t["constraints"]),1,2*MAX_DIM)
    return n,m,p,_matrix(s["constraints"],m,n,_complex),_matrix(t["constraints"],p,2*n,_real)


class _Depleted(Exception):
    pass


class _Work:
    def __init__(self, limit):
        self.limit = _int(limit,1,MAX_WORK)
        self.spent = 0

    def take(self,amount=1):
        if amount+self.spent > self.limit:
            raise _Depleted
        self.spent += amount


def _transpose(a):
    return list(map(list,zip(*a,strict=True)))


def _star(a):
    return [[x.conjugate() for x in row] for row in _transpose(a)]


def _zeros(h,w,z):
    return [[z]*w for _ in range(h)]


def _identity(n,z,o):
    return [[o if i==j else z for j in range(n)] for i in range(n)]


def _mult(a,b,z,work=None):
    if work:
        work.take(len(a)*len(b)*len(b[0]))
    bt = _transpose(b)
    return [[sum((x*y for x,y in zip(row,col,strict=True)),z)
             for col in bt] for row in a]


def _sub(a,b):
    return [[x-y for x,y in zip(row,other,strict=True)] for row,other in zip(a,b,strict=True)]


def _rho(a):
    out = []
    for row in a:
        top,bottom = [],[]
        for g in row:
            top.extend((g.r,-g.i))
            bottom.extend((g.i,g.r))
        out.extend((top,bottom))
    return out


def _rref(a,z,o,work):
    """Return row-reduced form, exact row provenance, and pivot columns."""
    h,w = len(a),len(a[0])
    r = [row.copy() for row in a]
    E = _identity(h,z,o)
    pivots = []
    for j in range(w):
        t = len(pivots)
        if t == h:
            break
        k = None
        for i in range(t,h):
            work.take()
            if r[i][j]:
                k = i
                break
        if k is None:
            continue
        pivots.append(j)
        r[t],r[k] = r[k],r[t]
        E[t],E[k] = E[k],E[t]
        d = r[t][j]
        work.take(w+h)
        r[t] = [x/d for x in r[t]]
        E[t] = [x/d for x in E[t]]
        for i in range(h):
            work.take()
            c = r[i][j]
            if i == t or not c:
                continue
            work.take(w+h)
            r[i] = [x-c*y for x,y in zip(r[i],r[t],strict=True)]
            E[i] = [x-c*y for x,y in zip(E[i],E[t],strict=True)]
    return r,E,pivots


def _row_witness(left,right,work):
    """Find L=B R, or exhibit x with R x=0 and a nonzero row of L x."""
    r,E,pivots = _rref(right,R0,R1,work)
    out = []
    width = len(right[0])
    for i,row in enumerate(left):
        v = row.copy()
        coeff = [R0]*len(right)
        for k,j in enumerate(pivots):
            a = v[j]
            if a:
                work.take(width+len(right))
                v = [x-a*y for x,y in zip(v,r[k],strict=True)]
                coeff = [x+a*y for x,y in zip(coeff,E[k],strict=True)]
        if any(v):
            free = next(k for k,x in enumerate(v) if x)
            x = [R0]*width
            x[free] = R1
            for k,j in enumerate(pivots):
                x[j] = -r[k][free]
            # Verify witness against original rows, not the reduction.
            vec = [[a] for a in x]
            if _mult(right,vec,R0,work) != _zeros(len(right),1,R0) or not _mult([row],vec,R0,work)[0][0]:
                raise AssertionError("invalid row-space obstruction")
            return None,dict(row=i,nullspace_vector=[_dump(a) for a in x])
        out.append(coeff)
    return out,None


def _project(A,n,m,work):
    basis,E,pivots = _rref(A,G0,G1,work)
    rank = len(pivots)
    if not rank:
        return _identity(n,G0,G1),_zeros(n,m,G0)
    basis,E = basis[:rank],E[:rank]
    Bstar = _star(basis)
    gram = _mult(basis,Bstar,G0,work)
    reduced,inverse,_ = _rref(gram,G0,G1,work)
    if reduced != _identity(rank,G0,G1):
        raise AssertionError("independent complex rows must have nonsingular Gram matrix")
    M = _mult(_mult(Bstar,inverse,G0,work),E,G0,work)
    P = _sub(_identity(n,G0,G1),_mult(M,A,G0,work))
    return P,M


def _dump(a):
    if type(a) is G:
        return [_dump(a.r),_dump(a.i)]
    return a.numerator if a.denominator == 1 else [a.numerator,a.denominator]


def _wire_mat(a):
    return [[_dump(x) for x in row] for row in a]


def verify(d, certificate):
    """Numerical-free replay of formal operator identities; no proof search."""
    try:
        n,m,p,A,C = _parse(d)
        expected = {"scheme","scope_key","source_projection","source_normal",
                    "target_projection","target_from_source","source_from_target"}
        if (type(certificate) is not dict or set(certificate) != expected
            or certificate["scheme"] != SCHEME or certificate["scope_key"] != key(d)):
            return "rejected"
        P = _matrix(certificate["source_projection"],n,n,_complex,8192)
        M = _matrix(certificate["source_normal"],n,m,_complex,8192)
        Q = _matrix(certificate["target_projection"],2*n,2*n,_real,8192)
        U = _matrix(certificate["target_from_source"],p,2*m,_real,8192)
        V = _matrix(certificate["source_from_target"],2*m,p,_real,8192)
        A_to_real = _rho(A)
        I = _identity(n,G0,G1)
        J = _identity(2*n,R0,R1)
        if P != _star(P) or P != _mult(P,P,G0) or _mult(A,P,G0) != _zeros(m,n,G0):
            return "rejected"
        if _sub(I,P) != _mult(M,A,G0):
            return "rejected"
        if Q != _rho(P) or C != _mult(U,A_to_real,R0) or A_to_real != _mult(V,C,R0):
            return "rejected"
        if Q != _transpose(Q) or Q != _mult(Q,Q,R0) or _mult(C,Q,R0) != _zeros(p,2*n,R0):
            return "rejected"
        if _sub(J,Q) != _mult(_mult(_rho(M),V,R0),C,R0):
            return "rejected"
        return "proved"
    except (KeyError,TypeError,ValueError,IndexError,ZeroDivisionError,RecursionError):
        return "rejected"


def solve(d,budget=50_000):
    n,m,p,A,C = _parse(d)
    work = _Work(budget)
    phase = "derive both containment maps for the real constraint row spaces"
    try:
        X = _rho(A)
        U,obs = _row_witness(C,X,work)
        direction = "complex_feasible_not_real_feasible"
        if obs is None:
            V,obs = _row_witness(X,C,work)
            direction = "real_feasible_not_complex_feasible"
        if obs is not None:
            return dict(status="open",scope=SCOPE,work=work.spent,obligations=[
                "the submitted real and complex descriptions must have the same feasible set"],
                obstruction=dict(obs,direction=direction))
        phase = "construct the Hermitian projection and its normal-space factorization"
        P,M = _project(A,n,m,work)
        cert = dict(scheme=SCHEME,scope_key=key(d),
                    source_projection=_wire_mat(P),source_normal=_wire_mat(M),
                    target_projection=_wire_mat(_rho(P)),target_from_source=_wire_mat(U),
                    source_from_target=_wire_mat(V))
        if verify(d,cert) != "proved":
            raise AssertionError("constructed projector failed independent replay")
        return dict(status="proved",scope=SCOPE,work=work.spent,certificate=cert)
    except _Depleted:
        return dict(status="open",scope=SCOPE,work=work.spent,obligations=[phase])

