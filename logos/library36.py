"""An executable, certificate-checked asymmetric local lemma for Boolean patterns.

Moser--Tardos variable model: independent dyadic Boolean variables and
forbidden conjunctive patterns. Search discovers rational event weights,
then resamples violated scopes. Replay derives the exact inequalities
from the original event data and tests the constructed assignment.
"""
from fractions import Fraction
from math import prod
from random import Random

from .morphe import key

SCHEMA = "asymmetric_local_lemma_v1"
MAX_VARIABLES = 96
MAX_EVENTS = 128
MAX_SCOPE = 16
GRID = 4096
MAX_BUDGET = 300000


class _Limit(Exception):
    pass


class _Work:
    def __init__(self,n):
        if type(n) is not int or not 0<=n<=MAX_BUDGET:
            raise ValueError("local-lemma work must be 0..300000")
        self.n, self.used=n,0

    def take(self,n=1):
        if self.used+n>self.n:
            raise _Limit
        self.used+=n


def _int(a,lo,hi):
    return type(a) is int and lo<=a<=hi


def _parse(spec):
    if type(spec) is not dict or set(spec)!={"biases","forbidden"}:
        raise ValueError("independent dyadic biases and forbidden patterns required")
    a,b=(spec[k] for k in ("biases","forbidden"))
    if type(a) is not list or not 1<=len(a)<=MAX_VARIABLES or type(b) is not list or not 1<=len(b)<=MAX_EVENTS:
        raise ValueError("variable or event bound")
    biases=[]
    for pair in a:
        if (type(pair) is not list or len(pair)!=2 or not _int(pair[1],2,GRID)
                or not _int(pair[0],1,pair[1]-1) or pair[1]&(pair[1]-1)):
            raise ValueError("nondegenerate dyadic probability required")
        biases.append(tuple(pair))
    events=[]; seen=set()
    for pattern in b:
        if type(pattern) is not list or not 1<=len(pattern)<=MAX_SCOPE:
            raise ValueError("event scope bound")
        scope={}
        for literal in pattern:
            if (type(literal) is not list or len(literal)!=2
                    or not _int(literal[0],0,len(a)-1) or not _int(literal[1],0,1)):
                raise ValueError("invalid variable or bit in event")
            j,v=literal
            if j in scope:
                raise ValueError("repeated variable in a conjunctive event")
            scope[j]=v
        t=tuple(sorted(scope.items()))
        if t in seen:
            raise ValueError("duplicate event")
        seen.add(t);events.append(t)
    return biases,events,key(spec)


def _ratio(x):
    return [x.numerator,x.denominator]


def _incidence(events,n,work):
    usage=[set() for _ in range(n)]
    for i,t in enumerate(events):
        work.take(len(t))
        for j,_ in t:
            usage[j].add(i)
    adjacency=[]
    for i,t in enumerate(events):
        work.take(1+sum(len(usage[j]) for j,_ in t))
        adjacency.append(tuple(sorted(set().union(*(usage[j] for j,_ in t))-{i})))
    return usage,adjacency


def _hypothesize(p,neighbors,work,max_rounds):
    """Monotone rounded trial. A failed grid hypothesis is never disproof."""
    x=[0]*len(p)
    for it in range(1,max_rounds+1):
        new=[]
        for a,adj in zip(p,neighbors):
            work.take(1+len(adj))
            rhs=prod((Fraction(GRID-x[j],GRID) for j in adj),start=Fraction(1))
            z=a*GRID/rhs
            w=(z.numerator+z.denominator-1)//z.denominator
            if w>=GRID:
                return None,it
            new.append(w)
        if new==x:
            return [Fraction(i,GRID) for i in x],it
        x=new
    return None,max_rounds


def _violated(assignment,event):
    return all(assignment[i]==v for i,v in event)


def _construct(spec,biases,events,usage,neighbors,work,max_resamples):
    # This is a reproducible implementation, not an ideal-randomness claim.
    rng=Random(int(key(spec),16))
    def sample(i):
        work.take()
        a,b=biases[i]
        return int(rng.getrandbits(b.bit_length()-1)<a)
    assignment=[sample(i) for i in range(len(biases))]
    bad=set()
    for i,e in enumerate(events):
        work.take(len(e))
        if _violated(assignment,e):
            bad.add(i)
    trace=[]
    for _ in range(max_resamples+1):
        if not bad:
            return assignment,trace
        if len(trace)>=max_resamples:
            return None,trace
        work.take(len(bad))
        z=min(bad,key=lambda j:(-len(neighbors[j]),j))
        trace.append(z)
        affected=set()
        for i,_ in events[z]:
            assignment[i]=sample(i)
            work.take(len(usage[i]))
            affected.update(usage[i])
        for j in sorted(affected):
            work.take(len(events[j]))
            if _violated(assignment,events[j]):
                bad.add(j)
            else:
                bad.discard(j)
    return None,trace


