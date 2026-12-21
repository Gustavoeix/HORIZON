"""FORGE's independent finite evidence kernel. Never imports the search engine.

A positive result is a statement about the supplied formal inputs only. In
particular, a digest, a matching source document and an unsuccessful search
are not mathematical certificates. JSON inputs (not Python objects) are the
wire format. All unsupported forms fail closed.
"""
from collections import defaultdict
from fractions import Fraction
import re

_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,63}", re.ASCII)
_Q = re.compile(r"-?(?:0|[1-9][0-9]{0,800})(?:/[1-9][0-9]{0,800})?", re.ASCII)
MAX_VARS, MAX_TERMS, MAX_EXP = 16, 4096, 64


class Reject(ValueError):
    """Malformed, unsupported or mathematically invalid evidence."""


def _ok(test, reason):
    if not test:
        raise Reject(reason)


def _integer(x, lo, hi):
    _ok(type(x) is int and lo <= x <= hi, "integer outside checker contract")
    return x


def _rat(x):
    if type(x) is int:
        _ok(x.bit_length() <= 2700, "coefficient too large")
        return Fraction(x)
    _ok(type(x) is str and _Q.fullmatch(x) is not None, "invalid exact coefficient")
    return Fraction(x)


def _vars(xs, k):
    _ok(type(xs) is list and 1 <= len(xs) <= MAX_VARS and
        all(type(v) is str and _NAME.fullmatch(v) for v in xs)
        and len(set(xs)) == len(xs) and type(k) is str and k in xs,
        "invalid variables or index")
    return tuple(xs), xs.index(k)


def _poly(xs, n):
    _ok(type(xs) is list and len(xs) <= MAX_TERMS, "unsupported polynomial size")
    out = {}
    for term in xs:
        _ok(type(term) in (list, tuple) and len(term) == 2, "invalid monomial")
        c, exp = term
        _ok(type(exp) in (list, tuple) and len(exp) == n, "invalid exponent arity")
        e = tuple(_integer(x, 0, MAX_EXP) for x in exp)
        _ok(sum(e) <= MAX_EXP+4, "total degree outside checker contract")
        out[e] = out.get(e, Fraction(0)) + _rat(c)
        _ok(max(out[e].denominator.bit_length(), out[e].numerator.bit_length()) <= 4096,
            "combined coefficient outside checker contract")
    return {e: c for e, c in out.items() if c}


def _sections(poly, j):
    sections = defaultdict(dict)
    for exp, coeff in poly.items():
        sections[exp[:j] + exp[j+1:]][exp[j]] = coeff
    return sections


def _at(poly, x):
    return sum((v * x**d for d, v in poly.items()), Fraction(0))


def _check_delta(g, c):
    _ok(g.get("kind") == "polynomial_antidifference" and
        c.get("kind") == "polynomial_difference_identity", "wrong proof kind")
    _ok(set(g) == {"kind","variables","index","terms"} and
        set(c) == {"kind","variables","index","primitive"}, "unrecognized polynomial assumptions or certificate fields")
    xs, j = _vars(g.get("variables"), g.get("index"))
    _ok(c.get("variables") == list(xs) and c.get("index") == xs[j],
        "certificate uses a different polynomial ring or index")
    p = _sections(_poly(g.get("terms"), len(xs)), j)
    f = _sections(_poly(c.get("primitive"), len(xs)), j)
    # Eliminate the parameter monomials coefficientwise; only a univariate
    # zero-test remains. This is polynomial identity testing by interpolation,
    # NOT empirical sample-based admission. A nonzero degree-D polynomial
    # over Q has at most D roots. Bounds come from the supplied polynomials.
    work = 0
    for key in set(p) | set(f):
        lhs, rhs = f.get(key, {}), p.get(key, {})
        _ok(not lhs.get(0), "primitive is not normalized at index zero")
        deg = max(0, max(lhs, default=0) - 1, max(rhs, default=0))
        work += (deg + 1) * (2 * len(lhs) + len(rhs))
        _ok(work <= 500_000, "identity exceeds checker work limit")
        for x in range(deg + 1):
            _ok(_at(lhs, x+1) - _at(lhs, x) == _at(rhs, x),
                "finite-difference identity does not match original polynomial")
    return {"scope": "universal polynomial identity over Q", "checks": work}




