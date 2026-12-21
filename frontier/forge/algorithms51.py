"""Exact constructive lower bounds for polynomials on closed rational boxes.

Search tries convex-hull bounds in a tensor Bernstein basis, an exact convex
quadratic minorant with boundary KKT conditions, and adaptive subdivision.
Search failure is OPEN. A disproof needs an exact point in the original box.
Replay computes each leaf bound directly on its original subbox; it does not
trust the search's control net or its de Casteljau subdivision.
"""
from fractions import Fraction as Q
from itertools import product
from math import comb, prod
import re

CAPABILITIES = ({"id":"polynomial.box_lower_bound","object_type":"polynomial",
                 "relation_type":"rational_box","target_type":"lower_bound","cost":1},)
_SCALAR = re.compile(r"-?[0-9]+(?:/[1-9][0-9]*)?\Z")
MAX_NODES, MAX_DEPTH = 255, 12
def _q(x):
    if type(x) is int and x.bit_length() <= 4096:
        return Q(x)
    if type(x) is str and 0 < len(x) <= 2048 and _SCALAR.fullmatch(x):
        return Q(x)
    raise ValueError("exact integer or rational required")

def _input_q(x):
    q = _q(x)
    if max(abs(q.numerator).bit_length(), q.denominator.bit_length()) > 64:
        raise ValueError("input scalar bound")
    return q

def _problem(p):
    ob = p["objects"]; target = p["target"]
    if type(ob) is not dict or set(target) != {"type","on","value"} or target["type"] != "lower_bound":
        raise ValueError("lower_bound target required")
    k=target["on"]; obj=ob[k]
    if (set(ob)!={k} or set(obj)!={"type","terms","variables"} or obj["type"]!="polynomial"
        or p.get("assumptions",[]) != []):
        raise ValueError("a polynomial with explicit, unconditional domain is required")
    rel=p["relations"]
    if (type(rel) is not list or len(rel)!=1 or set(rel[0])!={"type","on","bounds"}
        or rel[0]["type"]!="rational_box" or rel[0]["on"]!=k):
        raise ValueError("the same polynomial must have exactly one rational box")
    vs=obj["variables"]; raw=rel[0]["bounds"]
    if (type(vs) is not list or not 1<=len(vs)<=4 or
        not all(type(v) is str and 0<len(v)<=100 for v in vs) or len(set(vs))!=len(vs)
        or type(raw) is not list or len(raw)!=len(vs)):
        raise ValueError("bounded distinct variables required")
    box=[]
    for pair in raw:
        if type(pair) is not list or len(pair)!=2:
            raise ValueError("two rational endpoints required")
        a,b=map(_input_q,pair)
        if a>=b: raise ValueError("ordered, non-degenerate interval required")
        box.append((a,b))
    raw=obj["terms"]
    if type(raw) is not list or len(raw)>64: raise ValueError("term limit")
    poly={}
    for t in raw:
        if type(t) is not dict or set(t)!={"powers","coefficient"}: raise ValueError("bad term")
        e=t["powers"]
        if (type(e) is not list or len(e)!=len(vs) or
            not all(type(i) is int and 0<=i<=8 for i in e) or sum(e)>12):
            raise ValueError("invalid monomial")
        e=tuple(e); poly[e]=poly.get(e,Q(0))+_input_q(t["coefficient"])
    poly={e:c for e,c in poly.items() if c}
    deg=tuple(max((e[i] for e in poly),default=0) for i in range(len(vs)))
    if prod(d+1 for d in deg)>384: raise ValueError("tensor bound")
    return poly,tuple(box),deg,_input_q(target["value"])

def _grid(deg):
    return product(*(range(d+1) for d in deg))

def _value(poly,x):
    return sum((v*prod(q**k for q,k in zip(x,e)) for e,v in poly.items()),Q(0))

def _grad(poly,x):
    return [sum((v*e[j]*prod(q**(k-(i==j)) for i,(q,k) in enumerate(zip(x,e)))
                for e,v in poly.items() if e[j]),Q(0)) for j in range(len(x))]

