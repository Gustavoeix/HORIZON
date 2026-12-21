"""FORGE 1.1: synthesize a stochastic quotient from relational structure.

The input is either a finite, nonnegative rational weighted relation, or an
incidence family giving a two-step walk (uniform incident block, then uniform
member). Success/failure stop the walk at *first hit*, even if outgoing edges
are present. No probability is asserted for a nonabsorbing interior class.
"""
from collections import defaultdict, deque
from fractions import Fraction as Q
from hashlib import sha256
import json
import re

CAPABILITIES = tuple(
    {"id": op, "object_type": "finite_carrier", "relation_type": rel,
     "target_type": "first_hit_probability", "cost": cost}
    for op, rel, cost in (
        ("quotient_harmonic_transfer", "weighted_arcs", 5),
        ("incidence_harmonic_transfer", "incidence_blocks", 6)))
CAPABILITIES += tuple(
    {"id":op,"object_type":"finite_carrier","relation_type":rel,
     "target_type":"first_hit_sequence","cost":cost}
    for op,rel,cost in (("quotient_krylov_recurrence","weighted_arcs",7),
                        ("incidence_krylov_recurrence","incidence_blocks",8)))
_MAX_STATES, _MAX_BITS = 48, 2048
_W, _H = "weighted_arcs", "incidence_blocks"


class _Stop(ValueError):
    pass


class _Work:
    def __init__(self, limit):
        if type(limit) is not int or not 0 <= limit <= 1_000_000:
            raise _Stop("unsupported logical budget")
        self.used, self.limit = 0, limit

    def take(self, count=1):
        if self.used + count > self.limit:
            raise _Stop("logical work budget exhausted")
        self.used += count


def _need(ok, message):
    if not ok:
        raise _Stop(message)


def _bounded(x):
    _need(max(x.numerator.bit_length(), x.denominator.bit_length()) <= _MAX_BITS,
          "exact arithmetic width limit")
    return x


def _rational(x, *, output=False):
    if type(x) is int and not output:
        _need(x.bit_length() <= 31 and x >= 0, "invalid source weight")
        return Q(x)
    _need(type(x) is str and len(x) <= (1300 if output else 25)
          and re.fullmatch(r"(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?", x),
          "expected a nonnegative exact rational")
    v = _bounded(Q(x))
    _need(output or max(v.numerator.bit_length(), v.denominator.bit_length()) <= 31,
          "source weights must fit 31 bits")
    _need(not output or str(v) == x, "noncanonical witness rational")
    return v


def _labels(ls, universe=None, nonempty=True):
    _need(isinstance(ls, list) and (not nonempty or ls) and len(ls) <= _MAX_STATES
          and all(type(s) is str and 0 < len(s) <= 64 for s in ls)
          and len(ls)==len(set(ls)), "expected distinct finite labels")
    _need(universe is None or set(ls)<=universe, "unknown state")
    return set(ls)


def _source(p):
    _need(isinstance(p, dict), "expected typed packet")
    _need(type(p.get("assumptions",[])) is list and not any(
          h["on"]==p["target"]["on"] for h in p.get("assumptions",[])),
          "additional assumptions about the carrier are unsupported")
    target=p["target"]
    _need(type(target) is dict and set(target)=={"on","type","success","failure"} and
          target["type"] in ("first_hit_probability","first_hit_sequence"), "unsupported first-hit target")
    carrier=p["objects"][target["on"]]
    _need(type(carrier) is dict and set(carrier)=={"type","states"} and
          carrier["type"]=="finite_carrier", "expected finite carrier")
    states=_labels(carrier["states"])
    good=_labels(target["success"],states,False)
    bad=_labels(target["failure"],states,False)
    _need((good or bad) and not good & bad, "overlapping or missing boundary")
    _need(type(p["relations"]) is list and 1<=len(p["relations"])<=256,
          "expected structural relations")
    relevant=[r for r in p["relations"] if r["on"]==target["on"]]
    _need(len(relevant)==1,"ambiguous or absent transition relation")
    r=relevant[0]
    _need(r["type"] in (_W,_H) and set(r)=={"type","on", "arcs" if r["type"]==_W else "blocks"},
          "unsupported relation or extra relation fields")
    return tuple(sorted(states)),good,bad,r


