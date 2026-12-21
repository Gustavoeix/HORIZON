"""Counterexample-directed synthesis of polynomial step bounds on natural counters.

An operation rewrites any x >= lower to Mx + b + E(x), where E has
nonnegative integer coefficients. We require M >= 0 and M*lower+b >= 0;
these are sufficient closure checks, not inferred program assumptions.
The goal is one *scalar* natural-valued descending potential, bounding the
number of transitions from each initial x by P(x). Failure means OPEN.
"""
from __future__ import annotations
from collections import Counter, deque
from functools import lru_cache
from itertools import product
from math import comb
from .ir import digest

KIND = "guarded_polynomial_descent"
TAG = "guarded_polynomial_steps.v1"
DEGREE = 4
ERR = (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError)


def _need(test, why="invalid bounded natural-counter contract"):
    if not test: raise ValueError(why)


def _ints(v, n, lo=0, hi=2**20):
    _need(type(v) is list and len(v)==n and all(type(k) is int and lo<=k<=hi for k in v))
    return tuple(v)


def _parse(p):
    _need(type(p) is dict and set(p)=={"kind","variables","transitions"} and p["kind"]==KIND)
    ns=p["variables"]
    _need(type(ns) is list and 1<=len(ns)<=3 and all(type(n) is str and 0<len(n)<=64 for n in ns) and len(ns)==len(set(ns)))
    n=len(ns)
    _need(type(p["transitions"]) is list and 1<=len(p["transitions"])<=12)
    rules=[]
    for r in p["transitions"]:
        _need(type(r) is dict and {"lower","matrix","offset"}<=set(r)<={"lower","matrix","offset","extra"})
        g,b=_ints(r["lower"],n),_ints(r["offset"],n,-2**20)
        _need(type(r["matrix"]) is list and len(r["matrix"])==n)
        M=tuple(_ints(row,n) for row in r["matrix"])
        _need(all(sum(a*z for a,z in zip(row,g))+v>=0 for row,v in zip(M,b)), "guard does not establish closure")
        raw=r.get("extra",[]);_need(type(raw) is list and len(raw)<=16)
        extra=[]
        for e in raw:
            _need(type(e) is dict and set(e)=={"axis","coefficient","powers"} and e["axis"] in ns)
            powers=_ints(e["powers"],n,0,2)
            _need(sum(powers)<=2 and type(e["coefficient"]) is int and 0<e["coefficient"]<=2**20)
            extra.append((ns.index(e["axis"]),e["coefficient"],powers))
        rules.append((g,M,b,tuple(extra)))
    return tuple(ns),tuple(rules)


def _mon(e,x):
    v=1
    for k,y in zip(e,x):v*=y**k
    return v


def _next(r,x):
    _,M,b,extra=r
    v=[c+sum(a*z for a,z in zip(row,x)) for row,c in zip(M,b)]
    for i,c,p in extra:v[i]+=c*_mon(p,x)
    return tuple(v)


def _program(q,names):
    def mul(xs):
        out=xs[0]
        for x in xs[1:]:out={"op":"mul","args":[out,x]}
        return out
    terms=[]
    for e,k in q:
        xs=[{"op":"axis","name":n} for n,p in zip(names,e) for _ in range(p)]
        if k!=1:xs.insert(0,{"op":"const","value":k})
        terms.append(mul(xs))
    out=terms[0]
    for t in terms[1:]:out={"op":"add","args":[out,t]}
    return out


