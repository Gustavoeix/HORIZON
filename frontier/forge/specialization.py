"""A reusable polynomial certificate for restricted images of finite integer grids.

A tuple is valid when all supplied integer affine forms are nonzero. Bound
the size of its weighted-sum image, not the number of valid tuples. Search
multiplies truncated polynomials; replay uses a mixed finite difference.
See docs/FORGE-GRID-IMAGE.md for proof and finite caps. No solver dependency.
"""
from hashlib import sha256
from itertools import combinations, product
from fractions import Fraction
from math import comb, factorial, gcd, prod
import json

SCHEME = "forge.integer-grid-image.v1"
KIND = "restricted_linear_image"

def _int(x, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("integer outside finite contract")
    return x

def _json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)

def _read(problem):
    if type(problem) is not dict or set(problem) != {"kind", "domains", "weights", "avoid"} or problem["kind"] != KIND:
        raise ValueError("expected restricted_linear_image with domains, weights, avoid")
    rows = problem["domains"]
    if type(rows) is not list or not 1 <= len(rows) <= 8:
        raise ValueError("one to eight finite integer domains")
    xs = []
    for row in rows:
        if type(row) is not list or not 1 <= len(row) <= 64:
            raise ValueError("domain lengths must be in 1..64")
        y = sorted(_int(a, -1000000, 1000000) for a in row)
        if len(set(y)) != len(y):
            raise ValueError("domain must be a set")
        xs.append(tuple(y))
    n = len(xs)
    def vector(v):
        if type(v) is not list or len(v) != n:
            raise ValueError("wrong affine vector arity")
        return tuple(_int(a, -1000, 1000) for a in v)
    w = vector(problem["weights"])
    raw = problem["avoid"]
    if type(raw) is not list or len(raw) > 40:
        raise ValueError("at most forty affine avoidance predicates")
    forms = []
    for f in raw:
        if type(f) is not dict or set(f) != {"coeff", "offset"}:
            raise ValueError("expected coeff and offset")
        forms.append((vector(f["coeff"]), _int(f["offset"], -1000000, 1000000)))
    # Normalize proportional predicates; discharge forms which are constants
    # on the grid (including when a variable has a singleton domain).
    norm = set()
    for v, b in forms:
        b += sum(a * row[0] for a, row in zip(v, xs) if len(row) == 1)
        u = tuple(a if len(row) > 1 else 0 for a, row in zip(v, xs))
        if not any(u):
            if not b:
                return xs, w, (), True
            continue
        g = gcd(*u, b)
        if next(a for a in u if a) < 0:
            g = -g
        norm.add((tuple(a//g for a in u), b//g))
    return xs, w, tuple(sorted(norm)), False

def _edges(xs, forms):
    edges = set()
    for v, b in forms:
        ix = [i for i in range(len(xs)) if v[i]]
        if len(ix) == 2 and b == 0:
            i,j = ix
            if v[i] == -v[j] and xs[i] == xs[j]:
                edges.add((i, j))
    return edges

def _partition(xs, w, edges):
    """Greedy clique partition (not asserted optimal); certificate is explicit."""
    n = len(xs)
    left = set(range(n))
    blocks = []
    while left:
        i = min(left, key=lambda i: (-sum(tuple(sorted((i,j))) in edges for j in left), i))
        block = [i]
        for j in sorted(left - {i}, key=lambda j: (-abs(w[j]), j)):
            if all(tuple(sorted((j,k))) in edges for k in block):
                block.append(j)
        left -= set(block)
        blocks.append(sorted(block))
    return blocks

def _range(xs, w, blocks):
    """Rearrangement bounds padded by zero weights for unused labels."""
    lo = hi = 0
    for block in blocks:
        values = xs[block[0]]
        if len(block) > len(values):
            return None
        weights = sorted([w[i] for i in block] + [0] * (len(values) - len(block)))
        lo += sum(a*b for a,b in zip(weights, reversed(values)))
        hi += sum(a*b for a,b in zip(weights, values))
    stride = 0
    for a, row in zip(w, xs):
        for x in row[1:]:
            stride = gcd(stride, a*(x-row[0]))
    # All possible images live on the same lattice. A singleton image may
    # have zero difference ideal; use stride 1 and the same range endpoints.
    return (lo, hi, stride or 1)

def _range_replay(xs, weights, blocks):
    """Layer-cake bound: write each label as its minimum plus threshold gaps.

    At a threshold admitting t labels, exactly t of the padded weights are
    selected. Their sum is bounded by the t smallest/largest weights,
    regardless of which distinct assignment the producer chose.
    """
    total_lo=total_hi=0
    stride=0
    for B in blocks:
        row = xs[B[0]]
        padded=sorted([weights[i] for i in B]+[0]*(len(row)-len(B)))
        total_lo+=row[0]*sum(padded)
        total_hi+=row[0]*sum(padded)
        low_prefix=[0]
        high_prefix=[0]
        for i in range(len(padded)):
            low_prefix.append(low_prefix[-1]+padded[i])
            high_prefix.append(high_prefix[-1]+padded[-1-i])
        for j in range(1,len(row)):
            gap=row[j]-row[j-1]
            total_lo+=gap*low_prefix[len(row)-j]
            total_hi+=gap*high_prefix[len(row)-j]
    for a,row in zip(weights,xs):
        for j in range(1,len(row)):
            stride=gcd(stride,abs(a*(row[j]-row[j-1])))
    return total_lo,total_hi,stride or 1

class _Empty(Exception):
    pass

class _Meter:
    def __init__(self, limit):
        self.limit, self.used = _int(limit, 0, 2000000), 0

    def take(self, n=1):
        if self.used+n > self.limit:
            raise _Empty()
        self.used += n

def _multiply(poly, coefficients, cap, meter):
    # Quotient by x_i^(cap_i+1): all exponents grow, so truncated states
    # cannot contribute to any valid alpha in later products.
    nxt = {}
    nonzero = [(i, a) for i,a in enumerate(coefficients) if a]
    for alpha, v in poly.items():
        for i,a in nonzero:
            meter.take()
            if alpha[i] >= cap[i]:
                continue
            mon = (*alpha[:i], alpha[i]+1, *alpha[i+1:])
            nxt[mon] = nxt.get(mon, 0) + a*v
            if len(nxt) > 40000:
                raise _Empty()
    return {m:c for m,c in nxt.items() if c}

def _replay_terms(alpha):
    return prod(i+1 for i in alpha)

def _mixed_difference(vectors, w, k, alpha):
    """Coefficient * product(alpha!) for degree exactly sum(alpha).
    
    Coordinates b_i lie on 0..alpha_i, not in the problem domains.
    Variables with exponent higher than alpha_i must have another exponent
    below its alpha, which annihilates that monomial in the mixed difference.
    """
    signs = [[(-1 if (v-b) % 2 else 1)*comb(v,b) for b in range(v+1)] for v in alpha]
    nz = [[(i,c) for i,c in enumerate(v) if c] for v in vectors]
    weights = [(i,c) for i,c in enumerate(w) if c]
    total = 0
    for b in product(*(range(v+1) for v in alpha)):
        val = 1
        for row in nz:
            val *= sum(c*b[i] for i,c in row)
            if not val:
                break
        if val:
            val *= pow(sum(c*b[i] for i,c in weights), k)
            total += val*prod(signs[i][v] for i,v in enumerate(b))
    return total

def _stamp(p):
    return sha256(_json(p).encode("utf-8")).hexdigest()

def _components(p):
    """Connected components of the raw avoidance-variable incidence graph."""
    n = len(p["domains"])
    adjacency=[set() for _ in range(n)]
    for f in p["avoid"]:
        indices=[i for i,x in enumerate(f["coeff"]) if x]
        for i in indices:
            adjacency[i].update(indices)
    unseen=set(range(n))
    out=[]
    while unseen:
        q=[min(unseen)]
        found=set(q)
        for i in q:
            add=adjacency[i]-found
            q.extend(sorted(add))
            found.update(add)
        unseen-=found
        out.append(sorted(found))
    return out

def _subproblem(p, indices):
    keep=set(indices)
    predicates=[]
    for f in p["avoid"]:
        support={i for i,x in enumerate(f["coeff"]) if x}
        if support and support<=keep or not support and 0 in keep:
            predicates.append({"coeff":[f["coeff"][i] for i in indices], "offset":f["offset"]})
    return {"kind":KIND, "domains":[p["domains"][i] for i in indices],
            "weights":[p["weights"][i] for i in indices],"avoid":predicates}

def _shape(p, blocks, interval, witness, reason):
    if interval is None:
        lo, hi, stride, upper = None,None,None,0
    else:
        lo,hi,stride = interval
        upper = (hi-lo)//stride+1
    if witness is not None and "components" in witness:
        children = [entry["certificate"] for entry in witness["components"]]
        lower = (1+sum(c["lower"]-1 for c in children)) if all(c["lower"] for c in children) else 0
        upper = min(upper, prod(c["upper"] for c in children))
    else:
        lower = 0 if witness is None else witness["k"]+1
    return {"scheme": SCHEME, "goal": _stamp(p), "partition": blocks,
            "range": None if interval is None else [lo,hi], "lattice_step": stride,
            "coefficient_witness": witness, "empty_reason": reason,
            "lower": lower, "upper": upper, "exact": lower == upper}

def _solve_connected(problem, *, budget=100000):
    """Search a polynomial proof. Budget counts transitions and replay grid nodes.

    Small polynomial-check bounds may leave a valid but loose interval. Unknown
    families raise ValueError instead of certifying anything outside the contract.
    """
    xs, w, forms, forced = _read(problem)
    meter = _Meter(budget)
    edges = _edges(xs, forms)
    blocks = _partition(xs,w,edges)
    interval = None if forced else _range(xs,w,blocks)
    reason = ("identically_zero_avoidance" if forced else "clique_larger_than_domain") if interval is None else None
    best = None
    # Keep an independent-replay budget available for the strongest retained
    # witness. Never mistake a timeout for an empty image.
    replay_cost = 0
    if interval is not None:
        lo,hi,stride = interval
        upper = (hi-lo)//stride+1
        cap = tuple(len(row)-1 for row in xs)
        poly = {(0,)*len(xs):1}
        vectors = tuple(v for v,b in forms)
        try:
            for v in vectors:
                poly = _multiply(poly,v,cap,meter)
                if not poly:
                    break
            for k in range(min(sum(cap)-len(vectors), 96)+1):
                if not poly:
                    break
                # Among equal-degree candidates choose a cheap independent
                # replay, with deterministic lexicographic tie breaking.
                meter.take(len(poly))
                a = min(poly, key=lambda a: (_replay_terms(a), a))
                cost = _replay_terms(a)
                if cost <= 32768 and cost <= budget-meter.used:
                    best = dict(k=k, alpha=list(a), coefficient=poly[a])
                    replay_cost = cost
                    # Reclaim previously reserved replay: all reservations
                    # are based on the total original budget.
                    meter.limit = budget - replay_cost
                if k+1 >= upper or not any(w) or k == 96:
                    break
                poly = _multiply(poly,w,cap,meter)
        except _Empty:
            pass
    cert = _shape(problem,blocks,interval,best,reason)
    # A published certificate must replay. Charge only replay grid nodes;
    # shape/validation and Python arithmetic are separately covered by wall time.
    if not verify_specialized(problem,cert):
        raise ArithmeticError("independent specialization replay rejected generated certificate")
    return {"status":"proved" if cert["exact"] else "bounded",
            "work":meter.used+replay_cost, "generation_work":meter.used,
            "verification_work":replay_cost, "certificate":cert,
            "claim":{"kind":"restricted_image_cardinality_interval","lower":cert["lower"],"upper":cert["upper"]}}

def _solve_grid(problem, *, budget=100000):
    """Factor independent avoidance components, then compose checked image bounds.

    Each local checker is paid for twice on the separated route: upon generating
    the local certificate and again at the parent independent proof boundary.
    On small budgets or connected instances, use the direct coefficient route.
    """
    xs,w,forms,forced=_read(problem)
    meter=_Meter(budget)
    groups=_components(problem)
    if forced or len(groups)<2 or budget < 4*len(groups):
        return _solve_connected(problem,budget=budget)
    blocks=_partition(xs,w,_edges(xs,forms))
    interval=_range(xs,w,blocks)
    if interval is None:
        return _solve_connected(problem,budget=budget)
    entries=[]; local_generation=0; verification=0
    remaining=budget
    for j,indices in enumerate(groups):
        # Reserve room for exactly the same number of finite-difference grid
        # evaluations on the second (root) replay. No double charging for work
        # unrelated to the local certificate, and no overlapping instances.
        allocation=remaining//(2*(len(groups)-j))
        sub=_subproblem(problem,indices)
        r=_solve_connected(sub,budget=allocation)
        remaining-=r["work"]+r["verification_work"]
        local_generation+=r["generation_work"]
        verification+=2*r["verification_work"]
        entries.append({"coordinates":indices, "certificate":r["certificate"]})
    cert=_shape(problem,blocks,interval,{"components":entries},None)
    if not verify_specialized(problem,cert):
        raise ArithmeticError("independent separation replay failed")
    return {"status":"proved" if cert["exact"] else "bounded",
            "work":local_generation+verification,"generation_work":local_generation,
            "verification_work":verification,"certificate":cert,
            "claim":{"kind":"restricted_image_cardinality_interval","lower":cert["lower"],"upper":cert["upper"]}}

def _verify_grid(problem, certificate):
    """Independent exact replay. Never re-run the search/partition algorithm."""
    try:
        xs, w, forms, forced = _read(problem)
        if type(certificate) is not dict or set(certificate) != {"scheme","goal","partition","range","lattice_step","coefficient_witness","empty_reason","lower","upper","exact"}:
            return False
        if certificate["scheme"] != SCHEME or certificate["goal"] != _stamp(problem):
            return False
        blocks = certificate["partition"]
        n=len(xs)
        if type(blocks) is not list or not 1<=len(blocks)<=n or any(type(B) is not list or not 1<=len(B)<=n for B in blocks):
            return False
        ind = [_int(x,0,n-1) for B in blocks for x in B]
        if sorted(ind) != list(range(n)):
            return False
        for B in blocks:
            # Check equality exclusion directly on each diagonal as an affine
            # identity with a nonzero slope, rather than trust the clique finder.
            for i,j in combinations(B,2):
                if xs[i] != xs[j] or not any(b==0 and v[i] and v[i]==-v[j] and
                        sum(bool(x) for x in v)==2 for v,b in forms):
                    return False
        excess = any(len(B)>len(xs[B[0]]) for B in blocks)
        if forced or excess:
            expected=_shape(problem,blocks,None,None,"identically_zero_avoidance" if forced else "clique_larger_than_domain")
        else:
            interval = _range_replay(xs,w,blocks)
            t=certificate["coefficient_witness"]
            if type(t) is dict and set(t)=={"components"}:
                # Do not assume the searcher's partition is canonical. Check
                # that it is a strict decomposition and no retained premise
                # crosses a cut. A forged split of an edge is not admissible.
                children=t["components"]
                if type(children) is not list or not 2<=len(children)<=n:
                    return False
                allvars=[]
                owner={}
                for j,entry in enumerate(children):
                    if type(entry) is not dict or set(entry)!={"coordinates","certificate"}:
                        return False
                    I=entry["coordinates"]
                    if type(I) is not list or not 1<=len(I)<n:
                        return False
                    for i in I:
                        allvars.append(_int(i,0,n-1)); owner[i]=j
                if sorted(allvars)!=list(range(n)):
                    return False
                if any(len({owner[i] for i,a in enumerate(f["coeff"]) if a})>1 for f in problem["avoid"]):
                    return False
                for entry in children:
                    if not verify_specialized(_subproblem(problem,entry["coordinates"]),entry["certificate"]):
                        return False
            elif t is not None:
                if type(t) is not dict or set(t)!={"k","alpha","coefficient"} or type(t["alpha"]) is not list or len(t["alpha"])!=n:
                    return False
                k = _int(t["k"],0,96)
                a = tuple(_int(x,0,len(vals)-1) for x,vals in zip(t["alpha"],xs))
                c = t["coefficient"]
                if type(c) is not int or c==0 or c.bit_length()>16384 or sum(a)!=k+len(forms) or _replay_terms(a)>32768:
                    return False
                if _mixed_difference(tuple(v for v,b in forms), w,k,a) != c*prod(factorial(x) for x in a):
                    return False
            expected = _shape(problem,blocks,interval,t,None)
        return expected["lower"] <= expected["upper"] and _json(expected)==_json(certificate)
    except (ArithmeticError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        return False

# A second, graph-free contract: prove an existential statement for all simple
# bipartite graphs with fixed part sizes and an edge lower bound. No RNG needed.
DRC_KIND="bipartite_common_neighborhood"
DRC_SCHEME="forge.uniform-bipartite-drc.v1"
_PROBS=((1,1),(3,4),(1,2),(1,4),(1,8),(1,16),(1,32))

def _read_drc(p):
    if (type(p) is not dict or set(p)!={"kind","left","right","edges_at_least",
            "subset_arity","neighbors_at_least","target"} or p["kind"]!=DRC_KIND):
        raise ValueError("invalid common-neighborhood contract")
    a=_int(p["left"],2,4096)
    b=_int(p["right"],1,4096)
    m=_int(p["edges_at_least"],0,a*b)
    r=_int(p["subset_arity"],2,min(16,a))
    k=_int(p["neighbors_at_least"],1,b)
    u=_int(p["target"],1,a)
    return a,b,m,r,k,u

def _balanced_binomial(n,m,h):
    d,s=divmod(m,n)
    return (n-s)*comb(d,h)+s*comb(d+1,h)

def _ceil(q):
    return -(-q.numerator//q.denominator)

def _drc_shape(p,lower,method,witness):
    return {"scheme":DRC_SCHEME,"goal":_stamp(p),"method":method,"witness":witness,
            "lower":lower,"upper":p["left"],"target":p["target"],
            "proves_target":lower>=p["target"]}

def _solve_drc(p,budget):
    a,b,m,r,k,u=_read_drc(p)
    _int(budget,0,2000000)
    best=_drc_shape(p,r-1,"fewer_than_r",None)
    work=rw=0
    if m==a*b:
        best=_drc_shape(p,a,"complete_bipartite",None)
    elif budget>=a+b+3:
        # Sum over right vertices of r-stars, then bound how many left
        # r-sets can have fewer than k common right neighbors.
        nr=comb(a,r)
        total_stars=_balanced_binomial(b,m,r)
        bad=(b*nr-total_stars)//(b-k+1)
        for t in range(min(k,24)+1):
            z=comb(b,t)
            good_x=_balanced_binomial(a,m,t)
            bad_x=bad*comb(k-1,t)
            for pnum,pden in _PROBS:
                if work+1+a+b+2>budget:
                    break
                work+=1
                survive=Fraction(pnum*good_x,pden*z)
                discard=Fraction(pnum**r*bad_x,pden**r*z)
                size=_ceil(survive-discard)
                if size>best["lower"]:
                    w={"right_sample":t,"keep":[pnum,pden],"bad_sets_cap":bad,
                       "star_count_floor":total_stars,"sampled_mass_floor":good_x}
                    best=_drc_shape(p,size,"sampling_and_alteration",w)
                    rw=a+b+2
            else:
                continue
            break
    if not _verify_drc(p,best):
        raise ArithmeticError("independent DRC replay rejected generated certificate")
    return {"status":"proved" if best["proves_target"] else "bounded","work":work+rw,
            "generation_work":work,"verification_work":rw,"certificate":best,
            "claim":{"kind":"universal_common_neighborhood","lower":best["lower"],"target":u}}

def _minorant(n,card,minimum_edges,t):
    """Replay a discrete supporting line on every allowed degree, not a graph."""
    d=minimum_edges//n
    slope=comb(d,t-1) if t else 0
    offset=comb(d,t)-slope*d
    for h in range(card+1):
        if comb(h,t)<offset+slope*h:
            raise ArithmeticError("degree minorant fails")
    # slope is nonnegative, so an edge *lower* bound is sufficient.
    return n*offset+slope*minimum_edges

def _verify_drc(p,c):
    try:
        a,b,m,r,k,u=_read_drc(p)
        if type(c) is not dict or set(c)!={"scheme","goal","method","witness","lower","upper","target","proves_target"}:
            return False
        if c["method"]=="complete_bipartite" and m==a*b:
            expected=_drc_shape(p,a,"complete_bipartite",None)
        elif c["method"]=="fewer_than_r":
            expected=_drc_shape(p,r-1,"fewer_than_r",None)
        elif c["method"]=="sampling_and_alteration":
            w=c["witness"]
            if type(w) is not dict or set(w)!={"right_sample","keep","bad_sets_cap","star_count_floor","sampled_mass_floor"}:
                return False
            t=_int(w["right_sample"],0,min(b,24))
            if type(w["keep"]) is not list or len(w["keep"])!=2:
                return False
            den=_int(w["keep"][1],1,64); num=_int(w["keep"][0],1,den)
            star=_minorant(b,a,m,r)
            mass=_minorant(a,b,m,t)
            N=comb(a,r)
            cap=(b*N-star)//(b-k+1)
            # Cross-multiply the expectation inequality before taking ceilings.
            numer=num*den**(r-1)*mass - num**r*cap*comb(k-1,t)
            denom=den**r*comb(b,t)
            size=(numer+denom-1)//denom
            if not 0<=size<=a: return False
            expected=_drc_shape(p,size,c["method"],
                {"right_sample":t,"keep":[num,den],"bad_sets_cap":cap,
                 "star_count_floor":star,"sampled_mass_floor":mass})
        else:
            return False
        return _json(c)==_json(expected)
    except (ArithmeticError,TypeError,ValueError,KeyError,RecursionError):
        return False

def solve_specialized(problem, *, budget=100000):
    if type(problem) is dict and problem.get("kind")==DRC_KIND:
        return _solve_drc(problem,budget)
    return _solve_grid(problem,budget=budget)

def verify_specialized(problem, certificate):
    if type(problem) is dict and problem.get("kind")==DRC_KIND:
        return _verify_drc(problem,certificate)
    return _verify_grid(problem,certificate)