def _kernel(p, w):
    states,good,bad,r = _source(p); bd=good|bad
    rows={s:defaultdict(Q) for s in states}
    if r["type"]==_W:
        arcs=r["arcs"]; _need(type(arcs) is list and len(arcs)<=_MAX_STATES**2, "arc cap")
        for a in arcs:
            w.take()
            _need(isinstance(a,list) and len(a)==3 and a[0] in rows and a[1] in rows,
                  "invalid arc")
            s,t,raw=a; v=_rational(raw)
            if s not in bd and v: rows[s][t]=_bounded(rows[s][t]+v)
    else:
        blocks=r["blocks"]
        _need(type(blocks) is list and len(blocks)<=192,"incidence cap")
        seen=set(); S=set(states)
        for block in blocks:
            b=frozenset(_labels(block,S)); _need(b not in seen,"duplicate incidence block")
            seen.add(b)
            for s in sorted(b-bd):
                for t in sorted(b):
                    w.take(); rows[s][t]=_bounded(rows[s][t]+Q(1,len(b)))
    for s in states:
        if s in bd:
            rows[s]={s:Q(1)}; continue
        total=_bounded(sum(rows[s].values(),Q(0)))
        _need(total>0,"interior state has no positive transition")
        rows[s]={t:_bounded(v/total) for t,v in rows[s].items()}
    return states,good,bad,rows,r["type"]


def _reach(states, good, bad, rows):
    rev={s:set() for s in states}
    for s in states:
        for t,v in rows[s].items():
            if v>0: rev[t].add(s)
    ds={s:0 for s in good|bad}; q=deque(sorted(ds))
    while q:
        s=q.popleft()
        for u in sorted(rev[s]-ds.keys()):
            ds[u]=ds[s]+1; q.append(u)
    _need(len(ds)==len(states), "a closed interior class prevents this uniqueness certificate")
    return ds


def _row_sums(row, index, size):
    out=[Q(0)]*size
    for t,p in row.items():
        k=index[t]; out[k]=_bounded(out[k]+p)
    return tuple(out)


def _partition(states, good, bad, rows, w, singleton):
    if singleton: return [[s] for s in states]
    blocks=[sorted(b) for b in (good,bad,set(states)-(good|bad)) if b]
    while True:
        index={s:i for i,b in enumerate(blocks) for s in b}; nxt=[]
        for b in blocks:
            groups={}
            for s in b:
                w.take(1+len(rows[s]))
                key=_row_sums(rows[s],index,len(blocks)); groups.setdefault(key,[]).append(s)
            nxt.extend(groups.values())
        if len(nxt)==len(blocks): return blocks
        blocks=nxt


def _solve(qrows, groups, good, bad, w):
    unknown=[i for i,b in enumerate(groups) if b[0] not in good|bad]
    succ=[i for i,b in enumerate(groups) if b[0] in good]
    a=[[Q(i==j)-qrows[i][j] for j in unknown]+[sum(qrows[i][j] for j in succ)]
        for i in unknown]; n=len(a)
    for j in range(n):
        k=next((k for k in range(j,n) if a[k][j]),None); _need(k is not None,"singular quotient")
        a[j],a[k]=a[k],a[j]; pivot=a[j][j]
        w.take(n-j+1); a[j][j:]=[_bounded(v/pivot) for v in a[j][j:]]
        for i in range(n):
            if i!=j and a[i][j]:
                u=a[i][j]; w.take(n-j+1)
                a[i][j:]=[_bounded(x-u*y) for x,y in zip(a[i][j:],a[j][j:])]
    z={i:Q(int(g[0] in good)) for i,g in enumerate(groups)}
    z.update({i:a[k][-1] for k,i in enumerate(unknown)})
    return z


def _scope(rel):
    return {"observed":"success before failure, from every state",
            "direction":"quotient harmonic solution lifts to unique source solution",
            "lost":"within-block path identities; no inverse for individual trajectories",
            "mapping": (["incidence -> two-step walk"] if rel==_H else ["weights -> stopped stochastic kernel"])
                       + ["kernel -> boundary-respecting lumped chain",
                          "quotient -> rational Dirichlet equations",
                          "harmonic vector -> original first-hit probabilities"]}


