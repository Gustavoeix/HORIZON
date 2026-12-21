"""Constructive, scoped representation changes. Search is not trusted as a proof.

lattice_slice_count counts integer tuples (k, y_1,...,y_m) for each n >= 0:
0 <= k < n and a*y_i + b*k + c*n <= d, with integral a,b,c,d and |a|=1.
No floor, unbounded fiber or crossed affine envelopes are silently approximated.
set_packing and independent_set are finite, unweighted, labelled problems.
"""
from collections import deque
from fractions import Fraction
from itertools import combinations
from re import fullmatch


class _OutOfWork(Exception):
    pass


class _Work:
    def __init__(self, limit):
        if type(limit) is not int or not 0 <= limit <= 10_000_000:
            raise ValueError("budget must be an integer in [0, 10000000]")
        self.limit = limit
        self.n = 0

    def tick(self, n=1):
        if self.n + n > self.limit:
            raise _OutOfWork
        self.n += n


def _ints(v, length):
    return (isinstance(v, (tuple, list)) and len(v) == length and
            all(type(x) is int and x.bit_length() <= 128 for x in v))


def _exact_keys(d, keys):
    return isinstance(d, dict) and set(d) == set(keys)


def _slice(p):
    if not _exact_keys(p, ("kind", "dimensions", "facets")) or p["kind"] != "lattice_slice_count":
        raise ValueError("expected lattice_slice_count")
    axes, facets = p["dimensions"], p["facets"]
    if (not isinstance(axes, list) or not 1 <= len(axes) <= 8 or
        not all(isinstance(s, str) and fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", s)
                and s not in {"n", "k"} for s in axes) or len(set(axes)) != len(axes)):
        raise ValueError("expected 1..8 distinct axis names")
    if not isinstance(facets, list) or len(facets) > 64:
        raise ValueError("unsupported facet count")
    by_axis = {x: ([], []) for x in axes}
    for i, f in enumerate(facets):
        if (not _exact_keys(f, ("axis", "coeff")) or f["axis"] not in by_axis or
            not _ints(f["coeff"], 4) or abs(f["coeff"][0]) != 1):
            raise ValueError("invalid integral unit-coordinate facet")
        a, b, c, d = f["coeff"]
        # y >= b*k+c*n-d when a=-1; y <= -b*k-c*n+d when a=1.
        by_axis[f["axis"]][(a + 1)//2].append((i, (-a*b, -a*c, a*d)))
    return axes, by_axis


def _diff(x, y, shift=0):
    return x[0]-y[0], x[1]-y[1], x[2]-y[2]+shift


def _nonnegative(t):
    # Cone coordinates (k, n-1-k) independently range over nonnegative integers.
    b, c, d = t
    return b+c >= 0 and c >= 0 and c+d >= 0


def _choose(rows, sign, budget):
    for idx, vec in rows:
        for _, other in rows:
            budget.tick()
            if not _nonnegative(_diff(vec, other) if sign == 1 else _diff(other, vec)):
                break
        else:
            return idx, vec
    return None


def _encode(poly):
    return [[str(v), list(e)] for e, v in sorted(poly.items()) if v]


def _decode(terms, dim, maxdeg):
    if not isinstance(terms, list) or len(terms) > 256:
        raise ValueError("bad polynomial")
    poly = {}
    for row in terms:
        if (not isinstance(row, (list, tuple)) or len(row) != 2 or
            not _ints(row[1], dim) or min(row[1]) < 0 or sum(row[1]) > maxdeg):
            raise ValueError("bad monomial")
        coeff, exps = row
        if type(coeff) is int and coeff.bit_length() <= 4096:
            coeff = str(coeff)
        if (not isinstance(coeff, str) or len(coeff) > 1300 or
            not fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", coeff)):
            raise ValueError("bad rational")
        e = tuple(exps)
        if e in poly:
            raise ValueError("repeated monomial")
        poly[e] = Fraction(coeff)
    return {k:v for k,v in poly.items() if v}


def _peval(poly, *xs):
    return sum(v*_powers(e, xs) for e,v in poly.items())


def _powers(exp, xs):
    value = 1
    for e, x in zip(exp, xs):
        value *= x**e
    return value


def _slice_search(p, w):
    axes, by_axis = _slice(p)
    active = []
    poly = {(0,0): 1}
    for ax in axes:
        lows, highs = by_axis[ax]
        low, high = _choose(lows, 1, w), _choose(highs, -1, w)
        if low is None or high is None:
            return {"status":"open", "reason":"unbounded fiber or a piecewise envelope is needed"}
        width = _diff(high[1], low[1], 1)
        if not _nonnegative(width):
            return {"status":"open", "reason":"nonnegative fiber cardinality not established on entire cone"}
        b,c,d = width
        prod = {}
        for (i,j), v in poly.items():
            for I,J,coeff in ((1,0,b),(0,1,c),(0,0,d)):
                w.tick()
                if coeff:
                    ex = i+I, j+J
                    prod[ex] = prod.get(ex, 0) + coeff*v
        poly = {ex:v for ex,v in prod.items() if v}
        active.append({"axis":ax, "lower":low[0], "upper":high[0]})
    return {"status":"reformulated", "relation":"equivalence", "target_relation":"sufficient",
            "interpretation":"original count equals the finite sum; an antidifference is a sufficient witness",
            "target":{"kind":"polynomial_antidifference", "variables":["k","n"],
                      "index":"k", "terms":_encode(poly)},
            "certificate":{"kind":"slice_fibers", "active":active}}


def _slice_check(p, r):
    """Affine sign at vertex/two rays, then degree-bounded grid identity.
    This checker neither chooses facets nor multiplies sparse polynomials."""
    axes, by_axis = _slice(p)
    if (r.get("status") != "reformulated" or r.get("relation") != "equivalence" or
        r.get("target_relation") != "sufficient"):
        return False
    t, cert = r["target"], r["certificate"]
    if (not _exact_keys(t, ("kind","variables","index","terms")) or
        t["kind"] != "polynomial_antidifference" or t["variables"] != ["k","n"] or
        t["index"] != "k" or cert["kind"] != "slice_fibers"):
        return False
    a = cert["active"]
    if not isinstance(a, list) or len(a) != len(axes):
        return False
    poly = _decode(t["terms"], 2, len(axes))
    selected = []
    for ax, rec in zip(axes, a):
        if not _exact_keys(rec, ("axis","lower","upper")) or rec["axis"] != ax:
            return False
        il, ih = rec["lower"], rec["upper"]
        if type(il) is not int or type(ih) is not int:
            return False
        lows, highs = (dict(v) for v in by_axis[ax])
        if il not in lows or ih not in highs:
            return False
        low, high = lows[il], highs[ih]
        def ev(v, u, n):
            return v[0]*u+v[1]*n+v[2]
        # For affine f, f>=0 on the translated cone iff value at its vertex
        # and both directional increments are nonnegative.
        for pos, neg, off in ([(low, other, 0) for other in lows.values()] +
                              [(other, high, 0) for other in highs.values()] +
                              [(high, low, 1)]):
            vals = [ev(pos,k,n)-ev(neg,k,n)+off for k,n in ((0,1),(1,2),(0,2))]
            if vals[0] < 0 or min(vals[1:]) < vals[0]:
                return False
        selected.append((low, high))
    # Polynomial separately of degree <= number of axes in either variable;
    # equality on a Cartesian grid of size d+1 per axis proves identity.
    for k in range(len(axes)+1):
        for n in range(len(axes)+1):
            v = 1
            for lo,hi in selected:
                v *= 1 + (hi[0]-lo[0])*k + (hi[1]-lo[1])*n + hi[2]-lo[2]
            if _peval(poly, k, n) != v:
                return False
    return True


def _source_graph(p, work=None):
    if not isinstance(p, dict):
        raise ValueError("expected a problem mapping")
    if p.get("kind") == "set_packing" and _exact_keys(p, ("kind","sets")):
        rows = p["sets"]
        if not isinstance(rows,list) or len(rows)>128:
            raise ValueError("expected at most 128 indexed sets")
        family = []
        for row in rows:
            if (not isinstance(row,list) or len(row)>128 or
                any(type(t) not in (str,int) or len(str(t))>128 for t in row) or
                len(set(row)) != len(row)):
                raise ValueError("supports must be sets of bounded string or integer labels")
            family.append(frozenset(row))
        if work is not None:
            work.tick(len(rows)*(len(rows)-1)//2)
        return len(rows), {(i,j) for i,j in combinations(range(len(rows)),2) if family[i] & family[j]}
    if p.get("kind") == "independent_set" and _exact_keys(p, ("kind","order","edges")):
        n = p["order"]
        if type(n) is not int or not 0 <= n <= 128 or not isinstance(p["edges"], list) or len(p["edges"])>8128:
            raise ValueError("invalid simple graph order or edges")
        if work is not None:
            work.tick(len(p["edges"]))
        edges = set()
        for pair in p["edges"]:
            if not _ints(pair, 2) or min(pair)<0 or max(pair)>=n or pair[0]==pair[1]:
                raise ValueError("expected undirected edges on 0..order-1")
            edge=tuple(sorted(pair))
            if edge in edges:
                raise ValueError("repeated edge")
            edges.add(edge)
        return n, edges
    raise ValueError("unsupported problem type or fields")


def _bipartite(adj, work):
    color={}
    for i in range(len(adj)):
        if i in color: continue
        color[i]=0
        queue=deque([i])
        while queue:
            x=queue.popleft()
            for y in sorted(adj[x]):
                work.tick()
                if y not in color:
                    color[y]=1-color[x]
                    queue.append(y)
                elif color[y]==color[x]:
                    return None
    return color


def _packing(p, w):
    n, edges = _source_graph(p, w)
    adj = [set() for _ in range(n)]
    for i,j in edges:
        adj[i].add(j); adj[j].add(i)
    # In the line graph of any simple bipartite graph, the common closed
    # neighborhood of the ends of a conflict edge is their unique full star:
    # three pairwise incident distinct root edges cannot be a triangle.
    groups=set()
    for i,j in sorted(edges):
        g=tuple(sorted({i,j} | (adj[i] & adj[j])))
        if g in groups: continue
        for u,v in combinations(g,2):
            w.tick()
            if (u,v) not in edges:
                return _packing_bounds(n,adj,w)
        groups.add(g)
    clusters=sorted(groups)
    incidence=[[] for _ in range(n)]
    for u,g in enumerate(clusters):
        for i in g:
            incidence[i].append(u)
    for i, ix in enumerate(incidence):
        if len(ix)>2: return _packing_bounds(n,adj,w)
        while len(ix)<2:
            ix.append(len(clusters)); clusters.append((i,))
    root=[set() for _ in clusters]
    tags={}
    for i,(u,v) in enumerate(incidence):
        if (u,v) in tags: return _packing_bounds(n,adj,w)
        root[u].add(v); root[v].add(u); tags[u,v]=i
    color=_bipartite(root,w)
    if color is None: return _packing_bounds(n,adj,w)
    # Validate the discovered incidence relation before optimizing.
    for i,j in combinations(range(n),2):
        w.tick()
        if bool(set(incidence[i]) & set(incidence[j])) != ((i,j) in edges):
            return _packing_bounds(n,adj,w)
    # Augmenting paths for maximum matching; alternating reachability for
    # the dual vertex cover. Equality is checked independently on the input.
    left=sorted(x for x in color if color[x]==0)
    mates={}
    for v in left:
        def augment(x, seen):
            for y in sorted(root[x]):
                w.tick()
                if y in seen: continue
                seen.add(y)
                if y not in mates or augment(mates[y],seen):
                    mates[y]=x
                    return True
            return False
        augment(v,set())
    pairs={(x,y) for y,x in mates.items()}
    reachable=set(left)-set(mates.values())
    q=deque(sorted(reachable))
    while q:
        x=q.popleft()
        for y in sorted(root[x]):
            w.tick()
            if (x,y) in pairs or y in reachable: continue
            reachable.add(y)
            if y in mates and mates[y] not in reachable:
                reachable.add(mates[y]); q.append(mates[y])
    cover=(set(left)-reachable) | (reachable & set(mates.keys()))
    chosen=sorted(tags[tuple(sorted((u,v)))] for u,v in pairs)
    buckets={v:[] for v in sorted(cover)}
    for i,(u,v) in enumerate(incidence):
        buckets[u if u in cover else v].append(i)
    return {"status":"verified","relation":"equivalence","method":"discovered_bipartite_line_graph",
            "result":{"lower":len(chosen),"upper":len(buckets)},
            "certificate":{"kind":"packing_sandwich","packing":chosen,"classes":list(buckets.values()),
                           "incidence":incidence,"vertex_colors":[color[i] for i in range(len(root))]}}


def _packing_bounds(n, adj, w):
    chosen=[]; classes=[]
    for u in sorted(range(n),key=lambda u:(len(adj[u]),u)):
        w.tick(1+len(chosen))
        if not any(v in adj[u] for v in chosen):
            chosen.append(u)
    for u in sorted(range(n),key=lambda u:(-len(adj[u]),u)):
        for c in classes:
            w.tick(len(c))
            if all(v in adj[u] for v in c):
                c.append(u); break
        else:
            classes.append([u])
    return {"status":"verified" if len(chosen)==len(classes) else "bounds",
            "relation":"sufficient","method":"clique_partition_bounds",
            "result":{"lower":len(chosen),"upper":len(classes)},
            "certificate":{"kind":"packing_sandwich","packing":sorted(chosen),"classes":classes}}


def _packing_check(p,r):
    n,edges=_source_graph(p)
    c=r["certificate"]; s=c["packing"]; cs=c["classes"]; val=r["result"]
    valid=lambda i:type(i) is int and 0<=i<n
    if (c["kind"]!="packing_sandwich" or not isinstance(s,list) or not all(map(valid,s)) or
        len(set(s))!=len(s) or not isinstance(cs,list) or
        any(not isinstance(a,list) or not a or not all(map(valid,a)) for a in cs)):
        return False
    if sorted(i for a in cs for i in a)!=list(range(n)): return False
    if any(tuple(sorted(e)) in edges for e in combinations(s,2)): return False
    if any(tuple(sorted(e)) not in edges for a in cs for e in combinations(a,2)): return False
    if not _exact_keys(val,["lower","upper"]) or not _ints([val["lower"],val["upper"]],2): return False
    if val["lower"]!=len(s) or val["upper"]!=len(cs): return False
    if r["status"]!=("verified" if len(s)==len(cs) else "bounds"): return False
    if r["method"]=="clique_partition_bounds":
        return r["relation"]=="sufficient" and "incidence" not in c and "vertex_colors" not in c
    if r["method"]!="discovered_bipartite_line_graph" or r["relation"]!="equivalence" or len(s)!=len(cs):
        return False
    # Explicitly verify both directions of the matching correspondence;
    # primal/dual counts are certified directly in the *original* problem.
    inc,colors=c["incidence"],c["vertex_colors"]
    if not isinstance(inc,list) or len(inc)!=n or not isinstance(colors,list) or len(colors)>2*n or any(type(x) is not int or x not in (0,1) for x in colors):
        return False
    if any(not _ints(e,2) or min(e)<0 or max(e)>=len(colors) or colors[e[0]]==colors[e[1]] for e in inc):
        return False
    pairs=[frozenset(e) for e in inc]
    if len(set(pairs))!=n: return False
    return all(bool(pairs[i]&pairs[j])==((i,j) in edges) for i,j in combinations(range(n),2))


def reformulate(problem, budget=100000):
    """Return a proof-carrying transform, a finite certified bound, or OPEN."""
    try:
        w = _Work(budget)
        result = (_slice_search(problem, w) if isinstance(problem,dict) and problem.get("kind")=="lattice_slice_count"
                  else _packing(problem, w))
        result["work"]=w.n
        return result
    except _OutOfWork:
        return {"status":"open","reason":"work budget exhausted","work":w.n}
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return {"status":"open","reason":str(e),"work":w.n if 'w' in locals() else 0}


def verify_reformulation(problem, receipt):
    """Validate direction, applicability and the mathematical claim without search."""
    try:
        if not isinstance(problem,dict) or not isinstance(receipt,dict): return False
        return (_slice_check(problem,receipt) if problem.get("kind")=="lattice_slice_count"
                else _packing_check(problem,receipt))
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,ZeroDivisionError):
        return False


def lift_reformulation(problem, receipt, primitive_terms):
    """Eliminate k from an antidifference witness; never certify an unchecked primitive."""
    if not verify_reformulation(problem,receipt) or problem.get("kind")!="lattice_slice_count":
        return {"status":"open","reason":"no checked slice reduction"}
    try:
        primitive=_decode(primitive_terms,2,len(problem["dimensions"])+1)
        result={}
        for (i,j),v in primitive.items():
            result[(i+j,)]=result.get((i+j,),0)+v
            if i==0: result[(j,)]=result.get((j,),0)-v
        lift={"status":"verified","certificate":{"kind":"telescoped_slice_count","primitive_terms":_encode(primitive)},
              "result":{"kind":"polynomial_count","variable":"n","terms":_encode(result)}}
        if verify_lift(problem,receipt,lift):
            return lift
    except (KeyError,TypeError,ValueError,ZeroDivisionError,OverflowError):
        pass
    return {"status":"open","reason":"primitive not verified against fiber count"}


def verify_lift(problem, receipt, lift):
    """Exact polynomial identity and boundary condition checks by unisolvent grids."""
    try:
        if (not verify_reformulation(problem,receipt) or problem["kind"]!="lattice_slice_count" or
            lift["status"]!="verified" or lift["certificate"]["kind"]!="telescoped_slice_count" or
            not _exact_keys(lift["result"],["kind","variable","terms"]) or
            lift["result"]["kind"]!="polynomial_count" or lift["result"]["variable"]!="n"):
            return False
        d=len(problem["dimensions"])
        p=_decode(receipt["target"]["terms"],2,d)
        f=_decode(lift["certificate"]["primitive_terms"],2,d+1)
        g=_decode(lift["result"]["terms"],1,d+1)
        # Delta in k reduces total degree by >=1. D+1 distinct values in
        # each coordinate establish the identity before telescoping, not
        # merely a pilot run at a few n. Endpoint polynomial degree <= d+1.
        for k in range(d+1):
            for n in range(d+1):
                if _peval(f,k+1,n)-_peval(f,k,n)!=_peval(p,k,n): return False
        return all(_peval(g,n)==_peval(f,n,n)-_peval(f,0,n) for n in range(d+2))
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,ZeroDivisionError):
        return False


def _order_relation(p):
    """Transitive closure of a strict finite order supplied by generating pairs."""
    if not _exact_keys(p, ["kind","order","relations"]) or p["kind"]!="poset_order_count":
        raise ValueError("expected poset_order_count")
    size, rel = p["order"], p["relations"]
    if type(size) is not int or not 2 <= size <= 9 or not isinstance(rel,list) or len(rel)>72:
        raise ValueError("expected 2..9 labelled elements and at most 72 strict generating pairs")
    succ=[set() for _ in range(size)]
    for e in rel:
        if not _ints(e,2) or min(e)<0 or max(e)>=size or e[0]==e[1] or e[1] in succ[e[0]]:
            raise ValueError("bad strict generating pair")
        succ[e[0]].add(e[1])
    closure=set()
    for a in range(size):
        stack=list(succ[a]); seen=set()
        while stack:
            b=stack.pop()
            if b==a: raise ValueError("cycle in source order")
            if b not in seen:
                seen.add(b); stack.extend(succ[b]-seen)
        closure.update((a,b) for b in seen)
    return size,closure


def reduce_poset(problem,budget=100000):
    """Find a pivot separating the Hasse graph into independent fiber coordinates.
    The initial relations may include transitive and non-pivot comparisons.
    """
    try:
        w=_Work(budget)
        size,rel=_order_relation(problem)
        w.tick(size*size+len(rel))
        covers=set()
        for a,b in sorted(rel):
            for t in range(size):
                w.tick()
                if (a,t) in rel and (t,b) in rel: break
            else: covers.add((a,b))
        for pivot in sorted(range(size),key=lambda v:(-sum(v in e for e in covers),v)):
            w.tick(1+len(covers))
            if not all(pivot in e for e in covers): continue
            others=[v for v in range(size) if v!=pivot]
            facets=[]
            for v in others:
                name="x"+str(v)
                rows=[[-1,0,0,0],[1,0,-1,-1]]
                if (v,pivot) in rel: rows.append([1,-1,0,0])
                if (pivot,v) in rel: rows.append([-1,1,0,0])
                for row in rows:
                    w.tick()
                    facets.append({"axis":name,"coeff":row})
            return {"status":"reformulated","relation":"equivalence","target_relation":"equivalence",
                    "target":{"kind":"lattice_slice_count","dimensions":["x"+str(v) for v in others],
                              "facets":facets},
                    "certificate":{"kind":"order_fiber_coordinates","pivot":pivot,"axes":others},"work":w.n}
        return {"status":"open","reason":"no single Hasse pivot in this fragment","work":w.n}
    except _OutOfWork:
        return {"status":"open","reason":"work budget exhausted","work":w.n}
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return {"status":"open","reason":str(e),"work":w.n if 'w' in locals() else 0}


def verify_poset(problem,receipt):
    """Invert the facet encoding, then compare both induced orders.
    This does not search for a separator or trust the emitted Hasse edges."""
    try:
        size,rel=_order_relation(problem)
        if receipt["status"]!="reformulated" or receipt["relation"]!="equivalence" or receipt["target_relation"]!="equivalence":
            return False
        c,t=receipt["certificate"],receipt["target"]
        if not _exact_keys(c,["kind","pivot","axes"]) or c["kind"]!="order_fiber_coordinates":
            return False
        pivot,vs = c["pivot"],c["axes"]
        if (type(pivot) is not int or not isinstance(vs,list) or len(vs)!=size-1 or
            any(type(v) is not int for v in vs) or sorted([pivot]+vs)!=list(range(size))):
            return False
        names=["x"+str(v) for v in vs]
        if (not _exact_keys(t,["kind","dimensions","facets"]) or t["kind"]!="lattice_slice_count" or
            t["dimensions"]!=names or not isinstance(t["facets"],list) or len(t["facets"])>3*len(vs)):
            return False
        limits={s:set() for s in names}; compare=set()
        for f in t["facets"]:
            if not _exact_keys(f,["axis","coeff"]) or f["axis"] not in names or not _ints(f["coeff"],4):
                return False
            name=f["axis"]; v=vs[names.index(name)]; row=tuple(f["coeff"])
            if row==(-1,0,0,0): limits[name].add(0)
            elif row==(1,0,-1,-1): limits[name].add(1)
            elif row==(1,-1,0,0): compare.add((v,pivot))
            elif row==(-1,1,0,0): compare.add((pivot,v))
            else: return False
        if any(s!={0,1} for s in limits.values()): return False
        # Forward-and-backward sufficiency: both partial orders on the same
        # coordinates generate exactly the same monotonicity constraints.
        closure=set(compare)
        for b in range(size):
            closure.update((a,c) for a in range(size) for c in range(size)
                           if (a,b) in closure and (b,c) in closure)
        return closure==rel
    except (KeyError,ValueError,TypeError,OverflowError,IndexError):
        return False
