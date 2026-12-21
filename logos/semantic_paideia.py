"""PAIDEIA semantic mechanism ranking for a reviewed benign scope.

Only labels from exact finite graph certificates or a pinned, individually
reviewed historical set enter fitting; arbitrary corpus rows cannot train it.
Scores recommend a proof move, never certify a mathematical statement.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from math import exp, isfinite
from pathlib import Path
from re import fullmatch
import json
from random import Random

from .morphe import key, wire

VERSION="logos-semantic-paideia-v1"
MAX_ROWS=240
DOMAINS={"graph","order","topology"}
GOALS={"acyclic","bipartite","matching_number","connected","fixed_point",
       "embedding","intersection","extension","enumeration","boundedness",
       "structural_reduction","equivalence","invariance","existence"}
STRUCTURES={"digraph","graph","bipartite_graph","finite_poset",
            "simplicial_complex","geometric_complex","tree","graph_family"}
TAGS={"finite","directed","undirected","edges","vertices","partial_order",
      "bipartition","connected_given","forest_given","cycles",
      "substructure","boundary","incidence","comparability","dimension",
      "contractibility","local_conditions","forbidden_substructure","uniform",
      "component","degree","embedding","asymptotic","compactness","symmetry",
      "transition","cover","intersection","minimizer","weighted"}
ROLE={
 "rank_function":"construction","cycle_obstruction":"refutation",
 "partition_coloring":"construction","odd_cycle":"refutation",
 "cover_duality":"optimality","component_cut":"refutation",
 "spanning_tree":"construction","inductive_extension":"general_reduction",
 "local_to_global":"general_reduction","invariant":"general_reduction",
 "representation":"general_reduction","decomposition":"general_reduction",
 "extremal_choice":"general_reduction","double_counting":"general_reduction",
 "comparison":"general_reduction","certificate_reduction":"general_reduction",
}
CERT_GOAL={
 "rank_function":"acyclic","cycle_obstruction":"acyclic",
 "partition_coloring":"bipartite","odd_cycle":"bipartite",
 "cover_duality":"matching_number","component_cut":"connected",
 "spanning_tree":"connected",
}
ORIGINS={"synthetic_exact","source_reviewed","historical_reviewed"}
# SHA-256 of the curated manifest, intentionally empty when provenance is not
# available. A plain caller-provided review flag never authorizes corpus input.
HISTORICAL_SHA256='3bdd64c5841c10a8535f056a1d35b4291522d3fbccd41c41842f3f67dbc6a19b'
MANIFEST="semantic_paideia_historical.json"


def _short(v,n=160):
    return type(v) is str and 1<=len(v)<=n and not any(ord(x)<32 for x in v)


def _family(v):
    return _short(v,100) and fullmatch(r"[A-Za-z0-9_-]+",v)


def _labels():
    if HISTORICAL_SHA256 is None:
        return {}
    p=Path(__file__).resolve().parents[1]/"knowledge"/MANIFEST
    data=p.read_bytes()
    if sha256(data).hexdigest()!=HISTORICAL_SHA256:
        raise ValueError("historical review manifest digest mismatch")
    rows=json.loads(data)
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError("bounded historical review manifest")
    return {key(r):r for r in rows}


def _instance(raw,structure):
    if (type(raw) is not dict or set(raw)-{"n","edges","left"} or
        type(raw.get("n")) is not int or not 2<=raw["n"]<=12 or
        type(raw.get("edges")) is not list or len(raw["edges"])>132):
        raise ValueError("bounded graph instance")
    n=raw["n"]; directed=structure in ("digraph","finite_poset")
    es=set()
    for e in raw["edges"]:
        if (type(e) is not list or len(e)!=2 or any(type(v) is not int or not 0<=v<n for v in e)
            or e[0]==e[1]):
            raise ValueError("simple graph edge")
        a,b=e
        es.add((a,b) if directed else tuple(sorted(e)))
    if len(es)!=len(raw["edges"]):
        raise ValueError("duplicate graph edge")
    L=raw.get("left",[])
    if (type(L) is not list or any(type(v) is not int or not 0<=v<n for v in L)
        or len(L)!=len(set(L)) or L and structure!="bipartite_graph"):
        raise ValueError("graph partition")
    left=set(L)
    if structure=="bipartite_graph" and any((a in left)==(b in left) for a,b in es):
        raise ValueError("invalid submitted partition")
    return n,es,directed,left


def _features_input(row):
    if (type(row) is not dict or any(type(row.get(k)) is not str for k in ("domain","goal","structure")) or
        row["domain"] not in DOMAINS or row["goal"] not in GOALS or row["structure"] not in STRUCTURES):
        raise ValueError("unreviewed mathematical domain or shape")
    tags=row.get("tags")
    if (type(tags) is not list or len(tags)>20 or any(type(x) is not str or x not in TAGS for x in tags)
        or len(set(tags))!=len(tags)):
        raise ValueError("unreviewed semantic features")
    if row.get("instance") is not None:
        if row["domain"] not in {"graph","order"} or row["structure"] not in (
            "graph","digraph","bipartite_graph","finite_poset","tree"
        ):
            raise ValueError("instance scope")
        _instance(row["instance"],row["structure"])
    return tags


def _vseq(s,n):
    return (type(s) is list and len(s)<=n and all(type(v) is int and 0<=v<n for v in s)
            and len(s)==len(set(s)))


def replay_cert(row):
    """Audits the submitted graph evidence; does not find a witness."""
    try:
        method, cert=row["mechanism"],row["evidence"]
        if CERT_GOAL.get(method)!=row["goal"] or type(cert) is not dict:
            return False
        # Scoping logic: an undirected edge orientation is not an input DAG.
        n,E,directed,L=_instance(row["instance"],row["structure"])
        if (method in ("rank_function","cycle_obstruction"))!=directed:
            return False
        V=set(range(n))
        if method=="rank_function":
            order=cert["order"]
            if not _vseq(order,n) or len(order)!=n:
                return False
            idx={a:j for j,a in enumerate(order)}
            return all(idx[a]<idx[b] for a,b in E)
        if method in ("cycle_obstruction","odd_cycle"):
            cycle=cert["cycle"]
            return (_vseq(cycle,n) and
                    (len(cycle)>=2 if directed else len(cycle)>=3 and len(cycle)%2==1) and
                    all(((a,b) if directed else tuple(sorted((a,b)))) in E
                        for a,b in zip(cycle,cycle[1:]+cycle[:1])))
        if method=="partition_coloring":
            colors=cert["colors"]
            return (type(colors) is list and len(colors)==n and all(type(c) is int and c in (0,1) for c in colors)
                    and all(colors[a]!=colors[b] for a,b in E))
        if method=="cover_duality":
            matching=cert["matching"]; cover=cert["cover"]
            if row["structure"]!="bipartite_graph" or not _vseq(cover,n) or type(matching) is not list or len(matching)!=len(cover):
                return False
            if any(type(pair) is not list or not _vseq(pair,n) or len(pair)!=2 or tuple(sorted(pair)) not in E for pair in matching):
                return False
            return len({x for e in matching for x in e})==2*len(matching) and all(a in cover or b in cover for a,b in E)
        if method=="component_cut":
            cut=cert["side"]
            return _vseq(cut,n) and 0<len(cut)<n and all((a in cut)==(b in cut) for a,b in E)
        if method=="spanning_tree":
            tree=cert["tree"]
            if type(tree) is not list or len(tree)!=n-1 or any(type(p) is not list or not _vseq(p,n) or len(p)!=2 or tuple(sorted(p)) not in E for p in tree):
                return False
            parts=list(range(n))
            def root(a):
                while a!=parts[a]:
                    a=parts[a]
                return a
            for a,b in tree:
                a,b=root(a),root(b)
                if a==b:
                    return False
                parts[a]=b
            return len({root(v) for v in V})==1
    except (ValueError,TypeError,KeyError):
        return False
    return False


def audit(rows):
    """Reviewed datasets must pass independent, closed-schema source/evidence checks."""
    if type(rows) is not list or not 1<=len(rows)<=MAX_ROWS:
        raise ValueError("bounded research records")
    accepted=[]; seen=set()
    history=None
    fields={"id","family","domain","statement","assumptions","goal","structure","tags",
            "mechanism","role","scope","provenance","evidence","instance"}
    for r in rows:
        _features_input(r)
        if set(r)!=fields or not _family(r["id"]) or not _family(r["family"]) or r["id"] in seen:
            raise ValueError("record schema or duplicate id")
        if (not _short(r["statement"],1000) or type(r["assumptions"]) is not list or
            len(r["assumptions"])>12 or any(not _short(x,300) for x in r["assumptions"])
            or not _short(r["scope"],300) or type(r["mechanism"]) is not str or
            r["mechanism"] not in ROLE or ROLE[r["mechanism"]]!=r["role"]):
            raise ValueError("record scope or proof role")
        p=r["provenance"]
        if (type(p) is not dict or set(p)!={"origin","source","revision","locator","review"}
            or type(p["origin"]) is not str or p["origin"] not in ORIGINS
            or any(not _short(v,300) for v in p.values())):
            raise ValueError("record provenance")
        if p["origin"]=="synthetic_exact":
            if r["instance"] is None or not replay_cert(r):
                raise ValueError("synthetic certificate failed independent replay")
        else:
            if history is None:
                history=_labels()
            if key(r) not in history:
                raise ValueError("historical row lacks pinned individual review")
        seen.add(r["id"]); accepted.append(r)
    return accepted


def _shape(row):
    if row.get("instance") is None:
        return key([row["domain"],"historical",row["structure"],row["goal"]," ".join(row["statement"].casefold().split())])
    n,E,D,L=_instance(row["instance"],row["structure"])
    inp=[[] for _ in range(n)]; out=[[] for _ in range(n)]
    for a,b in E:
        out[a].append(b);inp[b].append(a)
        if not D:
            out[b].append(a);inp[a].append(b)
    colors=[key([v in L,len(inp[v]),len(out[v])]) for v in range(n)]
    for _ in range(4):
        colors=[key([c,sorted(colors[i] for i in inp[v]),sorted(colors[i] for i in out[v])])
                for v,c in enumerate(colors)]
    return key([row["domain"],row["goal"],D,sorted(colors)])


def _tokens(row):
    tags=sorted(_features_input(row))
    g,s=row["goal"],row["structure"]
    cues={"bias","goal:"+g,"structure:"+s,"domain:"+row["domain"],"task:"+s+"/"+g}
    cues.update("has:"+t for t in tags)
    cues.update("goal-tag:"+g+"/"+t for t in tags)
    if row.get("instance") is not None:
        n,E,D,L=_instance(row["instance"],s)
        di=[0]*n;do=[0]*n
        for a,b in E:
            do[a]+=1;di[b]+=1
            if not D:
                do[b]+=1;di[a]+=1
        cues.update(("size:"+str((n+1)//3),"edges:"+str(min(len(E)//3,10)),
                     "max-degree:"+str(max(do)),
                     "zeros:"+str(min(sum(x==0 for x in do),4)),
                     "goal-degree:"+g+"/"+str(max(do))))
        if D:
            cues.update(("has-source:"+str(0 in di),"has-sink:"+str(0 in do)))
        if L:
            cues.add("partition-balanced:"+str(abs(n-2*len(L))<=1))
    return sorted(cues)


def _fit(rows,epochs=16,base=None):
    labels=sorted({r["mechanism"] for r in rows}|set(base["labels"] if base else ()))
    counts=Counter(r["mechanism"] for r in rows)
    W={m:dict(base["weights"].get(m,{}) if base else {}) for m in labels}
    seq=[(r["mechanism"],_tokens(r)) for r in sorted(rows,key=lambda q:q["id"])]
    rng=Random(309712)
    for epoch in range(epochs):
        rng.shuffle(seq)
        for y,features in seq:
            p=_scores(labels,W,features)
            rate=.16/(1+.07*epoch)
            scale=max(1.,len(features)**.5)
            for m in labels:
                df=rate*((m==y)-p[m])/scale
                for f in features:
                    W[m][f]=.999*W[m].get(f,0.)+df
    return dict(schema=VERSION,labels=labels,weights=W,
                counts=dict(counts),families=sorted({r["family"] for r in rows}|set(base["families"] if base else [])),
                shapes=sorted({_shape(r) for r in rows}|set(base["shapes"] if base else [])),
                origins=dict(Counter(r["provenance"]["origin"] for r in rows)))


def _scores(labels,weights,features):
    v={m:sum(weights[m].get(f,0.) for f in features) for m in labels}
    z=max(v.values())
    w={m:exp(x-z) for m,x in v.items()}
    total=sum(w.values())
    return {m:x/total for m,x in w.items()}


def train(rows,epochs=16):
    if type(epochs) is not int or not 1<=epochs<=40:
        raise ValueError("semantic learner epochs")
    return _fit(audit(rows),epochs)


def route(model,case):
    if (type(model) is not dict or model.get("schema")!=VERSION or
        type(model.get("labels")) is not list or not 1<=len(model["labels"])<=len(ROLE) or
        any(type(a) is not str or a not in ROLE for a in model["labels"])):
        raise ValueError("semantic learner model")
    ws=model.get("weights")
    if (len(set(model["labels"]))!=len(model["labels"]) or type(ws) is not dict
        or set(ws)!=set(model["labels"]) or any(
           type(w) is not dict or len(w)>4096 or
           any(not _short(k,300) or type(v) not in (int,float) or abs(v)>100 or not isfinite(v)
               for k,v in w.items()) for w in ws.values())):
        raise ValueError("semantic learner weights")
    keep={"domain","goal","structure","tags","instance"}
    if type(case) is not dict or set(case)-keep:
        raise ValueError("unlabeled typed route only")
    scores=_scores(model["labels"],model["weights"],_tokens(case))
    ranked=sorted(scores,key=lambda m:(-scores[m],m))
    return dict(recommendations=[dict(mechanism=m,role=ROLE[m],score=scores[m]) for m in ranked],
                status="advisory",scope="routing only; independently verify any proof")


def _disjoint(a,b):
    if ({r["family"] for r in a}&{r["family"] for r in b} or
        {_shape(r) for r in a}&{_shape(r) for r in b} or
        {r["id"] for r in a}&{r["id"] for r in b}):
        raise ValueError("semantic dataset family or notation duplicate leakage")


def compare(historical,support,holdout):
    """Held-out recovery of reviewed mechanism labels, not proof capability."""
    a,b,c=map(audit,(historical,support,holdout))
    _disjoint(a,b); _disjoint(a,c); _disjoint(b,c)
    cold=_fit(a); warm=_fit(b,10,cold)
    fixed={"acyclic":"rank_function","bipartite":"partition_coloring",
           "matching_number":"cover_duality","connected":"spanning_tree"}
    majority=Counter(r["mechanism"] for r in a)
    maj=sorted(majority,key=lambda m:(-majority[m],m))
    tests=[]
    for r in c:
        x={k:r[k] for k in ("domain","goal","structure","tags","instance")}
        pred=lambda model:[i["mechanism"] for i in route(model,x)["recommendations"]]
        guesses=dict(cold=pred(cold),warm=pred(warm),majority=maj,
                     fixed=[fixed.get(r["goal"],maj[0])])
        # Separate mechanism-label recovery from actual execution and proof replay.
        tactics={}
        if x["instance"] is not None:
            from .semantic_graph_tactics import attempt
            for arm,ordered in guesses.items():
                tactics[arm]=attempt(x,ordered[0],256)
            # A stronger transparent comparator may try every applicable
            # exact tactic, with the same *total* grant, not 256 each.
            grant=256; fixed_result=dict(status="open",work=0)
            for m,g in CERT_GOAL.items():
                if g!=x["goal"] or not grant:
                    continue
                result=attempt(x,m,grant)
                grant-=result["work"]
                fixed_result=dict(result,work=256-grant)
                if result["status"]=="verified":
                    break
            tactics["fixed_portfolio"]=fixed_result
        tests.append(dict(id=r["id"],family=r["family"],origin=r["provenance"]["origin"],
                          expected=r["mechanism"],predictions=guesses,exact_first_tactic=tactics))
    summary={}
    for arm in ("cold","warm","majority","fixed"):
        summary[arm]=dict(top1=sum(x["predictions"][arm][0]==x["expected"] for x in tests),
                          top3=sum(x["expected"] in x["predictions"][arm][:3] for x in tests)
                          if arm!="fixed" else None)
    eligible=[x for x in tests if x["exact_first_tactic"]]
    finite_first={arm:dict(cases=len(eligible),
                           verified=sum(x["exact_first_tactic"][arm]["status"]=="verified" for x in eligible),
                           work=sum(x["exact_first_tactic"][arm]["work"] for x in eligible))
                  for arm in ("cold","warm","majority","fixed","fixed_portfolio")}
    return dict(kind="reviewed mechanism recovery, not independent proof discovery",
                finite_first_tactic=finite_first,finite_per_case_budget=256,
                split=key([[r["id"] for r in rows] for rows in (a,b,c)]),
                sizes=dict(base=len(a),support=len(b),holdout=len(c)),
                origins={k:dict(Counter(r["provenance"]["origin"] for r in rows))
                         for k,rows in (("base",a),("support",b),("holdout",c))},
                baseline_checkpoint=key(cold),warm_checkpoint=key(warm),summary=summary,cases=tests)


def dispatch_semantic(command,d):
    cmd=command.upper().removeprefix("FRONTIER ").removeprefix("LOGOS ")
    fields={"SEMANTIC TRAIN":{"records","epochs"},"SEMANTIC ROUTE":{"model","case"},
            "SEMANTIC EVALUATE":{"base","support","holdout"},"SEMANTIC STATUS":set()}
    if cmd not in fields or type(d) is not dict or set(d)-fields[cmd] or len(wire(d))>512000:
        raise ValueError("semantic PAIDEIA command or bounds")
    if cmd=="SEMANTIC STATUS":
        n=Counter(r["provenance"]["origin"] for r in _labels().values())
        return dict(reviewed_historical=n["historical_reviewed"],
                    reviewed_source=n["source_reviewed"],scope=sorted(DOMAINS))
    if cmd=="SEMANTIC TRAIN":
        return train(d["records"],d.get("epochs",16))
    if cmd=="SEMANTIC ROUTE":
        return route(d["model"],d["case"])
    return compare(d["base"],d["support"],d["holdout"])
