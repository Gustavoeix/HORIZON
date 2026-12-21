"""Certified synthesis of natural-valued guarded affine recursion.

A finite zero/positive-guard partition defines recursive branches, with
uncovered cases terminal. Discovery hypothesizes lexicographic phase measures
and affine or quadratic conserved quantities. Replay checks a completely
separate degree-two identity oracle rather than trusting synthesis.
"""
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product
from math import gcd, lcm

from .morphe import key

MAX_DIMENSION = 6
MAX_BRANCHES = 16
MAX_BUDGET = 200000
SCHEMA = "guarded_affine_recursion_v1"


class _Limit(Exception):
    pass


class _Work:
    def __init__(self, n):
        if type(n) is not int or not 0 <= n <= MAX_BUDGET:
            raise ValueError("guarded recursion budget must be 0..200000")
        self.n, self.used = n, 0

    def take(self, n=1):
        if self.used + n > self.n:
            raise _Limit
        self.used += n


def _index(i, n):
    return type(i) is int and 0 <= i < n


def _expect_ints(xs, n, bound=None, positive=False):
    return (
        type(xs) is list and len(xs) == n
        and all(type(x) is int and (not positive or x >= 0)
                and (bound is None or abs(x) <= bound) for x in xs)
    )


def _normal(rows, guard, d):
    """Substitute x_i=0, 1+u_i, or u_i on the specified orthant."""
    return tuple(
        (r[0] + sum(r[i+1] for i,g in enumerate(guard) if g=="pos"),)
        + tuple(0 if g=="zero" else r[i+1] for i,g in enumerate(guard))
        for r in rows
    )


def _read(spec):
    if type(spec) is not dict or set(spec) != {"dimension","branches","output"}:
        raise ValueError("recursion expects dimension, output coordinate and branches")
    d, out, branches = (spec[k] for k in ("dimension","output","branches"))
    if type(d) is not int or not 1 <= d <= MAX_DIMENSION or not _index(out,d):
        raise ValueError("dimension or output coordinate")
    if type(branches) is not list or not 1 <= len(branches) <= MAX_BRANCHES:
        raise ValueError("branch count")
    ident=tuple(tuple([0]+[int(i==j) for j in range(d)]) for i in range(d))
    forms=[]
    for b in branches:
        if type(b) is not dict or set(b) != {"guard","matrix"}:
            raise ValueError("branch requires guard and affine matrix")
        g,M=b["guard"],b["matrix"]
        if (type(g) is not list or len(g)!=d or
                any(type(s) is not str or s not in {"zero","pos","any"} for s in g)
                or type(M) is not list or len(M)!=d
                or any(not _expect_ints(r,d+1,2**16) for r in M)):
            raise ValueError("bounded typed affine update outside grammar")
        new=_normal(M,g,d)
        if any(x < 0 for row in new for x in row):
            raise ValueError("recursive branch may leave the natural state space")
        old=_normal(ident,g,d)
        delta=tuple(tuple(a-b for a,b in zip(x,y)) for x,y in zip(new,old))
        forms.append((tuple(g),tuple(map(tuple,M)),old,new,delta))
    terminal=[]
    for bits in product((False,True),repeat=d):
        hits=sum(_guard(g,bits) for g,_,_,_,_ in forms)
        if hits>1:
            raise ValueError("overlapping recursive guards")
        if not hits:
            terminal.append(bits)
    return d,out,forms,terminal,key(spec)


def _guard(g, bits):
    return all(k=="any" or (k=="pos")==bool(b) for k,b in zip(g,bits))


def _affine(r, values):
    return r[0]+sum(a*x for a,x in zip(r[1:],values))


def _effect(rank,delta):
    coeff=tuple(sum(w*a for w,a in zip(rank,col)) for col in zip(*delta))
    if not any(coeff):
        return 0
    if coeff[0]<0 and all(a<=0 for a in coeff[1:]):
        return 1
    return -1


def _phases(d, forms, work):
    # Heuristic before assertion: low support favors the outer counter
    # before a counter that is reset. Each selected form must actually
    # be neutral or strict on every branch still needing descent.
    pool=[]
    for i in range(d):
        v=[0]*d;v[i]=1;pool.append(v)
    for i,j in combinations(range(d),2):
        for a,b in product(range(1,4),repeat=2):
            v=[0]*d;v[i]=a;v[j]=b;pool.append(v)
    delta=[f[-1] for f in forms]
    profiles=[]
    for v in pool:
        work.take(len(delta))
        profiles.append((v,tuple(_effect(v,a) for a in delta)))
    phases=[]; pending=list(range(len(forms)))
    while pending:
        champion=None
        for rank, effects in profiles:
            work.take(len(pending))
            if any(effects[i]<0 for i in pending):
                continue
            closed=[i for i in pending if effects[i]>0]
            if closed and (champion is None or len(closed)>len(champion[1])):
                champion=(rank,closed)
        if champion is None:
            return None
        rank,closed=champion
        phases.append(rank)
        pending=[i for i in pending if i not in closed]
    return phases