def _digest(p):
    target=p["target"]; key=target["on"]; source={"target":target,"carrier":p["objects"][key],
            "relation":[r for r in p["relations"] if r["on"]==key]}
    return sha256(json.dumps(source, ensure_ascii=True,sort_keys=True,separators=(",",":"),
                             allow_nan=False).encode()).hexdigest()


def _discover_harmonic(problem, *, budget=10000, ablate=()):
    """One work unit per arc/incidence product, refinement visit, or scalar elimination cell."""
    w=None
    try:
        w=_Work(budget)
        states,good,bad,rows,rel=_kernel(problem,w)
        op=next(e["id"] for e in CAPABILITIES if e["relation_type"]==rel)
        _need(not {op,'reformulation','structural_transfer'}.intersection(ablate),"reformulation ablated")
        distances=_reach(states,good,bad,rows)
        blocks=_partition(states,good,bad,rows,w,'quotient_refinement' in ablate)
        index={s:i for i,b in enumerate(blocks) for s in b}
        qr=[_row_sums(rows[b[0]],index,len(blocks)) for b in blocks]
        u=_solve(qr,blocks,good,bad,w)
        cert={"schema":"forge.quotient-harmonic/1","source":_digest(problem),
              "scope":_scope(rel), "blocks":blocks,
              "quotient":[{str(k):str(x) for k,x in enumerate(row) if x} for row in qr],
              "values":{s:str(u[index[s]]) for s in states},
              "boundary_distance":distances}
        accepted=verify_candidate(problem,cert)
        _need(accepted,"original-target replay rejected witness")
        return {"status":"verified","verified":True,"work_used":w.used,"certificate":cert,
                "unknowns_before":len(states)-len(good|bad),
                "unknowns_after":sum(b[0] not in good|bad for b in blocks),
                "operator":op,"result":{"values":cert["values"],"unknowns_before":len(states)-len(good|bad),
                    "unknowns_after":sum(b[0] not in good|bad for b in blocks)}}
    except (ValueError,KeyError,IndexError,TypeError,OverflowError,AttributeError) as e:
        return {"status":"open","verified":False,"work_used":w.used if w else 0,
                "certificate":None,"reason":str(e)}


def _verify_harmonic(problem, certificate):
    """Replay on original labelled rows/incidences. No partition search, reachability
    search, matrix inversion, or candidate learner is called in verification.
    """
    try:
        c=certificate
        _need(type(c) is dict and set(c)=={"schema","source","scope","blocks","quotient",
              "values","boundary_distance"} and c["schema"]=="forge.quotient-harmonic/1",
              "certificate schema")
        states,good,bad,r=_source(problem); S=set(states); bd=good|bad
        _need(c["source"]==_digest(problem) and c["scope"]==_scope(r["type"]),"target binding")
        groups=c["blocks"]
        _need(type(groups) is list and 1<=len(groups)<=len(states),"partition size")
        owner={}
        for i,b in enumerate(groups):
            block=_labels(b,S)
            _need(not block & owner.keys() and (block<=good or block<=bad or not block & bd),
                  "boundary partition violation")
            owner.update((s,i) for s in block)
        _need(len(owner)==len(S),"incomplete partition")
        _need(type(c["values"]) is dict and set(c["values"])==S, "missing values")
        val={s:_rational(c["values"][s],output=True) for s in states}
        _need(all(0<=v<=1 for v in val.values()) and all(val[s]==1 for s in good) and
              all(val[s]==0 for s in bad),"invalid boundary solution")
        _need(all(len({val[s] for s in b})==1 for b in groups),"non-constant lift")
        dist=c["boundary_distance"]
        _need(type(dist) is dict and set(dist)==S and
              all(type(d) is int and 0<=d<len(states) for d in dist.values()) and
              all((dist[s]==0)==(s in bd) for s in states), "distance rank")
        quot=c["quotient"]; _need(type(quot) is list and len(quot)==len(groups),"quotient size")
        q=[]; keyset={str(i) for i in range(len(groups))}
        for row in quot:
            _need(type(row) is dict and row.keys()<=keyset, "quotient keys")
            d={int(k):_rational(x,output=True) for k,x in row.items()}
            _need(all(x>0 for x in d.values()) and sum(d.values())==1,"stochasticity")
            q.append(d)

        # Keep raw source terms, not generator's normalized rows. For the
        # incidence input this checks a nested expectation over blocks/members.
        raw=_source_terms(states,good,bad,r)
        for s in states:
            i=owner[s]
            if s in bd:
                _need(q[i]=={i:Q(1)}, "nonabsorbing stop"); continue
            edges=raw[s]; _need(edges,"zero interior mass")
            _need(dist[s]==1+min(dist[t] for t,wt in edges),"no certified path to boundary")
            total=Q(0); image=defaultdict(Q); weighted=Q(0)
            for t,wt in edges:
                total=_bounded(total+wt)
                j=owner[t]; image[j]=_bounded(image[j]+wt)
                weighted=_bounded(weighted+wt*val[t])
            _need(val[s]*total==weighted,"not harmonic on original relation")
            _need(image.keys()==q[i].keys() and all(image[j]==total*x for j,x in q[i].items()),
                  "failed intertwining identity")
        return True
    except (ValueError,KeyError,IndexError,TypeError,OverflowError,AttributeError):
        return False