def _check_stein(g,c):
    from math import comb
    _ok(set(g) == {"kind","variables","index","size","terms"} and
        c.get("kind") == "binomial_stein_identity" and
        set(c) == {"kind","variables","index","size","quotient","remainder"},
        "unexpected binomial certificate contract")
    xs,j = _vars(g.get("variables"),g.get("index"))
    n=g.get("size")
    _ok(type(n) is str and n in xs and n != xs[j] and
        c.get("variables")==list(xs) and c.get("index")==xs[j] and c.get("size")==n,
        "unbound binomial size or index")
    m=xs.index(n)
    p = _poly(g.get("terms"),len(xs)); q=_poly(c["quotient"],len(xs))
    r = _poly(c["remainder"],len(xs))
    _ok(all(e[j]==0 for e in r), "remainder depends on sum index")
    # Coefficient-by-coefficient expansion of (n-k) Q(k+1) - k Q(k) + R.
    # Multiplied by choose(n,k), both boundary fluxes vanish/are absent,
    # by (n-k)*C(n,k)=(k+1)*C(n,k+1) for k<n; at k=n the first is zero.
    # The sum therefore equals R * 2**n for each natural n.
    a=defaultdict(Fraction,r); work=0
    for e,v in q.items():
        work += 2*(1+e[j])+1
        _ok(work <= 180_000, "binomial certificate work limit")
        for i in range(e[j]+1):
            b=list(e); b[j]=i; b[m]+=1
            val=v*comb(e[j],i); a[tuple(b)]+=val
            b[m]-=1; b[j]+=1; a[tuple(b)]-=val
        b=list(e); b[j]+=1; a[tuple(b)]-=v
    _ok({e:v for e,v in a.items() if v} == p, "failed weighted difference identity")
    return {"scope":"sum of C(n,k) times original polynomial on 0..n is 2^n times remainder, n in N",
            "coefficient_work":work}

def _affine_sub(a, b):
    return tuple(x-y for x, y in zip(a,b))


def _cone_nonnegative(form):
    # form = b*k + c*n + a. Substitute n = k + s + 1,
    # so the cone k,s >= 0 is covered bijectively.
    b, c, a = form
    return min(b+c, c, a+c) >= 0


def _slice_widths(source, mapping):
    _ok(set(source) == {"kind","dimensions","facets"}, "unknown original slice assumptions")
    axes, facets = source.get("dimensions"), source.get("facets")
    _ok(type(axes) is list and 1 <= len(axes) <= 16 and
        all(type(x) is str and _NAME.fullmatch(x) for x in axes) and
        len(set(axes)) == len(axes) and not set(axes).intersection({"k","n"}),
        "invalid slice axes")
    _ok(type(facets) is list and 1 <= len(facets) <= 512, "invalid slice facets")
    bounds = {}
    for i, q in enumerate(facets):
        _ok(type(q) is dict and set(q) == {"axis","coeff"} and q.get("axis") in axes and
            type(q.get("coeff")) is list and len(q["coeff"]) == 4, "invalid facet")
        a,b,c,d = (_integer(v,-(2**128-1),2**128-1) for v in q["coeff"])
        _ok(a in (-1,1), "only separate integral unit facets supported")
        # a*x+b*k+c*n <= d gives a lower bound for a=-1 and upper for a=1.
        bounds[i]=(q["axis"], a, (-a*b, -a*c, a*d))
    m = mapping.get("certificate")
    _ok(mapping.get("status") == "reformulated" and mapping.get("relation") == "equivalence" and
        mapping.get("target_relation") == "sufficient" and type(m) is dict and
        m.get("kind") == "slice_fibers", "expected an equivalence with fiber certificate")
    rows = m.get("active")
    _ok(type(rows) is list and len(rows) == len(axes), "missing ray bounds")
    widths, seen = [], set()
    for row in rows:
        _ok(type(row) is dict and set(row) == {"axis","lower","upper"}, "invalid active facet pair")
        ax = row.get("axis")
        _ok(ax in axes and ax not in seen, "repeated or unknown active axis")
        seen.add(ax)
        lo = bounds[_integer(row.get("lower"),0,len(facets)-1)]
        hi = bounds[_integer(row.get("upper"),0,len(facets)-1)]
        _ok((lo[:2],hi[:2]) == ((ax,-1),(ax,1)), "active facets point the wrong way")
        for other_ax,a,q in bounds.values():
            if other_ax == ax:
                _ok(_cone_nonnegative(_affine_sub(lo[2],q) if a == -1 else
                                      _affine_sub(q,hi[2])), "non-dominant active facet")
        b,c,d = _affine_sub(hi[2],lo[2]); width=(b,c,d+1)
        _ok(_cone_nonnegative(width), "fiber width can be negative")
        widths.append(width)
    return widths