def _net(poly,box,deg):
    # Blossom x^e on a segment: average products of e of the d endpoints.
    w={}
    for j,((a,b),d) in enumerate(zip(box,deg)):
        for e in {p[j] for p in poly}:
            for i in range(d+1):
                w[j,e,i]=sum(comb(i,t)*comb(d-i,e-t)*b**t*a**(e-t)
                             for t in range(max(0,e-d+i),min(i,e)+1))/comb(d,e)
    return {i:sum((c*prod(w[j,k,u] for j,(k,u) in enumerate(zip(e,i)))
                      for e,c in poly.items()),Q(0)) for i in _grid(deg)}

def _bisect(net,deg,axis):
    # Tensor de Casteljau along parallel lines.
    m=deg[axis]; out=({},{}); base=list(deg); base[axis]=0
    for i in _grid(base):
        def idx(j): return i[:axis]+(j,)+i[axis+1:]
        line=[net[idx(j)] for j in range(m+1)]
        for level in range(m+1):
            out[0][idx(level)]=line[0]; out[1][idx(m-level)]=line[-1]
            line=[(x+y)/2 for x,y in zip(line,line[1:])]
    return out

def _subboxes(box,j):
    a,b=box[j]; m=(a+b)/2
    return tuple(box[:j]+(s,)+box[j+1:] for s in ((a,m),(m,b)))

def _axis(net,deg):
    def variation(j):
        return max((abs(v-net[i[:j]+(i[j]+1,)+i[j+1:]]) for i,v in net.items()
                    if i[j]<deg[j]), default=Q(0))
    return max(range(len(deg)),key=variation)

def _direct_lower(poly,box,deg):
    # Independent leaf map. Substitute x_j=a_j+(b_j-a_j)t_j into each
    # monomial, then use t^k=sum_i (i choose k)/(d choose k) B_i^d(t).
    weights={}
    for j,((a,b),d) in enumerate(zip(box,deg)):
        for k in {e[j] for e in poly}:
            for i in range(d+1):
                weights[j,k,i]=sum(comb(k,h)*a**(k-h)*(b-a)**h*Q(comb(i,h),comb(d,h))
                                   for h in range(min(k,i)+1))
    return min(sum((v*prod(weights[j,k,i] for j,(k,i) in enumerate(zip(e,idx)))
                    for e,v in poly.items()),Q(0)) for idx in _grid(deg))

def _matrix(poly,n):
    m=[[Q(0)]*n for _ in range(n)]
    for e,c in poly.items():
        if sum(e)>2: return None
        if sum(e)==2:
            i,j=(k for k,d in enumerate(e) for _ in range(d))
            if i==j: m[i][i]+=c
            else: m[i][j]+=c/2; m[j][i]+=c/2
    return m

def _squares(m):
    a=[row[:] for row in m]; n=len(m); out=[]
    for j in range(n):
        w=a[j][j]
        if w<0: return None
        if w==0:
            if any(a[j][k] for k in range(j+1,n)): return None
            continue
        v=[Q(0)]*j+[a[j][k]/w for k in range(j,n)]
        out.append({"weight":str(w),"linear":list(map(str,v))})
        for k in range(j+1,n):
            for t in range(j+1,n): a[k][t]-=w*v[k]*v[t]
    return out

def _solve(a,b):
    # Singular free face: select zero free parameters, or try a smaller face.
    s=[row[:]+[v] for row,v in zip(a,b)]; n=len(s); piv=[]; t=0
    for c in range(n):
        p=next((i for i in range(t,n) if s[i][c]),None)
        if p is None: continue
        s[t],s[p]=s[p],s[t]; z=s[t][c]; s[t]=[v/z for v in s[t]]
        for i in range(n):
            if i!=t and s[i][c]:
                z=s[i][c]; s[i]=[left-z*right for left,right in zip(s[i],s[t])]
        piv.append(c); t+=1
    if any(not any(row[:-1]) and row[-1] for row in s): return None
    ans=[Q(0)]*n
    for i,c in enumerate(piv): ans[c]=s[i][-1]
    return ans