def constructive_local_lemma(spec,budget=120000,max_rounds=128,max_resamples=4096):
    """Find and verify a finite scoped witness, within combined logical work."""
    b,events,digest=_parse(spec);w=_Work(budget)
    if not _int(max_rounds,1,512) or not _int(max_resamples,0,4096):
        raise ValueError("certificate synthesis or resampling cap")
    x=None
    try:
        usage,adj=_incidence(events,len(b),w)
        p=[]
        for t in events:
            w.take(len(t))
            p.append(prod((Fraction(b[i][0] if v else b[i][1]-b[i][0],b[i][1])
                           for i,v in t),start=Fraction(1)))
        x,rounds=_hypothesize(p,adj,w,max_rounds)
        if x is None:
            return dict(status="open",reason="weight grid or hypothesis iteration bound",
                        weight_rounds=rounds,work=w.used)
        assignment,trace=_construct(spec,b,events,usage,adj,w,max_resamples)
        if assignment is None:
            return dict(status="open",reason="bounded local resampling did not finish",
                        resamples=len(trace),work=w.used)
        cert=dict(schema=SCHEMA,specification=digest,weights=[_ratio(y) for y in x],
                  assignment=assignment,
                  ideal_expected_resamples_bound=_ratio(sum(y/(1-y) for y in x)))
        audit=verify_local_lemma(spec,cert,budget-w.used)
        w.take(audit["work"])
        if not audit["valid"]:
            return dict(status="open",reason=audit["reason"],work=w.used)
        return dict(status="proved",certificate=cert,audit=audit,work=w.used,
                    assignment=assignment,resamples=len(trace),resampled_events=trace,
                    weight_rounds=rounds)
    except _Limit:
        return dict(status="open",reason="logical work budget",work=w.used)


def verify_local_lemma(spec,cert,budget=120000):
    """Validate all LLL hypotheses and exact avoidance; independent replay."""
    biases,events,digest=_parse(spec);w=_Work(budget)
    try:
        if (type(cert) is not dict or set(cert)!={"schema","specification","weights",
                "assignment","ideal_expected_resamples_bound"} or cert["schema"]!=SCHEMA
                or cert["specification"]!=digest):
            raise ValueError("certificate binding")
        A,weights=cert["assignment"],cert["weights"]
        if (type(A) is not list or len(A)!=len(biases) or any(not _int(v,0,1) for v in A)
                or type(weights) is not list or len(weights)!=len(events)):
            raise ValueError("witness shape")
        for pair in weights:
            if (type(pair) is not list or len(pair)!=2 or not _int(pair[1],2,GRID)
                    or not _int(pair[0],1,pair[1]-1)):
                raise ValueError("bounded proper LLL weights required")
        support=[frozenset(i for i,_ in e) for e in events]
        for i,event in enumerate(events):
            num=den=1
            w.take(len(event))
            # Truth checking and product numerator/denominator accumulation
            # are direct, not the constructor's mutable violated-event cache.
            agrees=True
            for j,v in event:
                agrees=agrees and A[j]==v
                p,d=biases[j]
                num*=p if v else d-p
                den*=d
            if agrees:
                raise ValueError("forbidden pattern occurs")
            u,v=weights[i]
            lhs,rhs=num*v,den*u
            for j,s in enumerate(support):
                w.take()
                if i!=j and support[i]&s:
                    a,b=weights[j]
                    lhs*=b
                    rhs*=b-a
            if lhs>rhs:
                raise ValueError("asymmetric local-lemma inequality fails")
        expected=sum(Fraction(x,y-x) for x,y in weights)
        claim=cert["ideal_expected_resamples_bound"]
        if (type(claim) is not list or len(claim)!=2 or any(type(v) is not int for v in claim)
                or _ratio(expected)!=claim):
            raise ValueError("exact expected-resampling bound")
        return dict(valid=True,status="proved",work=w.used,events=len(events),
                    ideal_expected_resamples_bound=_ratio(expected))
    except _Limit:
        return dict(valid=False,status="open",work=w.used,reason="replay work budget")
    except (TypeError,ValueError,KeyError):
        return dict(valid=False,status="open",work=w.used,reason="invalid scoped certificate")


def solve(spec,budget=120000):
    return constructive_local_lemma(spec,budget)


def verify(spec,cert):
    return "proved" if verify_local_lemma(spec,cert)["valid"] else "open"