def _compiler(ast,ns,depth=0,counter=None):
    if counter is None:counter=[0]
    counter[0]+=1
    _need(type(ast) is dict and depth<=32 and counter[0]<=192, "rank AST limit")
    if ast.get("op")=="axis":
        _need(set(ast)=={"op","name"} and ast["name"] in ns)
        i=ns.index(ast["name"]);return 1,lambda x:x[i]
    if ast.get("op")=="const":
        _need(set(ast)=={"op","value"} and type(ast["value"]) is int and 0<=ast["value"]<=4096)
        v=ast["value"];return 0,lambda x:v
    _need(set(ast)=={"op","args"} and ast["op"] in ("add","mul") and type(ast["args"]) is list and len(ast["args"])==2)
    a,f=_compiler(ast["args"][0],ns,depth+1,counter);b,h=_compiler(ast["args"][1],ns,depth+1,counter)
    if ast["op"]=="add":return max(a,b),lambda x:f(x)+h(x)
    _need(a+b<=DEGREE,"rank degree limit")
    return a+b,lambda x:f(x)*h(x)


def _indices(n,d):
    if n==1:
        yield (d,);return
    for h in range(d+1):
        for t in _indices(n-1,d-h):yield (h,)+t


@lru_cache(maxsize=24)
def _newton_matrix(n,degree):
    # A triangular inversion over all multiindices of total order <= degree.
    out=[]
    for j in range(degree+1):
        for e in _indices(n,j):
            row=[]
            for i,(b,_) in enumerate(out):
                if all(x<=y for x,y in zip(b,e)):row.append((i,_mult(comb(y,x) for x,y in zip(b,e))))
            out.append((e,tuple(row)))
    return tuple(out)


def _mult(vals):
    z=1
    for v in vals:z*=v
    return z


def _check(p,ast):
    ns,rules=_parse(p)
    degree,f=_compiler(ast,ns)
    greatest=0
    for r in rules:
        g=r[0]; degree_map=max([1]+[sum(e) for _,_,e in r[3]])
        ds=[]
        for e,row in _newton_matrix(len(ns),degree*degree_map):
            x=tuple(a+b for a,b in zip(g,e))
            # For z=x-g, this computes exact coefficients in binomial(z,e).
            # Higher total differences vanish by the proved degree bound.
            drop=f(x)-f(_next(r,x))
            c=drop-sum(k*ds[j] for j,k in row)
            if c < int(not any(e)): return False
            ds.append(c)
        greatest=max(greatest,len(ds))
    return greatest>0


def verify(problem,certificate):
    """Independent of the search's monomial/drift machinery."""
    if type(problem) is dict and problem.get("kind")==CLOCK:
        return verify_clock(problem,certificate)
    try:
        return (type(certificate) is dict and set(certificate)=={"kind","source","program"}
            and certificate["kind"]==TAG and certificate["source"]==digest(problem) and _check(problem,certificate["program"]))
    except ERR:return False


def check_program(problem,program):
    try:
        kind=CLOCK_TAG if type(problem) is dict and problem.get("kind")==CLOCK else TAG
        cert={"kind":kind,"source":digest(problem),"program":program}
        if verify(problem,cert):
            return {"status":"verified","program":program,"certificate":cert,"work":0,"scope":("every maximal run has exactly P(initial) steps" if kind==CLOCK_TAG else
                    "step bound P(initial) for all enabled transitions")}
    except ERR:pass
    return {"status":"open","work":0,"certificate":None,"reason":"independent all-state proof conditions did not close"}


def evaluate_bound(problem,cert,state):
    """Evaluate only after checking the arbitrary-state certificate."""
    if not verify(problem,cert):raise ValueError("invalid bound certificate")
    ns,_=_parse(problem)
    return _compiler(cert["program"],ns)[1](_ints(state,len(ns),0,2**128))


def _prod(a,b):
    out=Counter()
    for e,c in a.items():
        for z,k in b.items():out[tuple(i+j for i,j in zip(e,z))]+=c*k
    return {e:c for e,c in out.items() if c}


def _substitute(e, xs, zero):
    p={zero:1}
    for n,x in zip(e,xs):
        for _ in range(n):p=_prod(p,x)
    return p