def _value(poly, args):
    from math import prod
    return sum((val * prod(a**d for a,d in zip(args,exp))
                for exp,val in poly.items()),Fraction(0))


def _check_slice(source, c):
    _ok(c.get("kind") == "slice_derivation", "expected a composed slice derivation")
    mapping, child, lift = c.get("reformulation"), c.get("child"), c.get("lift")
    _ok(all(type(x) is dict for x in (mapping,child,lift)), "incomplete slice proof")
    target = mapping.get("target")
    _ok(type(target) is dict and target.get("variables") == ["k","n"] and
        target.get("index") == "k", "unsupported target ring for fiber count")
    widths = _slice_widths(source,mapping)
    p = _poly(target.get("terms"),2)
    # Independent bivariate interpolation. For fixed k, product of fiber widths
    # minus the proposed polynomial has bounded n-degree; then vary k. This grid
    # identity covers every integer point, not merely the feasible sample points.
    dk=max(len(widths), max((e[0] for e in p),default=0))
    dn=max(len(widths), max((e[1] for e in p),default=0))
    _ok((dk+1)*(dn+1)*(len(widths)+len(p)) <= 500_000, "fiber test outside checker budget")
    from math import prod
    for k in range(dk+1):
        for n in range(dn+1):
            _ok(_value(p,(k,n)) == prod(a*k+b*n+d for a,b,d in widths),
                "target does not count the original fibers")
    leaf=_check_delta(target,child)
    f=_poly(child.get("primitive"),2)
    lc, answer = lift.get("certificate"), lift.get("result")
    _ok(lift.get("status") == "verified" and type(lc) is dict and lc.get("kind") == "telescoped_slice_count" and
        _poly(lc.get("primitive_terms"),2) == f, "lift uses different primitive")
    _ok(type(answer) is dict and set(answer) == {"kind","variable","terms"} and answer.get("kind") == "polynomial_count" and
        answer.get("variable") == "n", "wrong final count type")
    count=_poly(answer.get("terms"),1)
    # F(n,n)-F(0,n) on all nonnegative integers; n=0 is empty even
    # when individual pointwise widths at k=n=0 need not describe a fiber.
    d=max(max((sum(e) for e in f),default=0),max((e[0] for e in count),default=0))
    for n in range(d+1):
        _ok(_value(count,(n,)) == _value(f,(n,n))-_value(f,(0,n)),
            "lifted count does not telescope to its claimed answer")
    return {"scope":"all integer n >= 0 for the given lattice slice", "identity_nodes":
            (dk+1)*(dn+1)+d+1, "difference_work":leaf["checks"]}




def _reach(n, edges):
    # For small finite orders, compute closure independently via per-node BFS.
    adj=[set() for _ in range(n)]
    for a,b in edges: adj[a].add(b)
    ans=set()
    for s in range(n):
        seen=set(); stack=list(adj[s])
        while stack:
            u=stack.pop()
            if u not in seen:
                seen.add(u); stack.extend(adj[u])
        ans.update((s,u) for u in seen)
    return ans


