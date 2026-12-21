"""Exact spectral certificates for radial heat on a finite hypercube."""

from fractions import Fraction
from itertools import combinations_with_replacement
from math import comb

from .morphe import key

_MAX_DIMENSION = 32
_MAX_STEPS = 64
_INPUT_BITS = 64
_ANSWER_BITS = 8192
_SCOPE = "radial lazy heat on the exact submitted finite hypercube"
_FIELDS = frozenset(("schema","instance","basis","eigenvalues","coefficients","heat",
                     "mean","initial_energy","final_energy","initial_variance","final_variance",
                     "variance_bound","variance_factor","first_nonconstant_mode","attains_bound"))


def _rat(x, bits):
    if type(x) is int and x.bit_length() <= bits:
        return Fraction(x)
    if (isinstance(x, (list, tuple)) and len(x) == 2
        and type(x[0]) is int and type(x[1]) is int and x[1] > 0
        and max(x[0].bit_length(),x[1].bit_length()) <= bits):
        return Fraction(*x)
    raise ValueError("an exact bounded rational is required")


def _pair(x):
    y = Fraction(x)
    return [y.numerator, y.denominator]


def _read(spec):
    if not isinstance(spec, dict) or set(spec) != {"dimension", "profile", "steps"}:
        raise ValueError("supply a dimension, radial heat profile and step count")
    d, t = spec["dimension"], spec["steps"]
    raw = spec["profile"]
    if type(d) is not int or not 1 <= d <= _MAX_DIMENSION:
        raise ValueError("radial heat dimension")
    if type(t) is not int or not 0 <= t <= _MAX_STEPS:
        raise ValueError("radial heat time")
    if not isinstance(raw,(list,tuple)) or len(raw)!=d+1:
        raise ValueError("one radial temperature per weight layer is required")
    f=tuple(_rat(x,_INPUT_BITS) for x in raw)
    if any(x<0 for x in f):
        raise ValueError("temperatures must be nonnegative")
    return d,f,t


def _identity(d, f, t):
    return key(["radial-heat-37", d, list(map(_pair,f)), t])


def _step(f,d):
    return [Fraction(1,2)*f[j]
            + (Fraction(j,2*d)*f[j-1] if j else 0)
            + (Fraction(d-j,2*d)*f[j+1] if j<d else 0)
            for j in range(d+1)]


def _binomial_basis(d):
    # Coefficients of (1-u)^j (1+u)^(d-j), generated directly.
    return [[sum((-1)**r * comb(j,r) * comb(d-j,m-r)
                 for r in range(max(0,m-d+j),min(j,m)+1))
             for j in range(d+1)]
            for m in range(d+1)]


def _eigenvalues(d):
    return [Fraction(d-m,d) for m in range(d+1)]


def _coefficients(weights,table,f,d):
    return [sum(w*y*k for w,y,k in zip(weights,f,row,strict=True))
            / ((1 << d)*weights[m])
            for m,row in enumerate(table)]


def _work(d,t):
    # Conservative logical allowance, not wall time. Covers the cubic mode
    # construction/check, quadratic transforms and linear physical updates.
    n=d+1
    return 2*n**3+5*n*n+t*n


def _stats(weights,a,decay,t):
    masses=[w*x*x for w,x in zip(weights,a,strict=True)]
    powered=[z**(2*t) for z in decay]
    j=next((i for i in range(1,len(a)) if a[i]),None)
    factor=powered[j] if j is not None else Fraction(0)
    e0=sum(masses)
    e1=sum(w*z for w,z in zip(masses,powered,strict=True))
    v0=sum(masses[1:]);v1=sum(w*z for w,z in zip(masses[1:],powered[1:],strict=True))
    cap=v0*factor
    return dict(mean=_pair(a[0]),initial_energy=_pair(e0),final_energy=_pair(e1),
                initial_variance=_pair(v0),final_variance=_pair(v1),variance_bound=_pair(cap),
                variance_factor=_pair(factor),first_nonconstant_mode=j,attains_bound=(v1==cap))


