"""FORGE's inspectable, recursively learned operator space.

Scope: unit forward difference D in an index k over Q[parameters][k].
Given independently replayed certificates D(F)=P, decompose along the
parameter-monomial grading. Replay each grade; then triangularly eliminate
previously learned operators from these pairs. An independent residual is a
new executable operator; a dependent example costs no new basis slot. This
is exact subspace learning, not inference of identities from sample values.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from math import comb
import gzip
import json
from pathlib import Path
import re

FORMAT = "forge/coefficient-module/v1"
GUARDS = ["coefficients in Q", "unit forward difference", "multipliers independent of index"]
MAX_D, MAX_V, MAX_TERMS = 17, 4, 768


def _key(v):
    return sha256(json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _frac(x):
    if type(x) not in (str, int) or len(str(x)) > 1250:
        raise ValueError("bounded rational required")
    if isinstance(x, str) and not re.fullmatch(r"[+-]?[0-9]+(?:/[1-9][0-9]*)?", x):
        raise ValueError("not an exact rational literal")
    q = Q(x)
    if max(q.numerator.bit_length(), q.denominator.bit_length()) > 2048:
        raise ValueError("rational out of scope")
    return q


def _terms(xs, dim):
    if type(xs) is not list or len(xs) > MAX_TERMS:
        raise ValueError("term count")
    p = {}
    for row in xs:
        if type(row) not in (list, tuple) or len(row) != 2:
            raise ValueError("malformed monomial")
        c, a = row
        if type(a) not in (tuple, list) or len(a) != dim or any(
            type(i) is not int or not 0 <= i <= MAX_D for i in a
        ):
            raise ValueError("malformed exponents")
        a = tuple(a)
        p[a] = p.get(a, Q(0)) + _frac(c)
    return {a: v for a, v in p.items() if v}


def _scope(goal):
    if type(goal) is not dict or goal.get("kind") != "polynomial_antidifference":
        raise ValueError("not a polynomial unit-difference goal")
    vs = goal.get("variables")
    if set(goal)!={"kind","terms","index","variables"}:
        raise ValueError("unknown goal fields")
    if type(vs) is not list or not 1 <= len(vs) <= MAX_V or any(
        type(x) is not str or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,31}",x) for x in vs
    ) or len(set(vs)) != len(vs) or goal.get("index") not in vs:
        raise ValueError("bad variable context")
    if type(goal["terms"]) is not list or len(goal["terms"])>96:
        raise ValueError("forcing term count")
    p=_terms(goal["terms"],len(vs))
    if any(any(x>16 for x in a) for a in p):
        raise ValueError("forcing degree")
    return vs, vs.index(goal["index"]), p


def _slices(p, i):
    out = defaultdict(dict)
    for a, v in p.items():
        out[a[:i]+a[i+1:]][a[i]] = v
    return out


def _axpy(p, s, q):
    if s:
        for d, v in q.items():
            x = p.get(d, Q(0)) + s * v
            if x:
                p[d] = x
            else:
                p.pop(d, None)


def _d(f):
    out = {}
    for deg, c in f.items():
        for j in range(deg):
            z = out.get(j, 0) + c * comb(deg, j)
            if z:
                out[j] = z
            else:
                out.pop(j, None)
    return out


def _wire(p):
    return [[d, str(v)] for d, v in sorted(p.items())]


def _unwire(rows):
    if type(rows) is not list or len(rows) > MAX_D + 1:
        raise ValueError("invalid operator terms")
    p = {}
    for d, x in rows:
        if type(d) is not int or not 0 <= d <= MAX_D or d in p:
            raise ValueError("invalid operator monomial")
        q = _frac(x)
        if not q:
            raise ValueError("zero operator monomial")
        p[d] = q
    return p


def _snapshot(rows, receipts, parent, schemas, disabled=()):
    payload = dict(format=FORMAT, guards=list(GUARDS), rows=rows, receipts=receipts,
                   parent=parent, schemas=schemas,disabled=sorted(disabled))
    return dict(payload, version=_key(payload))


def empty():
    return _snapshot([], [], None, [])


def _load(lib):
    if type(lib) is not dict or set(lib) != {"format","guards","rows","receipts","parent","version","schemas","disabled"}:
        raise ValueError("malformed snapshot")
    if lib["format"] != FORMAT or lib["guards"] != GUARDS or type(lib["rows"]) is not list or len(lib["rows"]) > MAX_D:
        raise ValueError("unsupported library")
    if (type(lib["receipts"]) is not list or len(lib["receipts"])>1024
        or type(lib["schemas"]) is not list or len(lib["schemas"])>MAX_D):
        raise ValueError("snapshot limit")
    if _key({k:v for k,v in lib.items() if k != "version"}) != lib["version"]:
        raise ValueError("library version does not match content")
    basis = {}
    for r in lib["rows"]:
        if type(r) is not dict or set(r) != {"input","primitive","id","derivation"}:
            raise ValueError("malformed row")
        p, f = _unwire(r["input"]), _unwire(r["primitive"])
        if not p or p[max(p)] != 1 or max(p) in basis or 0 in f or _d(f) != p:
            raise ValueError("operator replay failed")
        if r["id"] != _key([FORMAT, r["input"], r["primitive"]]):
            raise ValueError("operator ID mismatch")
        basis[max(p)] = (p, f, r["id"])
    keys={r[2] for r in basis.values()}
    if type(lib["disabled"]) is not list or len(lib["disabled"])>len(keys) or not set(lib["disabled"])<=keys:
        raise ValueError("disabled operator not present")
    return basis


def _cert_slices(goal, certificate):
    vs, i, P = _scope(goal)
    if (type(certificate) is not dict or certificate.get("kind") != "polynomial_difference_identity"
            or certificate.get("variables") != vs or certificate.get("index") != vs[i]):
        raise ValueError("certificate context mismatch")
    P = _slices(P, i)
    F = _slices(_terms(certificate.get("primitive"), len(vs)), i)
    if any(0 in f for f in F.values()):
        raise ValueError("primitive not normalized at index zero")
    if any(_d(F.get(a, {})) != P.get(a, {}) for a in P.keys() | F.keys()):
        raise ValueError("forward-difference identity failed at admission")
    return P, F


def anti_unify(a, b):
    """First-order least general generalization over finite typed term trees.

    Nodes are [sort, symbol, ...children]; a hole [sort, '$0'] is not proof.
    """
    memo = {}
    def visit(x, y, depth=0):
        if (depth>48 or not all(isinstance(t,list) and len(t)>=2 and isinstance(t[0],str)
                 and isinstance(t[1],str) for t in (x,y)) or x[0]!=y[0]):
            raise ValueError("non-unifiable typed trees")
        if x==y:
            return x
        if x[1]==y[1] and len(x)==len(y):
            return [x[0],x[1],*(visit(i,j,depth+1) for i,j in zip(x[2:],y[2:]))]
        h=(_key(x),_key(y))
        if h not in memo:
            memo[h]=len(memo)
        return [x[0],"$"+str(memo[h])]
    return visit(a,b)


def _trace(p,f,scale):
    c = ["Scalar",str(scale)]
    def poly(v):
        return ["Q[k]","sparse",*[["Monomial",str(d),["Scalar",str(x)]] for d,x in sorted(v.items())]]
    return ["DifferenceIdentity","eq",["Q[k]","D",["Q[k]","scale",c,poly(f)]],["Q[k]","scale",c,poly(p)]]


def learn(lib, goal, certificate, *, evaluation=False):
    """Admit a checked development demonstration, return an immutable snapshot.

    Each new row stores its derivation from one source slice minus previous
    guarded operators. Repeated discoveries and linearly dependent examples
    never add extra basis rows. No standalone library row is trusted at use.
    """
    if evaluation:
        raise PermissionError("evaluation is read only")
    basis = _load(lib)
    ps, fs = _cert_slices(goal, certificate)
    receipt = _key([goal,certificate])
    if receipt in lib["receipts"]:
        return lib
    rows = list(lib["rows"])
    schemas = list(lib["schemas"])
    was_degree = {max(_unwire(r["input"])): r for r in rows}
    for a in sorted(ps):
        p, f = dict(ps[a]), {d:v for d,v in fs[a].items() if d}
        chain = []
        while p and max(p) in basis:
            u,v,j = basis[max(p)]; t = p[max(p)]
            if not chain and p=={d:t*x for d,x in u.items()} and f=={d:t*x for d,x in v.items()}:
                old = was_degree.get(max(p))
                if old and str(t)!=old["derivation"]["scale"] and not any(s["operator"]==j for s in schemas):
                    schema=anti_unify(_trace(u,v,Q(old["derivation"]["scale"])),_trace(u,v,t))
                    schemas.append({"operator":j,"candidate":schema,"justification":"D_k(c F)=c D_k(F) for c independent of k",
                                    "scope":"coefficient-module linearity; not validity by recurrence"})
            _axpy(p,-t,u); _axpy(f,-t,v); chain.append([j,str(t)])
        if not p:
            if f:
                raise ValueError("nonconstant primitive of zero")
            continue
        scale = p[max(p)]
        p={d:x/scale for d,x in p.items()}; f={d:x/scale for d,x in f.items()}
        # Numerical growth is a resource limitation, not a false statement.
        for x in [*p.values(), *f.values()]:
            _frac(str(x))
        if _d(f) != p:
            raise ArithmeticError("residual operator replay failed")
        pw, fw = _wire(p), _wire(f); j = _key([FORMAT,pw,fw])
        r=dict(id=j,input=pw,primitive=fw,derivation=dict(source=receipt,grade=list(a),subtract=chain,scale=str(scale)))
        rows.append(r); basis[max(p)] = p,f,j
    if len(rows)==len(lib["rows"]) and len(schemas)==len(lib["schemas"]):
        return lib  # compression: no new span or justified schema
    if len(lib["receipts"])>=1024:
        raise ValueError("bounded provenance log is full")
    return _snapshot(rows, [*lib["receipts"],receipt], lib["version"], schemas,lib["disabled"])


def _product(a,b):
    c={}
    for i,x in a.items():
        for j,y in b.items():
            q=c.get(i+j,0)+x*y
            if q: c[i+j]=q
            else: c.pop(i+j,None)
    return c


def _compose_product(left,right):
    # D(FG)=D(F)G + (F+D(F))D(G); degree pruning handles the
    # typing/multiplicative scope first. Re-derive independently as D(FG).
    p,f,l=left; q,g,r=right
    prim=_product(f,g)
    w=_product(p,g); shifted=dict(f);_axpy(shifted,1,p)
    _axpy(w,1,_product(shifted,q))
    if not w or _d(prim)!=w:
        raise ArithmeticError("discrete product witness failed")
    scale=w[max(w)]
    p={i:c/scale for i,c in w.items()}
    f={i:c/scale for i,c in prim.items()}
    for x in [*p.values(),*f.values()]:
        _frac(str(x))
    ident=_key([FORMAT,_wire(p),_wire(f)])
    return (p,f,ident), dict(rule="forward_difference_product",parents=[l,r],normalizer=str(scale))


def reuse(lib, goal, *, budget=1000,meter=None):
    """Compose learned rows with polynomial coefficients independent of k.

    Returns None if the target lies outside the learned domain or search budget.
    Each subtraction removes its leading k-degree, bounding this search.
    """
    if type(budget) is not int or not 0<=budget<=1_000_000:
        raise ValueError("invalid library budget")
    if meter is not None:
        meter["work"]=0
    vs,i,P = _scope(goal)
    basis = {d:t for d,t in _load(lib).items() if t[2] not in lib["disabled"]}
    base=dict(basis); generated={}
    F = {}; chain = []; work = 0
    for a,p in sorted(_slices(P,i).items()):
        f={}
        while p:
            if work>=budget:
                return None
            work+=1
            if meter is not None:
                meter["work"]=work
            if max(p) not in basis:
                d=max(p)
                # Finite one-generation closure. Products of new temporary
                # rows are not inputs until a later, independently admitted run.
                pairs=[(u,d-u-1) for u in sorted(base) if u<=d-u-1 and d-u-1 in base]
                if not pairs or work>=budget:
                    return None
                u0,v0=min(pairs,key=lambda z:(len(base[z[0]][1])*len(base[z[1]][1]),z))
                work+=1  # one composed program proposal besides the row lookup
                if meter is not None: meter["work"]=work
                try:
                    composed,why=_compose_product(base[u0],base[v0])
                except ValueError:
                    return None
                basis[d]=composed;generated[composed[2]]=why
            u,v,j=basis[max(p)]; t=p[max(p)]
            _axpy(p,-t,u); _axpy(f,t,v)
            step=dict(operator=j,coefficient=str(t),parameters=list(a))
            if j in generated: step["composition"]=generated[j]
            chain.append(step)
        F.update({a[:i]+(d,)+a[i:]:x for d,x in f.items()})
    terms=[[str(v),list(a)] for a,v in sorted(F.items())]
    certificate=dict(kind="polynomial_difference_identity",variables=vs,index=vs[i],primitive=terms)
    try:
        _cert_slices(goal,certificate)
    except ValueError:
        return None
    return dict(terms=terms,derivation=chain,work=work)


def compress(lib, development, *, budget=1000, evaluation=False):
    """Disable unsupported rows without deleting their immutable derivations.

    Use an explicitly supplied development workload. A row accessed in any
    verified success survives; a failed attempt is not an impossibility.
    Never interpret this small empirical score as global proof of no utility.
    """
    _load(lib)
    if evaluation: raise PermissionError("evaluation is read only")
    if type(development) is not list or not 1<=len(development)<=128:
        raise ValueError("supply a bounded nonempty development workload")
    used=set(); solved=0
    for goal in development:
        y=reuse(lib,goal,budget=budget)
        if y is not None:
            solved+=1
            for r in y["derivation"]:
                used.update(r.get("composition",{}).get("parents",[r["operator"]]))
    if not used:
        return lib, dict(verified=solved,disabled=0)
    disabled={r["id"] for r in lib["rows"]}-used
    for goal in development:
        # All solved original targets retain their complete witnessed derivation;
        # only previously unused rows vanish. No conclusion for other families.
        _scope(goal)
    if disabled==set(lib["disabled"]):
        return lib, dict(verified=solved,disabled=0)
    nxt=_snapshot(lib["rows"],lib["receipts"],lib["version"],lib["schemas"],disabled)
    return nxt, dict(verified=solved,disabled=len(disabled-set(lib["disabled"])))


# Frozen FRONTIER 4 evidence is read by explicit audit only, not on startup.
INDEX_SHA = "6c2a5f093115ecf5dde74ee93f1d7a0c5fa3f6b1e9d900f079ebb3f19556566a"
MANIFEST_SHA = "382891b3b1c35d33601de60fe2a64e0ecd94f851f0f14d0e676818751cbfbf3c"
REVISION = "25d68c071b4859f800ddbe07a3d51f37830104d2"
REVIEWED = {"paper":"M336","digest":"17c6c3b8051ee400bd08d0e459f9a467a656abe2316da20054ecf87de1f6a68f",
            "blob":"37305e19574ff62ea248fe2b255cb94d726bffba","kind":"proof","offset":5620,"size":1669,
            "body":"3b16f00ba8d925c546ed0899de7388313685c26291036de50528320f7bfdf3cd",
            "path":"preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex"}


def audit_corpus(root=None):
    """Deterministic per-record join for ONE reviewed proof span; no proof promotion."""
    root=Path(root) if root is not None else Path(__file__).resolve().parents[2]
    z=(root/"knowledge/source40.links.gz").read_bytes()
    doc=(root/"docs/recovery40.json").read_bytes()
    if sha256(z).hexdigest()!=INDEX_SHA or sha256(doc).hexdigest()!=MANIFEST_SHA:
        raise ValueError("historical evidence differs from pinned revision")
    records=json.loads(gzip.decompress(z)); report=json.loads(doc)
    linked=len(records); papers=len({r[0] for r in records})
    if (len({(r[0],r[1]) for r in records})!=linked or
        (linked,papers)!=(report["matched"],report["papers"]) or report["revision"]!=REVISION):
        raise ValueError("inconsistent corpus metadata")
    s=REVIEWED
    row=[s[k] for k in ("paper","digest","path","blob","kind","offset","size","body")]
    if records.count(row)!=1:
        raise ValueError("reviewed span not uniquely linked")
    from logos.grounding37 import trajectory,T336,verify
    finite=trajectory(T336)["certificate"]
    if verify(finite)["status"]!="verified":
        raise ValueError("source-method finite replay failed")
    return dict(source_revision=REVISION, manuscripts=papers,source_linked_records=linked,
                semantic_role_annotations=1,independently_verified_full_historical_proofs=0,
                independently_verified_historical_fragments=0,operators_from_historical_proofs=0,
                validated_generalizations_from_historical_proofs=0,transfers_from_historical_proofs=0,
                separate_curated_finite_method_replays=1,annotation=dict(anchor=s.copy(),
                 hypotheses=["finite bag measures of common positive mass","tree decomposition with running intersection",
                             "equal restrictions on adjacent separators"],
                 step="sample child labels conditionally on the separator, then take marginals",
                 conclusion="the constructed joint measure agrees with each bag measure",
                 scope="reviewed proof role only; the separate binary witness is not a universal proof"))

def refute_proposal(goal, candidate):
    """Find a finite witness against *this program*, not against its goal.

    A sparse nonzero Q polynomial has a nonzero point in its individual
    degree grid. Fix one variable at a time retaining a nonzero polynomial;
    hence <= sum(d_i+1) specialization trials, rather than a Cartesian scan.
    For normalization the current-index coordinate of the returned point is 0.
    """
    vs,i,P = _scope(goal)
    if (type(candidate) is not dict or set(candidate)!={"kind","variables","index","primitive"}
        or candidate["kind"]!="polynomial_difference_identity" or candidate["variables"]!=vs
        or candidate["index"]!=vs[i]):
        return None
    F=_terms(candidate["primitive"],len(vs))
    residual={a:v for a,v in F.items() if a[i]==0}
    why="normalization"
    if not residual:
        why="difference"
        residual={a:-v for a,v in P.items()}
        for a,c in F.items():
            for d in range(a[i]):
                e=a[:i]+(d,)+a[i+1:]
                v=residual.get(e,0)+c*comb(a[i],d)
                if v:
                    residual[e]=v
                else:
                    residual.pop(e,None)
    if not residual:
        return None
    point=[]
    while residual and next(iter(residual)):
        bound=max(a[0] for a in residual)
        for t in range(bound+1):
            trial={}
            for a,c in residual.items():
                val=trial.get(a[1:],0)+c*t**a[0]
                if val:
                    trial[a[1:]]=val
                else:
                    trial.pop(a[1:],None)
            if trial:
                residual=trial
                point.append(t)
                break
        else:
            raise ArithmeticError("nonzero residual has no degree-grid witness")
    return {"kind":"primitive_obstruction","failure":why,"point":point}