def _terms(d, degree):
    return [m for k in range(1,degree+1) for m in combinations_with_replacement(range(d),k)]


def _dictionary(row):
    return {(() if j==0 else (j-1,)):v for j,v in enumerate(row) if v}


def _product_transform(m, rows):
    value={():1}
    for i in m:
        z={}
        for p,a in value.items():
            for q,b in _dictionary(rows[i]).items():
                r=tuple(sorted(p+q))
                z[r]=z.get(r,0)+a*b
        value=z
    return value


def _constraints(forms, terms, work):
    out=[]
    for i,(_,_,old,new,_) in enumerate(forms):
        columns=[]
        for m in terms:
            work.take(1+len(old)**len(m))
            x,y=_product_transform(m,new),_product_transform(m,old)
            columns.append({k:x.get(k,0)-y.get(k,0) for k in set(x)|set(y)})
        for m in sorted(set(k for c in columns for k,v in c.items() if v)):
            out.append((i,m,[c.get(m,0) for c in columns]))
    return out


def _coefficient_guess(restrictions,n,wanted,work):
    """Solve a homogeneous linear system with the output coefficient set to 1."""
    a=[list(map(Fraction,r))+[Fraction(0)] for r in restrictions]
    anchor=[Fraction(int(i==wanted)) for i in range(n)]+[Fraction(1)]
    a.append(anchor)
    pivots=[]
    for j in range(n):
        i=len(pivots)
        work.take(1+len(a))
        h=next((q for q in range(i,len(a)) if a[q][j]),None)
        if h is None:
            continue
        a[h],a[i]=a[i],a[h]
        v=a[i][j]
        work.take(n+1)
        a[i]=[x/v for x in a[i]]
        for h in range(len(a)):
            if h!=i and a[h][j]:
                work.take(n+1)
                v=a[h][j]
                a[h]=[x-v*y for x,y in zip(a[h],a[i])]
        pivots.append(j)
    if any(r[-1] and not any(r[:-1]) for r in a):
        return None
    x=[Fraction(0)]*n
    for i,j in enumerate(pivots):
        x[j]=a[i][-1]
    scale=lcm(*(v.denominator for v in x))
    raw=[int(v*scale) for v in x]
    g=gcd(*raw)
    return [v//g for v in raw]


def _terminal_monomial(m, terminal):
    # True if m is nonzero at some terminal input, not merely tested examples:
    # each positive coordinate on one terminal orthant can simultaneously be 1.
    return any(all(bits[i] for i in m) for bits in terminal)


def _invent_law(d, out, forms, terminal, work, trace):
    for degree in (1,2):
        terms=[m for m in _terms(d,degree)
               if m==(out,) or not _terminal_monomial(m,terminal)]
        rows=_constraints(forms,terms,work)
        active=[]
        while True:
            p=_coefficient_guess(active,len(terms),terms.index((out,)),work)
            if p is None:
                trace.append({"degree":degree,"result":"constraint contradiction"})
                break
            for i,m,r in rows:
                work.take(len(r))
                value=sum(x*y for x,y in zip(r,p))
                if value:
                    mtx=forms[i][1]
                    candidate=[[m,c] for m,c in zip(terms,p) if c]
                    witness=None
                    for x in _unisolvent_points(d,forms[i][0]):
                        work.take(len(candidate)+d)
                        z=[_affine(row,x) for row in mtx]
                        a,b=_eval_law(candidate,x),_eval_law(candidate,z)
                        if a!=b:
                            witness={"before":x,"after":z,"values":[a,b]}
                            break
                    if witness is None:
                        raise RuntimeError("symbolic identity failure needs a witness")
                    active.append(r)
                    trace.append({"degree":degree,"branch":i,
                                  "failed_coefficient_monomial":list(m),"residual":value,
                                  "witness":witness})
                    break
            else:
                return [[list(m),c] for c,m in zip(p,terms) if c]
    return None


def synthesize_recursive(spec,budget=50000):
    """Build and independently replay a recursive program and postcondition."""
    d,out,forms,terminal,digest=_read(spec); work=_Work(budget)
    trace=[]; rank=None; law=None; reason=None
    try:
        rank=_phases(d,forms,work)
        if rank is not None:
            law=_invent_law(d,out,forms,terminal,work,trace)
            if law is None:
                reason="no output-isolating invariant in the tested polynomial fragment"
        else:
            reason="no lexicographic proof in the tested sparse ranking grammar"
    except _Limit:
        reason="discovery work budget"
    cert={"schema":SCHEMA,"specification":digest,"lex_ranking":rank,"output_law":law}
    audit=verify_recursive(spec,cert,budget)
    return dict(status="proved" if audit["termination"]=="proved" else "open",
                certificate=cert,audit=audit,search_work=work.used,
                refinements=trace,obstruction=reason or audit.get("reason"))


def _unisolvent_points(d,guard):
    """Zero, e_i, 2e_i, and e_i+e_j above the concrete guard offset."""
    offset=[int(g=="pos") for g in guard]
    free=[i for i,g in enumerate(guard) if g!="zero"]
    yield offset
    for i in free:
        for h in (1,2):
            x=offset.copy()
            x[i]+=h
            yield x
    for i,j in combinations(free,2):
        x=offset.copy()
        x[i]+=1;x[j]+=1
        yield x


def _eval_law(law,values):
    total=0
    for m,c in law:
        for i in m:
            c*=values[i]
        total+=c
    return total


def verify_recursive(spec,cert,budget=50000):
    """Exact replay. Fixed degree makes the unisolvent test complete."""
    d,out,forms,terminal,digest=_read(spec); work=_Work(budget)
    try:
        if (type(cert) is not dict or set(cert)!={"schema","specification","lex_ranking","output_law"}
                or cert["schema"]!=SCHEMA or cert["specification"]!=digest):
            raise ValueError("original specification binding")
        ranks,law=cert["lex_ranking"],cert["output_law"]
        if ranks is None:
            if law is not None:
                raise ValueError("termination required for total postcondition")
            return dict(valid=True,termination="open",correctness="open",work=work.used)
        if (type(ranks) is not list or not 1<=len(ranks)<=len(forms)
                or any(not _expect_ints(r,d,2**16,positive=True) or not any(r) for r in ranks)):
            raise ValueError("invalid natural-valued phases")
        for _,_,_,_,delta in forms:
            for r in ranks:
                work.take(d+1)
                effect=_effect(r,delta)
                if effect==1:
                    break
                if effect==-1:
                    raise ValueError("lexicographic ranking can increase before decrease")
            else:
                raise ValueError("branch never strictly decreases")
        status="open"; alpha=None
        if law is not None:
            if type(law) is not list or not 1<=len(law)<=len(_terms(d,2)):
                raise ValueError("output polynomial size")
            seen=set()
            for term in law:
                if type(term) is not list or len(term)!=2:
                    raise ValueError("polynomial term")
                m,c=term
                if (type(m) is not list or not 1<=len(m)<=2 or
                        any(not _index(i,d) for i in m) or sorted(m)!=m or
                        tuple(m) in seen or type(c) is not int or not 0<abs(c)<=2**128):
                    raise ValueError("invalid output polynomial")
                seen.add(tuple(m))
                if tuple(m)==(out,):
                    if c<=0:
                        raise ValueError("positive output scale")
                    alpha=c
                elif _terminal_monomial(m,terminal):
                    raise ValueError("invariant does not isolate output at every terminal guard")
            if alpha is None or not terminal:
                raise ValueError("output isolation and terminal state required")
            for g,M,_,_,_ in forms:
                for x in _unisolvent_points(d,g):
                    work.take(len(law)+d)
                    if _eval_law(law,x)!=_eval_law(law,[_affine(row,x) for row in M]):
                        raise ValueError("polynomial identity does not hold")
            status="proved"
        return dict(valid=True,termination="proved",correctness=status,
                    output_scale=alpha,work=work.used)
    except _Limit:
        return dict(valid=False,termination="open",correctness="open",
                    reason="replay budget",work=work.used)
    except (TypeError,ValueError,KeyError):
        return dict(valid=False,termination="open",correctness="open",
                    reason="invalid scoped certificate",work=work.used)


def compile_recursive(spec,certificate,budget=50000):
    """Emits two exact evaluators for a replayed mathematical program.

    'run' executes tail recursion by trampoline, with an optional fuel cap.
    'predict' is the fast closed-form postcondition, when separately proved.
    """
    audit=verify_recursive(spec,certificate,budget)
    if not audit["valid"] or audit["termination"]!="proved":
        raise ValueError("verified termination required")
    d,out,forms,_,_=_read(spec)
    law=tuple((tuple(m),c) for m,c in certificate["output_law"] or [])
    scale=audit["output_scale"]

    def validate(x):
        if not _expect_ints(x,d,positive=True):
            raise ValueError("initial values must be natural numbers")

    def run(x,max_steps=10000):
        validate(x)
        if max_steps is not None and (type(max_steps) is not int or max_steps<0):
            raise ValueError("invalid execution step cap")
        x=list(x); steps=0
        while True:
            M=next((M for g,M,*_ in forms if _guard(g,x)),None)
            if M is None:
                return dict(status="computed",state=x,value=x[out],steps=steps)
            if max_steps is not None and steps>=max_steps:
                return dict(status="suspended",state=x,steps=steps)
            x=[_affine(r,x) for r in M]
            steps+=1

    def predict(x):
        validate(x)
        if scale is None:
            raise ValueError("verified output postcondition required")
        q,r=divmod(_eval_law(law,x),scale)
        if r or q<0:
            raise RuntimeError("verified postcondition must be a natural integer")
        return q

    return run,predict