def _columns(ns,rules):
    n=len(ns);zero=(0,)*n; reps=[]
    units=[tuple(int(j==i) for j in range(n)) for i in range(n)]
    for g,M,b,extra in rules:
        xs=[Counter({zero:v,units[i]:1}) for i,v in enumerate(g)]
        ys=[]
        for row,c in zip(M,b):
            y=Counter({zero:c})
            for k,x in zip(row,xs):
                for e,m in x.items():y[e]+=k*m
            ys.append(y)
        for i,k,e in extra:
            for z,m in _substitute(e,xs,zero).items():ys[i][z]+=k*m
        reps.append((xs,ys))
    @lru_cache(maxsize=128)
    def col(e):
        a={}
        for i,(x,y) in enumerate(reps):
            d=Counter(_substitute(e,x,zero));d.subtract(_substitute(e,y,zero))
            a.update({(i,z):m for z,m in d.items() if m})
        return a
    return col


def _witness(q, rules, bad):
    for i in bad:
        r=rules[i];g=r[0]
        for z in product((0,1,3),repeat=len(g)):
            x=tuple(k+t for k,t in zip(g,z));y=_next(r,x)
            gap=sum(c*(_mon(e,x)-_mon(e,y)) for e,c in q)
            if gap<=0:return i,x,y,gap
    return None