def _in_box(x,box):
    return len(x)==len(box) and all(a<=q<=b for q,(a,b) in zip(x,box))

def _kkt(x,g,box):
    return _in_box(x,box) and all(v==0 or (q==a and v>=0) or (q==b and v<=0)
                   for q,v,(a,b) in zip(x,g,box))

def _point_cert(poly,x):
    return {"kind":"rational_box_counterexample_v1","point":list(map(str,x)),"value":str(_value(poly,x))}

def _face_point(m,h,box,face):
    n=len(box); free=[j for j,s in enumerate(face) if s==0]; fixed=[j for j,s in enumerate(face) if s]
    x=[Q(0)]*n
    for j in fixed: x[j]=box[j][face[j]-1]
    sol=_solve([[2*m[i][j] for j in free] for i in free],
               [-h[i]-sum(2*m[i][j]*x[j] for j in fixed) for i in free])
    if sol is None: return None
    for j,q in zip(free,sol): x[j]=q
    return x

def _verify(p,cert):
    poly,box,deg,bound=_problem(p)
    typ=cert["kind"]
    if typ=="bernstein_box_v1":
        if set(cert)!={"kind","tree"}: return False
        nodes=0
        def check(t,b,depth):
            nonlocal nodes
            nodes+=1
            if nodes>MAX_NODES or depth>MAX_DEPTH or type(t) is not dict: return False
            if set(t)=={"lower"}:
                lower=_q(t["lower"])
                return lower>=bound and lower==_direct_lower(poly,b,deg)
            if set(t)!={"axis","left","right"}: return False
            j=t["axis"]
            if type(j) is not int or not 0<=j<len(box) or not deg[j]: return False
            l,r=_subboxes(b,j)
            return check(t["left"],l,depth+1) and check(t["right"],r,depth+1)
        return check(cert["tree"],box,0)
    if typ not in ("quadratic_tangent_box_v1","rational_box_counterexample_v1"): return False
    if type(cert["point"]) is not list or len(cert["point"])!=len(box): return False
    x=list(map(_q,cert["point"])); v=_q(cert["value"])
    if not _in_box(x,box) or _value(poly,x)!=v: return False
    if typ=="rational_box_counterexample_v1":
        return set(cert)=={"kind","point","value"} and v<bound
    if set(cert)!={"kind","point","value","squares"} or v<bound or not _kkt(x,_grad(poly,x),box):
        return False
    if any(sum(e)>2 for e in poly) or type(cert["squares"]) is not list or len(cert["squares"])>len(box):
        return False
    coeff={}; n=len(box)
    for s in cert["squares"]:
        if set(s)!={"weight","linear"} or type(s["linear"]) is not list or len(s["linear"])!=n: return False
        w=_q(s["weight"]); l=list(map(_q,s["linear"]))
        if w<=0: return False
        for i in range(n):
            for j in range(i,n):
                exp=tuple(int(k==i)+int(k==j) for k in range(n))
                coeff[exp]=coeff.get(exp,Q(0))+w*l[i]*l[j]*(1 if i==j else 2)
    return {e:c for e,c in coeff.items() if c}=={e:c for e,c in poly.items() if sum(e)==2}

def verify_candidate(problem,certificate):
    """Returns True for a checked lower-bound proof OR for a checked refutation.
    The certificate kind determines polarity. Never interpret a point as a proof."""
    try:
        return type(certificate) is dict and _verify(problem,certificate)
    except (ValueError,KeyError,TypeError,IndexError,ArithmeticError,RecursionError,AttributeError):
        return False