def _check_poset(goal,c):
    _ok(set(goal)=={"kind","order","relations"} and c.get("kind")=="poset_derivation",
        "invalid weak order-labeling contract")
    n=_integer(goal["order"],2,9)
    rs=goal["relations"]
    _ok(type(rs) is list and len(rs)<=n*(n-1), "invalid poset relation count")
    for e in rs:
        _ok(type(e) is list and len(e)==2 and all(type(v) is int and 0<=v<n for v in e) and
            e[0]!=e[1],"invalid poset edge")
    rs=list(map(tuple,rs)); order=_reach(n,rs)
    _ok(len(rs)==len(set(rs)) and all(i!=j for i,j in order), "invalid finite order")
    m=c.get("reformulation")
    _ok(type(m) is dict and m.get("status")=="reformulated" and
        m.get("relation")=="equivalence" and m.get("target_relation")=="equivalence",
        "unverified change of order coordinates")
    a,t=m.get("certificate"),m.get("target")
    _ok(type(a) is dict and a.get("kind")=="order_fiber_coordinates" and
        type(t) is dict and t.get("kind")=="lattice_slice_count", "invalid coordinate receipt")
    pivot,axes=a.get("pivot"),a.get("axes")
    _ok(type(pivot) is int and type(axes) is list and all(type(v) is int for v in axes)
        and sorted([pivot,*axes])==list(range(n)), "labels are not bijectively represented")
    names=["x"+str(v) for v in axes]
    _ok(t.get("dimensions")==names and type(t.get("facets")) is list, "axes differ from target")
    eq={s:set() for s in names}; fset=set()
    for f in t["facets"]:
        _ok(type(f) is dict and set(f)=={"axis","coeff"} and f.get("axis") in eq and
            type(f.get("coeff")) is list and len(f["coeff"])==4 and all(type(k) is int for k in f["coeff"]),
            "invalid target coordinate facet")
        ax=f["axis"]; entry=tuple(f["coeff"]); eq[ax].add(entry)
    for x,label in zip(names,axes):
        constraints=eq[x]
        bounds={(-1,0,0,0),(1,0,-1,-1)}
        allowed=bounds | {(1,-1,0,0),(-1,1,0,0)}
        _ok(bounds<=constraints<=allowed,"label interval or incidence mismatch")
        if (1,-1,0,0) in constraints: fset.add((label,pivot))
        if (-1,1,0,0) in constraints: fset.add((pivot,label))
    _ok(_reach(n,fset)==order, "not equivalent: missing or extra order comparisons")
    sub=c.get("child")
    _ok(type(sub) is dict,"missing independently verified slice derivation")
    info=_check_slice(t,sub)
    return {"scope":"all weak order-preserving labelings into [0,n) for every natural n",
            "comparabilities":len(order), "subproof":info}

def _check_packing(g,receipt):
    from .reformulation import verify_reformulation
    _ok(verify_reformulation(g,receipt) is True, "failed original graph packing replay")
    # The recognition checker uses explicit incidence, a primal packing and a
    # dual clique partition. Here the original set conflicts are reconstructed
    # independently and the exact stable-set value is computed on small graphs.
    if g["kind"]=="set_packing":
        items=g["sets"]; n=len(items)
        edges=[(i,j) for i in range(n) for j in range(i)
               if not set(items[i]).isdisjoint(items[j])]
    else:
        n,edges=g["order"],g["edges"]
    if n<=14:
        # Maximum stable set by deletion/contraction on bitmasks; empty and
        # isolated vertices need no special handling.
        adj=[0]*n
        for i,j in edges:
            adj[i]|=1<<j; adj[j]|=1<<i
        from functools import lru_cache
        @lru_cache(None)
        def mis(mask):
            if not mask: return 0
            bit=mask & -mask; i=bit.bit_length()-1; rem=mask^bit
            return max(mis(rem),1+mis(rem & ~adj[i]))
        m=mis((1<<n)-1)
        _ok(receipt["result"]["lower"] <= m <= receipt["result"]["upper"],
            "packing bound contradicted by full deletion recurrence")
        return {"scope":"original finite packing bounds","exact_oracle":m,
                "oracle_states":mis.cache_info().currsize}
    return {"scope":"original finite packing bounds","replay":"original-object inequalities"}

def _check_image(g,c):
    # Larger images rely on the specialization author's separate coefficient
    # proof; small products additionally undergo an exact Cartesian oracle here.
    from .specialization import verify_specialized
    _ok(verify_specialized(g,c) is True, "specialization proof failed")
    from itertools import product
    from math import prod
    domains = g["domains"]
    vol = prod(map(len,domains))
    if vol <= 10_000:
        ans = {sum(a*x for a,x in zip(g["weights"],v)) for v in product(*domains)
               if all(sum(a*x for a,x in zip(h["coeff"],v))+h["offset"] != 0
                      for h in g["avoid"])}
        _ok(type(c.get("lower")) is int and type(c.get("upper")) is int and
            c["lower"] <= len(ans) <= c["upper"], "bound contradicted by independent enumeration")
        return {"scope":"finite restricted image bounds", "replay":"coefficient and exact enumeration",
                "tuples_checked":vol}
    return {"scope":"finite restricted image bounds","replay":"independent coefficient proof"}