def discover(problem,budget=256,*,ablate=()):
    """Bound = candidate scores; separate hard grammar/input/replay ceilings.

    Alternatives with distinct unresolved coefficient obligations survive. A
    counterexample is evidence against a *program*, not against termination.
    """
    if type(problem) is dict and problem.get("kind")==CLOCK:
        return discover_clock(problem,budget,ablate=ablate)
    obs=[];cnt=0; repairs=0;memory_hits=0;deficits_seen=0;generated=0
    extra_stats={"search_units":"one scored distinct candidate, not CPU or tokens"}
    def res(status,**kw):
        return {"status":status,"certificate":None,"work":cnt,"observations":obs,"recombinations":repairs,
                "counterexample_guided_choices":memory_hits,"distinct_obstruction_classes":deficits_seen,
                "offspring_enqueued":generated,**extra_stats,**kw}
    try:
        ns,rules=_parse(problem);_need(type(budget) is int and 0<=budget<=100000,"invalid score budget")
        _need(type(ablate) in (tuple,list,set,frozenset) and set(ablate)<={"nonlinear","recombination","cegis"},"unknown ablation")
    except ERR as ex:return res("open",reason=str(ex))
    n=len(ns);zero=(0,)*n;col=_columns(ns,rules);degree=1 if "nonlinear" in ablate else DEGREE
    # Mutation descendants can be necessary even when their parents do not
    # decrease (e.g. an order-three potential pays a quadratic reset).
    units=[tuple(int(i==j) for j in range(n)) for i in range(n)]
    features=deque(units);made=set(units);alleles=[];agenda=deque();queued=set();seen=set();front={}
    witnesses=[];wseen=set()
    def offspring(q, deficit, focus=None):
        nonlocal repairs,generated,memory_hits
        if "recombination" in ablate or len(q)>8:return
        # Repair one failed obligation. Also apply a current concrete witness
        # immediately; it determines the scale of a useful mutation.
        proposals=[]
        for e in ([focus] if focus else alleles):
            d=col(e); best=None
            for key,v in deficit.items():
                if d.get(key,0)>0:
                    k=(v+d[key]-1)//d[key]
                    if best is None or k<best:best=k
            if best is None:continue
            wi=0
            if witnesses and "cegis" not in ablate:
                for _,x,y in witnesses[-12:]:
                    cur=sum(k*(_mon(z,x)-_mon(z,y)) for z,k in q)
                    gain=_mon(e,x)-_mon(e,y)
                    if cur<=0 and gain>0:
                        best=max(best,(1-cur+gain-1)//gain);wi+=1
            if best>4096:continue
            a=dict(q);a[e]=a.get(e,0)+best
            if a[e]>4096:continue
            child=tuple(sorted(a.items()))
            if child not in seen and child not in queued:proposals.append((-wi,len(child),sum(c*sum(exp) for exp,c in child),child))
        for neg,_,__,child in sorted(proposals)[:4]:
            if len(agenda)>=512:break
            if child not in queued:
                if neg:memory_hits+=1
                queued.add(child);agenda.append(child);repairs+=1;generated+=1
    while cnt<budget and (features or agenda):
        is_new=features and (not agenda or cnt%2==0)
        if is_new:
            e=features.popleft();alleles.append(e);q=((e,1),)
            for i in range(n):
                z=tuple(t+int(j==i) for j,t in enumerate(e))
                if sum(z)<=degree and z not in made:features.append(z);made.add(z)
            for old,bad in list(front.values()):offspring(old,bad,e)
        else:
            q=agenda.popleft();queued.discard(q)
        if q in seen:continue
        seen.add(q);cnt+=1
        d=Counter()
        for e,k in q:
            for t,c in col(e).items():d[t]+=k*c
        bad={key:-v for key,v in d.items() if any(key[1]) and v<0}
        for i in range(len(rules)):
            if d[i,zero]<1:bad[i,zero]=1-d[i,zero]
        if not bad:
            ast=_program(q,ns);a=check_program(problem,ast)
            if a['status']=="verified":return res("verified",program=ast,certificate=a["certificate"],scope=a["scope"])
        else:
            # Only a real violating enabled state may enter the falsifier ledger.
            w=_witness(q,rules,sorted({i for i,_ in bad}))
            if w and len(obs)<16 and (w[0],w[1]) not in wseen:
                i,x,y,delta=w;wseen.add((i,x));witnesses.append((i,x,y))
                obs.append(dict(rule=i,state=list(x),next_state=list(y),drop=delta,failed_program=_program(q,ns)))
            sig=frozenset(bad);parent=front.get(sig)
            rank=lambda q:(len(q),sum(v*sum(z) for z,v in q))
            if (parent is None and len(front)<96) or (parent is not None and rank(q)<rank(parent[0])):
                front[sig]=(q,bad)
            deficits_seen=len(front)
            offspring(q,bad)
    return res("open",reason="budget exhausted" if cnt>=budget else "no checked candidate in the explored polynomial grammar")

# The exact-clock goal is distinct from a mere upper bound. It may abstain even
# if an upper bound is easy. No terminal outside the declared natural domain.
CLOCK = "guarded_polynomial_duration"
CLOCK_TAG = "exact_guarded_duration.v1"


def _clock_source(p):
    _need(type(p) is dict and p.get("kind")==CLOCK)
    ns,rules=_parse(dict(p,kind=KIND))
    zero=(0,)*len(ns)
    _need(all(r[0]!=zero for r in rules), "origin is not terminal")
    _need(all(tuple(int(i==j) for j in range(len(ns))) in {r[0] for r in rules}
              for i in range(len(ns))), "unique-terminal orthant criterion not met")
    return ns,rules


def _clock_compile(program,n):
    from fractions import Fraction
    _need(type(program) is dict and set(program)=={"op","terms"} and program["op"]=="rational_polynomial")
    ts=program["terms"];_need(type(ts) is list and 1<=len(ts)<=34)
    q={}
    for t in ts:
        _need(type(t) is dict and set(t)=={"coefficient","powers"})
        num,den=_ints(t["coefficient"],2,1,2**40)
        e=_ints(t["powers"],n,0,DEGREE)
        _need(0<sum(e)<=DEGREE and e not in q,"clock powers not unique or homogeneous bound exceeded")
        q[e]=Fraction(num,den)
    return q


def _verify_clock(problem,cert):
    ns,rules=_clock_source(problem)
    _need(type(cert) is dict and set(cert)=={"kind","source","program"} and
          cert["kind"]==CLOCK_TAG and cert["source"]==digest(problem))
    q=_clock_compile(cert["program"],len(ns));k=max(map(sum,q))
    den=1
    from math import lcm
    for v in q.values():den=lcm(den,v.denominator)
    W={e:int(v*den) for e,v in q.items()}
    # Multivariate unisolvent simplex. If the polynomial drop minus 1
    # vanishes on each translated integer simplex through its degree, its
    # Newton coefficients all vanish; identity holds on every state.
    for r in rules:
        degree=k*max([1]+[sum(e) for _,_,e in r[3]])
        for i in range(degree+1):
            for s in _indices(len(ns),i):
                x=tuple(j+a for j,a in zip(s,r[0])); y=_next(r,x)
                if sum(w*(_mon(e,x)-_mon(e,y)) for e,w in W.items())!=den:return False
    return True


def verify_clock(problem,cert):
    try:return _verify_clock(problem,cert)
    except ERR:return False


def discover_clock(problem,budget=256,*,ablate=()):
    """Incremental synthesis in a degree-filtered rational polynomial basis.

    The coefficient system is solved by sparse column echelon reduction:
    each reduced drift column retains its linear combination of earlier
    monomials. Once the constant unit-drop target belongs to their span,
    reconstruct a candidate and verify against ORIGINAL transitions, never
    trusting the interpolation/search elimination. Only nonnegative monomial
    coefficients are admitted. One work unit = one column reduction/pivot
    addition or target reduction step; exact replay has fixed fragment caps.
    """
    from fractions import Fraction
    work=0;basis={};columns=0
    def report(status,**kw):return {"status":status,"work":work,"certificate":None,
        "basis_rank":len(basis),"candidate_concepts":columns,"observations":[],**kw}
    class Stop(Exception):pass
    def spend():
        nonlocal work
        if work>=budget:raise Stop()
        work+=1
    def axpy(dst,delta,src):
        for k,v in src.items():
            w=dst.get(k,0)+delta*v
            if w:dst[k]=w
            else:dst.pop(k,None)
    try:
        ns,rules=_clock_source(problem)
        _need(type(budget) is int and 0<=budget<=100000)
        _need(type(ablate) in (tuple,list,set,frozenset) and set(ablate)<={"nonlinear","recombination","cegis"})
        if "recombination" in ablate:return report("open",reason="basis composition disabled")
        n=len(ns);zero=(0,)*n;col=_columns(ns,rules)
        for d in range(1,(1 if "nonlinear" in ablate else DEGREE)+1):
            for e in _indices(n,d):
                spend();columns+=1
                v=col(e).copy(); expr={e:Fraction(1)}
                while v:
                    k=min(v);c=v[k]
                    if k not in basis:
                        b={i:Fraction(s,c) for i,s in v.items()}
                        f={i:Fraction(s,c) for i,s in expr.items()}
                        basis[k]=b,f;break
                    spend();b,f=basis[k];axpy(v,-c,b);axpy(expr,-c,f)
                t={(i,zero):Fraction(1) for i in range(len(rules))};coeff={}
                while t:
                    k=min(t)
                    if k not in basis:break
                    spend();v,f=basis[k];c=t[k];axpy(t,-c,v);axpy(coeff,c,f)
                if not t and coeff and all(v>0 for v in coeff.values()):
                    ast={"op":"rational_polynomial","terms":[{"coefficient":[v.numerator,v.denominator],"powers":list(i)}
                         for i,v in sorted(coeff.items())]}
                    cert={"kind":CLOCK_TAG,"source":digest(problem),"program":ast}
                    if verify_clock(problem,cert):
                        return report("verified",program=ast,certificate=cert,scope=
                            "all maximal runs reach the origin in exactly P(initial) transitions; arbitrary natural starts and order")
        return report("open",reason="no validated exact-duration law in the bounded degree filtration")
    except Stop:return report("open",reason="budget exhausted")
    except ERR as ex:return report("open",reason=str(ex))


def clock_value(problem,cert,state):
    if not verify_clock(problem,cert):raise ValueError("invalid exact-duration certificate")
    ns,_=_clock_source(problem);x=_ints(state,len(ns),0,2**128)
    q=_clock_compile(cert["program"],len(ns))
    v=sum(k*_mon(e,x) for e,k in q.items())
    _need(v.denominator==1,"exact-length integrality check failed")
    return int(v)