def discover(problem,*,budget,ablate=()):
    """One work unit per bounded tensor inspection or proposed active face.
    Sizes are capped; schema validation, exact arithmetic and replay aren't FLOPs."""
    used=0; cert=None
    def report(cert,reason):
        ok=verify_candidate(problem,cert)
        disproved=ok and cert["kind"]=="rational_box_counterexample_v1"
        return {"status":"refuted" if disproved else "verified" if ok else "open",
                "verified":ok,"result":{"relation":"lower_bound","holds":not disproved} if ok else None,
                "certificate":cert if ok else None,"work_used":used,"reason":reason,
                "attribution":"FORGE exact polynomial bounds; no host inference",
                "method":cert["kind"] if ok else None}
    if type(budget) is not int or budget<0: return report(None,"invalid budget")
    try: poly,box,deg,target=_problem(problem)
    except (ValueError,KeyError,TypeError,IndexError,ArithmeticError,AttributeError):
        return report(None,"unsupported polynomial domain or hypotheses")
    limit=min(budget,MAX_NODES)
    if limit==0: return report(None,"no work units")
    used+=1
    net=_net(poly,box,deg)
    floor=min(net.values())
    def proof(t): return {"kind":"bernstein_box_v1","tree":t}
    if floor>=target: return report(proof({"lower":str(floor)}),"Bernstein convex hull on the original box")
    def witness(b):
        m=tuple((a+z)/2 for a,z in b)
        for p in (m,*product(*b)):
            if _value(poly,p)<target: return _point_cert(poly,p)
        return None
    cert=witness(box)
    if cert: return report(cert,"exact point violates requested lower bound")
    n=len(box); m=_matrix(poly,n)
    if "tangent" not in ablate and m is not None:
        sq=_squares(m)
        if sq is not None:
            h=_grad(poly,[Q(0)]*n)
            for face in product((0,1,2),repeat=n):
                if used>=limit: return report(None,"active-face search exhausted its budget")
                used+=1; p=_face_point(m,h,box,face)
                if p is not None and _kkt(p,_grad(poly,p),box):
                    v=_value(poly,p)
                    if v<target: return report(_point_cert(poly,p),"exact optimizer violates target")
                    cert={"kind":"quadratic_tangent_box_v1","point":list(map(str,p)),"value":str(v),"squares":sq}
                    return report(cert,"positive squares and signed boundary gradient prove a global minimum")
    if "subdivision" in ablate: return report(None,"inconclusive convex-hull bound")
    def subtree(b,control,depth):
        nonlocal used
        if depth>=MAX_DEPTH: return None,None
        j=_axis(control,deg); children=[]
        for b1,v1 in zip(_subboxes(b,j),_bisect(control,deg,j)):
            if used>=limit: return None,None
            used+=1; low=min(v1.values())
            if low>=target: children.append({"lower":str(low)}); continue
            bad=witness(b1)
            if bad: return None,bad
            tree,bad=subtree(b1,v1,depth+1)
            if bad or tree is None: return None,bad
            children.append(tree)
        return {"axis":j,"left":children[0],"right":children[1]},None
    tree,bad=subtree(box,net,0)
    if bad: return report(bad,"exact subdivision witness violates target")
    return report(proof(tree) if tree is not None else None,
                  "cover of closed subboxes" if tree is not None else "unresolved under depth/work limit")

CAPABILITIES += ({"id":"expression.rational_superopt","object_type":"polynomial_expression",
                  "relation_type":"rational_ring","target_type":"equivalent_within_cost","cost":2},)
_box_discover, _box_verify = discover, verify_candidate

def _expression_packet(p):
    return type(p) is dict and type(p.get("target")) is dict and p["target"].get("type")=="equivalent_within_cost"

def discover(problem,*,budget,ablate=()):
    if _expression_packet(problem):
        from .algorithms51_expr import discover as optimize
        return optimize(problem,budget=budget,ablate=ablate)
    return _box_discover(problem,budget=budget,ablate=ablate)

def verify_candidate(problem,certificate):
    if _expression_packet(problem):
        from .algorithms51_expr import check
        return check(problem,certificate)
    return _box_verify(problem,certificate)