def _source_terms(states,good,bad,r):
    S=set(states);bd=good|bad
    raw={s:[] for s in states}
    if r["type"]==_W:
        arcs=r["arcs"]; _need(type(arcs) is list and len(arcs)<=_MAX_STATES**2, "arc cap")
        for a in arcs:
            _need(type(a) is list and len(a)==3 and a[0] in S and a[1] in S, "bad arc")
            w=_rational(a[2])
            if w and a[0] not in bd: raw[a[0]].append((a[1],w))
    else:
        inc=r["blocks"]; _need(type(inc) is list and len(inc)<=192,"incidence cap")
        seen=set()
        for b in inc:
            B=frozenset(_labels(b,S)); _need(B not in seen,"repeated incidence block")
            seen.add(B); scale=Q(1,len(B))
            for s in B-bd:
                raw[s].extend((t,scale) for t in b)
    return raw


def _krylov(row, initial, work):
    """Dependence of P^k b as *whole vectors*, never scalar curve fitting."""
    n=len(initial); v=tuple(initial); cols=[]; basis={}
    for k in range(n+1):
        res=list(v); expr=[Q(j==k) for j in range(n+1)]
        for pivot,(br,be) in sorted(basis.items()):
            if not res[pivot]: continue
            a=res[pivot]; work.take(2*n+1)
            res=[_bounded(x-a*y) for x,y in zip(res,br)]
            expr=[_bounded(x-a*y) for x,y in zip(expr,be)]
        pivot=next((i for i,x in enumerate(res) if x),None)
        if pivot is None:
            if k==0:return [tuple(initial)], [Q(0)]
            return cols,[-expr[j] for j in range(k)]
        a=res[pivot]; work.take(2*n+1)
        basis[pivot]=([_bounded(x/a) for x in res],[_bounded(x/a) for x in expr])
        cols.append(v)
        work.take(n*n); v=tuple(_bounded(sum((a*b for a,b in zip(rr,v)),Q(0))) for rr in row)
    raise _Stop("no dependence within the linear dimension")


def _seq_scope(rel):
    return {"observed":"probability of first hitting success before failure by integer horizon n, all n>=0",
            "direction":"a vector dependence on the stopped transition operator implies its shifted recurrence at every horizon",
            "lost":"within-block path identities and observables other than the boundary event",
            "mapping":(["incidence -> two-step stochastic kernel"] if rel==_H else
                       ["weighted arcs -> normalized kernel"]) + ["boundary-respecting quotient",
                        "Krylov vectors","certified scalar recurrence with state-indexed initial values"]}