def _check_drc(g,c):
    from itertools import combinations
    from .specialization import verify_specialized
    _ok(verify_specialized(g,c) is True, "dependent-random-choice arithmetic failed")
    a,b=g["left"],g["right"]
    # An exact independent finite enumeration of ALL qualifying incidence
    # matrices here is a second oracle, not the proof on larger parameters.
    if a*b<=12 and a<=5:
        checked=0
        lower=c["lower"]
        if lower<0 or lower>a:
            raise Reject("invalid subset size")
        subsets=tuple(combinations(range(a),lower)); r=g["subset_arity"]
        for mat in range(1<<(a*b)):
            if mat.bit_count()<g["edges_at_least"]: continue
            row=[(mat>>(b*i))&((1<<b)-1) for i in range(a)]
            bad=set()
            for ss in combinations(range(a),r):
                hits=(1<<b)-1
                for v in ss: hits &= row[v]
                if hits.bit_count()<g["neighbors_at_least"]: bad.add(ss)
            _ok(any(all(ss not in bad for ss in combinations(t,r)) for t in subsets),
                "universal bound contradicted by an admissible graph")
            checked+=1
        return {"scope":"universal existence lower bound for the stated bipartite parameters",
                "qualifying_graphs_independently_tested":checked}
    return {"scope":"universal existence lower bound for the stated bipartite parameters",
            "replay":"exact moment bound and alteration calculation"}

def verify_packet(problem, certificate):
    """Independently decide admissibility. No model, callouts, files or cache."""
    try:
        _ok(type(problem) is dict and type(certificate) is dict, "expected two JSON objects")
        if problem.get("kind") == "polynomial_antidifference":
            findings = _check_delta(problem, certificate)
        elif problem.get("kind") == "binomial_moment":
            findings = _check_stein(problem, certificate)
        elif problem.get("kind") == "lattice_slice_count":
            findings = _check_slice(problem, certificate)
        elif problem.get("kind") == "poset_order_count":
            findings = _check_poset(problem,certificate)
        elif problem.get("kind") in ("independent_set","set_packing"):
            findings = _check_packing(problem,certificate)
        elif problem.get("kind") == "bipartite_common_neighborhood":
            findings = _check_drc(problem,certificate)
        elif problem.get("kind") == "restricted_linear_image":
            findings = _check_image(problem, certificate)
        else:
            raise Reject("unsupported formal contract")
        return {"accepted": True, "verified": True, **findings}
    except (Reject, ValueError, TypeError, ArithmeticError, RecursionError, KeyError) as e:
        return {"accepted": False, "verified": False, "reason": str(e)}


def verify_counterexample(problem, candidate, witness):
    """Certify a *proposal failure*, never nonexistence of another primitive."""
    try:
        _ok(type(problem) is dict and set(problem)=={"kind","variables","index","terms"} and
            problem["kind"]=="polynomial_antidifference", "not a supported original goal")
        _ok(type(candidate) is dict and candidate.get("kind")=="polynomial_difference_identity",
            "expected a polynomial primitive proposal")
        xs,j=_vars(problem["variables"],problem["index"])
        _ok(candidate.get("variables")==list(xs) and candidate.get("index")==xs[j],"ring mismatch")
        _ok(type(witness) is dict and witness.get("kind")=="primitive_obstruction" and
            witness.get("failure") in ("difference","normalization"), "invalid obstruction kind")
        pts=witness.get("point")
        _ok(type(pts) is list and len(pts)==len(xs) and
            all(type(x) is int and abs(x)<=10**6 for x in pts), "invalid evaluation point")
        p=_poly(problem["terms"],len(xs)); f=_poly(candidate.get("primitive"),len(xs))
        fw=_value(f,pts)
        if witness["failure"]=="normalization":
            return pts[j]==0 and fw!=0
        step=pts.copy(); step[j]+=1
        return _value(f,step)-fw != _value(p,pts)
    except (ValueError,TypeError,ArithmeticError,KeyError,RecursionError):
        return False
