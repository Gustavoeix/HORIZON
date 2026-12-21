"""Exact enclosures for two elementary real-series fragments.

No complex arguments, nonintegral exponents, prime search or symbolic L-functions.
The trusted mathematical rules are the convex integral bounds and Abel summation.
"""
from fractions import Fraction as Q
from math import lcm

from .morphe import key

ZETA = "real_zeta"
PERIODIC = "periodic_zero_mean"
SCHEME = "analytic37_real_enclosure_v1"
MAX_N, MAX_S, MAX_PERIOD, MAX_AMPLITUDE = 512, 10, 32, 10_000
MAX_CERT_BITS = 13_000
SCOPE = {
    ZETA:"certified enclosure for this real zeta value at an integer exponent greater than one",
    PERIODIC:"certified enclosure for this real periodic zero-mean series",
}
RULE = {ZETA:"convex_midpoint_trapezoid",PERIODIC:"double_abel_zero_mean"}


def _int(v, lo, hi):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError("integer outside the real enclosure fragment")
    return v


def _read(d):
    if type(d) is not dict or type(d.get("kind")) is not str or d["kind"] not in SCOPE:
        raise ValueError("real series kind")
    kind=d["kind"]
    fields={"kind","exponent","cutoff"}
    if kind==PERIODIC:
        fields.add("coefficients")
    if set(d)!=fields:
        raise ValueError("expected only the fields of one real series fragment")
    s=_int(d["exponent"],2 if kind==ZETA else 1,MAX_S)
    n=_int(d["cutoff"],1,MAX_N)
    if kind==ZETA:
        return kind,s,n,()
    a=d["coefficients"]
    if type(a) is not list or not 1<=len(a)<=MAX_PERIOD:
        raise ValueError("bounded nonempty integer period")
    a=tuple(_int(x,-MAX_AMPLITUDE,MAX_AMPLITUDE) for x in a)
    if sum(a):
        raise ValueError("the period must have zero mean")
    return kind,s,n,a


def _pair(q):
    return [q.numerator,q.denominator]


def _rat(v):
    if type(v) is not list or len(v)!=2 or any(
            type(x) is not int or x.bit_length()>MAX_CERT_BITS for x in v) or v[1]<=0:
        raise ValueError("bounded exact rational pair required")
    q=Q(*v)
    if _pair(q)!=v:
        raise ValueError("noncanonical rational pair")
    return q


def _bounds(v):
    if type(v) is not list or len(v)!=2:
        raise ValueError("expected two rational endpoints")
    lo,hi=map(_rat,v)
    if lo>hi:
        raise ValueError("reversed endpoints")
    return lo,hi


def _zeta_prefix_tail(s,n):
    prefix=sum((Q(1,k**s) for k in range(1,n+1)),Q(0))
    trap=Q(1,(s-1)*(n+1)**(s-1))+Q(1,2*(n+1)**s)
    mid=Q(2**(s-1),(s-1)*(2*n+1)**(s-1))
    return prefix,(trap,mid)


def _periodic_prefix_tail(s,n,a):
    p=len(a)
    prefix=sum((Q(a[(k-1)%p],k**s) for k in range(1,n+1)),Q(0))
    # a[n % p] is the first coefficient strictly beyond the cutoff.
    rot=a[n%p:]+a[:n%p]
    primitive=[]
    t=0
    for coefficient in rot:
        t+=coefficient
        primitive.append(t)
    center=Q(sum(primitive),p)
    c=Q(0)
    second=[]
    for value in primitive:
        c+=value-center
        second.append(c)
    w=Q(1,(n+1)**s)
    difference=w-Q(1,(n+2)**s)
    lo=max(min(primitive)*w,center*w+min(second)*difference)
    hi=min(max(primitive)*w,center*w+max(second)*difference)
    return prefix,(lo,hi)


def _oracle_prefix(s,n,a):
    # Unlike the producer, obtain a single exact common denominator then
    # accumulate integral scaled terms; there is no fractional term addition.
    denominator=lcm(*range(1,n+1))**s
    num=0
    if not a:
        num=sum(denominator//k**s for k in range(1,n+1))
    else:
        for phase,coefficient in enumerate(a,start=1):
            num+=coefficient*sum(denominator//k**s for k in range(phase,n+1,len(a)))
    return Q(num,denominator)


def _oracle_tail(kind,s,n,a):
    if kind==ZETA:
        m=n+1
        lower=Q(2*m+s-1,2*(s-1)*m**s)
        upper=Q(1,s-1)*Q(1,Q(n)+Q(1,2))**(s-1)
        return lower,upper
    # Independent triangular-convolution formula for the second primitive.
    p=len(a)
    samples=tuple(a[(n+j)%p] for j in range(p))
    center=Q(sum((p-j)*v for j,v in enumerate(samples)),p)
    levels=[sum(samples[:j]) for j in range(1,p+1)]
    levels2=[Q(sum((i-j)*samples[j] for j in range(i)))-i*center for i in range(1,p+1)]
    left,right=(n+1)**s,(n+2)**s
    residual_weight=Q(right-left,left*right)
    return (max(Q(min(levels),left),center/left+min(levels2)*residual_weight),
            min(Q(max(levels),left),center/left+max(levels2)*residual_weight))


def verify(spec,cert):
    """Replay exact arithmetic against the input and the named real bound rule."""
    try:
        kind,s,n,a=_read(spec)
        if (type(cert) is not dict or set(cert)!={"scheme","scope_key","rule","partial_sum","tail","interval"}
            or cert["scheme"]!=SCHEME or cert["scope_key"]!=key(spec) or cert["rule"]!=RULE[kind]):
            return "rejected"
        prefix=_rat(cert["partial_sum"])
        lo,hi=_bounds(cert["tail"])
        enclosure=_bounds(cert["interval"])
        if (prefix!=_oracle_prefix(s,n,a) or (lo,hi)!=_oracle_tail(kind,s,n,a)
            or enclosure!=(prefix+lo,prefix+hi)):
            return "rejected"
        return "proved"
    except (TypeError,ValueError,KeyError,IndexError,OverflowError):
        return "rejected"


def solve(spec,budget=100_000):
    """Compute a replayed rational interval, or leave the claim open at the cap."""
    kind,s,n,a=_read(spec)
    _int(budget,1,100_000)
    # Nominal bounded term work; includes a conservative quadratic charge for
    # independent recomputation of the small-period primitive, not hardware time.
    p=len(a)
    work=2*n+3*p*p+8
    if work>budget:
        return dict(status="open",scope=SCOPE[kind],work=0,required_work=work)
    prefix,(lo,hi)=_zeta_prefix_tail(s,n) if not a else _periodic_prefix_tail(s,n,a)
    cert=dict(scheme=SCHEME,scope_key=key(spec),rule=RULE[kind],partial_sum=_pair(prefix),
              tail=[_pair(lo),_pair(hi)],interval=[_pair(prefix+lo),_pair(prefix+hi)])
    if verify(spec,cert)!="proved":
        raise AssertionError("independent real-series arithmetic replay failed")
    return dict(status="proved",scope=SCOPE[kind],work=work,certificate=cert)