def _discover_sequence(problem,budget,ablate):
    w=None
    try:
        w=_Work(budget); states,good,bad,rows,rel=_kernel(problem,w)
        op=next(e['id'] for e in CAPABILITIES if e['relation_type']==rel and e['target_type']=='first_hit_sequence')
        _need(not {op,"reformulation","structural_transfer","recurrence"}.intersection(ablate),
              "sequence reformulation ablated")
        groups=_partition(states,good,bad,rows,w,"quotient_refinement" in ablate)
        index={s:i for i,b in enumerate(groups) for s in b}
        qr=[_row_sums(rows[b[0]],index,len(groups)) for b in groups]
        cols,coeff=_krylov(qr,[Q(b[0] in good) for b in groups],w)
        init={s:[str(v[index[s]]) for v in cols] for s in states}
        cf=list(map(str,coeff))
        c={"schema":"forge.stopped-krylov/1","source":_digest(problem),"scope":_seq_scope(rel),
           "blocks":groups,"initial":init,"coefficients":cf}
        _need(_verify_sequence(problem,c),"original-source recurrence replay failed")
        return {"status":"verified","verified":True,"operator":op, "certificate":c,"work_used":w.used,
                "result":{"coefficients":cf,"initial":init,"order":len(cf),"quotient_size":len(groups)}}
    except (ValueError,KeyError,IndexError,TypeError,OverflowError,AttributeError) as e:
        return {"status":"open","verified":False,"certificate":None,"work_used":w.used if w else 0,
                "reason":str(e)}


def _signed(x):
    if type(x) is str and x.startswith("-"):
        v=_rational(x[1:],output=True); _need(v>0,"negative zero")
        return -v
    return _rational(x,output=True)


def _verify_sequence(p,c):
    try:
        _need(type(c) is dict and set(c)=={"schema","source","scope","blocks","coefficients","initial"}
              and c["schema"]=="forge.stopped-krylov/1", "sequence certificate schema")
        states,good,bad,r=_source(p); S=set(states);bd=good|bad
        _need(c['source']==_digest(p) and c["scope"]==_seq_scope(r['type']),"misbound sequence")
        groups=c['blocks']; _need(type(groups) is list and 1<=len(groups)<=len(states),"partition cap")
        owner={}
        for i,g in enumerate(groups):
            b=_labels(g,S)
            _need(not b&owner.keys() and (b<=good or b<=bad or not b&bd),"invalid partition")
            owner.update((s,i) for s in b)
        _need(set(owner)==S,"partial partition")
        raw=_source_terms(states,good,bad,r)
        rhs=c["coefficients"]; _need(type(rhs) is list and 1<=len(rhs)<=len(groups),"recurrence order")
        a=list(map(_signed,rhs)); k=len(a)
        vs=c['initial']; _need(type(vs) is dict and set(vs)==S,"incomplete initial state")
        vals={}
        for s in states:
            _need(type(vs[s]) is list and len(vs[s])==k,"initial sequence length")
            v=[_rational(x,output=True) for x in vs[s]]
            _need(all(x<=1 for x in v) and v[0]==int(s in good),"not the source boundary observable")
            vals[s]=v
        masses={}
        for s in states:
            edges=[(s,Q(1))] if s in bd else raw[s]
            _need(edges,"zero interior mass"); weight=_bounded(sum(x for _,x in edges))
            projected=defaultdict(Q)
            for t,n in edges: projected[owner[t]]=_bounded(projected[owner[t]]+n)
            blocksums={j:_bounded(v/weight) for j,v in projected.items()}
            rep=owner[s]
            _need(rep not in masses or masses[rep]==blocksums,"partition is not lumpable")
            masses[rep]=blocksums
            # Check k applications on the original relation, not the quotient.
            # The last vector identity propagates by applying powers of the
            # same linear map, so no induction or Monte Carlo oracle is assumed.
            for j in range(k):
                observed=_bounded(sum((v*vals[t][j] for t,v in edges),Q(0)))
                expected=(vals[s][j+1] if j<k-1 else
                          _bounded(sum((x*y for x,y in zip(a,vals[s])),Q(0))))
                _need(observed==weight*expected,"non-replaying recurrence")
        return True
    except (ValueError,KeyError,IndexError,TypeError,OverflowError,AttributeError):
        return False


def discover(problem, *, budget=10000, ablate=()):
    if isinstance(problem,dict) and isinstance(problem.get("target"),dict) and problem["target"].get("type")=="first_hit_sequence":
        return _discover_sequence(problem,budget,ablate)
    return _discover_harmonic(problem,budget=budget,ablate=ablate)


def verify_candidate(problem,certificate):
    if isinstance(problem,dict) and isinstance(problem.get("target"),dict) and problem["target"].get("type")=="first_hit_sequence":
        return _verify_sequence(problem,certificate)
    return _verify_harmonic(problem,certificate)