def solve(spec,budget=100000):
    """Solve only the declared physical radial model; no arbitrary cube function."""
    if type(budget) is not int or not 1<=budget<=100000:
        raise ValueError("radial Fourier budget")
    d,f,t=_read(spec)
    required=_work(d,t)
    if budget<required:
        return dict(status="open",scope=_SCOPE,spent=0,required=required,
                    reason="allowance below the conservative exact operation bound")
    weights=[comb(d,j) for j in range(d+1)]
    table=_binomial_basis(d)
    decay=_eigenvalues(d)
    a=_coefficients(weights,table,f,d)
    at=[x*z**t for x,z in zip(a,decay,strict=True)]
    evolved=[sum(x*row[j] for x,row in zip(at,table,strict=True)) for j in range(d+1)]
    cert=dict(schema=1,instance=_identity(d,f,t),basis=table,eigenvalues=list(map(_pair,decay)),
              coefficients=list(map(_pair,a)),heat=list(map(_pair,evolved)),**_stats(weights,a,decay,t))
    if verify(spec,cert)!="proved":
        raise AssertionError("radial heat certificate failed its independent replay")
    return dict(status="proved",scope=_SCOPE,spent=required,certificate=cert,
                variance_bound=cert["variance_bound"],
                final_variance=cert["final_variance"],attains_bound=cert["attains_bound"])


def _vector(raw,n):
    if not isinstance(raw,(list,tuple)) or len(raw)!=n:
        raise ValueError("certificate vector length")
    return [_rat(x,_ANSWER_BITS) for x in raw]


def _table(raw,n):
    if not isinstance(raw,(list,tuple)) or len(raw)!=n:
        raise ValueError("basis dimensions")
    for r in raw:
        if (not isinstance(r,(list,tuple)) or len(r)!=n
            or any(type(v) is not int or v.bit_length()>n for v in r)):
            raise ValueError("basis entries")
    return raw


def verify(spec,certificate):
    """Replay by recurrence, weighted inner products and real-space diffusion."""
    try:
        d,f,t=_read(spec)
        c=certificate
        if (not isinstance(c,dict) or c.keys()!=_FIELDS or type(c.get("schema")) is not int
            or c["schema"]!=1 or c.get("instance")!=_identity(d,f,t)):
            return "rejected"
        n=d+1; mass=1 << d
        rows=_table(c["basis"],n)
        eig=_vector(c["eigenvalues"],n)
        weights=[comb(d,j) for j in range(n)]
        if eig!=_eigenvalues(d):
            return "rejected"
        for j in range(n):
            x=d-2*j
            # Independent polynomial recurrence from the generating function.
            if rows[0][j]!=1 or rows[1][j]!=x:
                return "rejected"
            for m in range(1,d):
                if (m+1)*rows[m+1][j]!=x*rows[m][j]-(d-m+1)*rows[m-1][j]:
                    return "rejected"
        for p,q in combinations_with_replacement(range(n),2):
            total=sum(w*u*v for w,u,v in zip(weights,rows[p],rows[q],strict=True))
            if total!=(mass*weights[p] if p==q else 0):
                return "rejected"
        for i,row in enumerate(rows):
            if any(v!=eig[i]*x for v,x in zip(_step(row,d),row,strict=True)):
                return "rejected"
        coeff=_vector(c["coefficients"],n)
        heat=_vector(c["heat"],n)
        actual=list(f)
        for _ in range(t):
            actual=_step(actual,d)
        if heat!=actual:
            return "rejected"
        for j in range(n):
            if (sum(x*row[j] for x,row in zip(coeff,rows,strict=True))!=f[j]
                or sum(x*z**t*row[j] for x,z,row in zip(coeff,eig,rows,strict=True))!=actual[j]):
                return "rejected"
        # Reconstruct both moments in physical space, rather than trusting
        # the spectral sum that produced the certificate.
        mean=sum(w*y for w,y in zip(weights,f,strict=True))/mass
        if (mean!=coeff[0] or sum(w*y for w,y in zip(weights,actual,strict=True))/mass!=mean
            or any(not min(f)<=x<=max(f) for x in actual)):
            return "rejected"
        e0=sum(w*x*x for w,x in zip(weights,f,strict=True))/mass
        e1=sum(w*x*x for w,x in zip(weights,actual,strict=True))/mass
        v0=e0-mean**2;v1=e1-mean**2
        stats=_stats(weights,coeff,eig,t)
        target=dict(mean=mean,initial_energy=e0,final_energy=e1,initial_variance=v0,final_variance=v1)
        if any(_rat(stats[k],_ANSWER_BITS)!=v for k,v in target.items()):
            return "rejected"
        if any(_rat(c[k],_ANSWER_BITS)!=_rat(stats[k],_ANSWER_BITS)
               for k in (*target,"variance_factor","variance_bound")):
            return "rejected"
        first=c.get("first_nonconstant_mode")
        if ((first is not None and type(first) is not int) or first!=stats["first_nonconstant_mode"]
            or type(c.get("attains_bound")) is not bool or c["attains_bound"]!=stats["attains_bound"]
            or v1>_rat(stats["variance_bound"],_ANSWER_BITS)):
            return "rejected"
        return "proved"
    except (ValueError,TypeError,IndexError,KeyError,RecursionError):
        return "rejected"
