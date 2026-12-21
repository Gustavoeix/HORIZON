"""Cost-aware PAIDEIA for exact, finite, benign Horn inference controls."""
from collections import deque
from math import sqrt, isfinite
from .morphe import key, wire

ARMS=("agenda","cone")
FORMAT="paideia36-horn-v1"
WIDTH=10


def _data(d):
    if type(d) is not dict or set(d)!={"n","facts","rules","goal"}:
        raise ValueError("positive Horn instance")
    n,g,f,rs=(d[k] for k in ("n","goal","facts","rules"))
    if type(n) is not int or not 2<=n<=64:
        raise ValueError("atom count")
    def atom(v):
        return type(v) is int and 0<=v<n
    if not atom(g) or type(f) is not list or not all(map(atom,f)) or len(set(f))!=len(f):
        raise ValueError("facts or goal")
    if type(rs) is not list or len(rs)>160:
        raise ValueError("rule count")
    rules=[]
    for row in rs:
        if type(row) is not list or len(row)!=2:
            raise ValueError("Horn rule")
        a,b=row
        if (type(a) is not list or not 1<=len(a)<=8 or not all(map(atom,a)) or
            len(set(a))!=len(a) or not atom(b)):
            raise ValueError("Horn premises")
        rules.append((tuple(sorted(a)),b))
    if len(rules)!=len(set(rules)):
        raise ValueError("duplicate rules")
    return n,g,set(f),rules


def _budget(b):
    if type(b) is not int or not 1<=b<=512:
        raise ValueError("Horn work grant")


def _indexes(n,rules):
    heads=[[] for _ in range(n)]; uses=[[] for _ in range(n)]
    for i,(a,b) in enumerate(rules):
        heads[b].append(i)
        for x in a:
            uses[x].append(i)
    return heads,uses


def _terminal_cert(n,g,f,rules,out):
    x=out["certificate"]
    if type(x) is not dict:
        return False
    if out["status"]=="entails" and set(x)=={"derivation"}:
        known=set(f); used=set()
        if type(x["derivation"]) is not list:
            return False
        for j in x["derivation"]:
            if type(j) is not int or not 0<=j<len(rules) or j in used:
                return False
            u,v=rules[j]
            if not set(u)<=known or v in known:
                return False
            known.add(v); used.add(j)
        return g in known
    if out["status"]=="countermodel" and set(x)=={"true"}:
        m=x["true"]
        if type(m) is not list or any(type(a) is not int or not 0<=a<n for a in m) or len(m)!=len(set(m)):
            return False
        A=set(m)
        return f<=A and g not in A and all(not set(u)<=A or v in A for u,v in rules)
    return False


def trace(d,budget,method):
    """Construct a transparent agenda or goal-cone trace at a fixed grant."""
    n,g,f,rules=_data(d);_budget(budget)
    if method not in ARMS:
        raise ValueError("unknown Horn tactic")
    H,U=_indexes(n,rules)
    steps=[]; deriv=[]
    R={g} if method=="cone" else set(range(n))
    so=deque([(g,0)]) if method=="cone" else deque()
    chosen=set() if method=="cone" else set(range(len(rules)))
    A=None; active=None; pending=None; relevant_uses=None
    def result(status,cert):
        return dict(method=method,status=status,certificate=cert,steps=steps,work=len(steps))
    if g in f:
        return result("entails",dict(derivation=[]))
    while True:
        if so:
            if len(steps)==budget:
                return result("budget",None)
            v,k=so[0]
            if k==len(H[v]):
                so.popleft(); steps.append(["cone_seal",v])
            else:
                j=H[v][k];so[0]=(v,k+1);chosen.add(j)
                for a in rules[j][0]:
                    if a not in R:
                        R.add(a);so.append((a,0))
                steps.append(["cone_rule",v,j])
            continue
        if A is None:
            A=f&R; active=deque((v,0) for v in sorted(A)); pending=[len(a) for a,_ in rules]
            relevant_uses=[[j for j in row if j in chosen] for row in U]
        if g in A:
            return result("entails",dict(derivation=deriv))
        if not active:
            return result("countermodel",{"true":sorted(A|(set(range(n))-R))})
        if len(steps)==budget:
            return result("budget",None)
        v,k=active[0]
        if k==len(relevant_uses[v]):
            active.popleft();steps.append(["agenda_seal",v])
        else:
            i=relevant_uses[v][k];active[0]=(v,k+1)
            if i in chosen:
                a,b=rules[i];pending[i]-=1
                if pending[i]==0 and b not in A:
                    A.add(b); active.append((b,0));deriv.append(i)
            steps.append(["agenda_use",v,i])


def replay(d,budget,t):
    """Independent replay of every charged proof-search event and terminal witness."""
    n,g,F,rules=_data(d);_budget(budget)
    if (type(t) is not dict or set(t)!={"method","status","certificate","steps","work"}
        or t["method"] not in ARMS or type(t["work"]) is not int or type(t["steps"]) is not list
        or t["work"]!=len(t["steps"]) or t["work"]>budget):
        raise ValueError("trace shape or budget")
    heads,uses=_indexes(n,rules)
    cone=t["method"]=="cone" and g not in F
    relevant={g} if cone else set(range(n))
    frontier=[g] if cone else []
    seen_edges=set()
    selected=set() if cone else set(range(len(rules)))
    derived=None; fifo=[]; consumed=set(); proof=[]
    def begin():
        nonlocal derived,fifo
        if not frontier and derived is None:
            derived=F&relevant; fifo=sorted(derived)
    def rule_next(table,v,done):
        return next((i for i in table[v] if (v,i) not in done),None)
    for line in t["steps"]:
        if (type(line) is not list or len(line) not in (2,3) or type(line[1]) is not int or
            len(line)==3 and type(line[2]) is not int):
            raise ValueError("charged event type")
        if g in F:
            raise ValueError("work continued after original fact")
        begin()
        if frontier:
            a=frontier[0];j=rule_next(heads,a,seen_edges)
            if j is None:
                if line!=["cone_seal",a]:
                    raise ValueError("goal cone seal")
                frontier.pop(0)
            else:
                if line!=["cone_rule",a,j]:
                    raise ValueError("goal cone edge")
                seen_edges.add((a,j));selected.add(j)
                for b in rules[j][0]:
                    if b not in relevant:
                        relevant.add(b);frontier.append(b)
        else:
            if not fifo or g in derived:
                raise ValueError("work continued after terminal state")
            a=fifo[0];j=next((i for i in uses[a] if i in selected and (a,i) not in consumed),None)
            if j is None:
                if line!=["agenda_seal",a]:
                    raise ValueError("agenda seal")
                fifo.pop(0)
            else:
                if line!=["agenda_use",a,j]:
                    raise ValueError("agenda incidence")
                consumed.add((a,j))
                u,v=rules[j]
                if j in selected and v not in derived and all((b,j) in consumed for b in u):
                    derived.add(v);fifo.append(v);proof.append(j)
    begin()
    if g in F or derived is not None and g in derived:
        expected="entails"; evidence=dict(derivation=proof)
    elif not frontier and not fifo:
        expected="countermodel";evidence={"true":sorted(derived|(set(range(n))-relevant))}
    else:
        expected="budget";evidence=None
    if (t["status"]!=expected or t["certificate"]!=evidence or
        (t["work"]!=budget if expected=="budget" else not _terminal_cert(n,g,F,rules,t))):
        raise ValueError("replay rejects uncertified outcome")
    return dict(status=expected,work=t["work"],verified=expected!="budget",
                scope="finite Horn entailment/model only" if expected!="budget" else "unknown after complete grant")


def fingerprint(d):
    n,g,f,rs=_data(d)
    cs=[key(["atom",i==g,i in f]) for i in range(n)]+[key(["rule",len(u)]) for u,_ in rs]
    edges=[[] for _ in cs]
    for j,(u,v) in enumerate(rs,n):
        edges[j].append(("head",v));edges[v].append(("from",j))
        for a in u:
            edges[j].append(("body",a));edges[a].append(("used",j))
    for _ in range(5):
        cs=[key([c,sorted((k,cs[v]) for k,v in edges[i])]) for i,c in enumerate(cs)]
    return key(sorted(cs))


def _features(d):
    n,g,f,rs=_data(d); H,U=_indexes(n,rs)
    direct=H[g]; fringe={a for j in direct for a in rs[j][0]}
    near=set(direct)|{i for a in fringe for i in H[a]}
    vol=sum(len(a) for a,_ in rs)
    incident=sum(len(U[a]) for a in f)
    return [1.,n/64.,len(rs)/160.,len(f)/64.,sum(len(a)>1 for a,_ in rs)/max(1,len(rs)),
            min(1.,len(direct)/16.),len(fringe)/64.,len(near)/max(1,len(rs)),
            incident/max(1,vol),len(f&fringe)/max(1,len(fringe))]


def heuristic(d):
    """Strong transparent baseline: target two-layer cone and live incidence."""
    n,g,f,rs=_data(d);H,U=_indexes(n,rs)
    if g in f or not H[g]:
        return "agenda" if g in f else "cone"
    immediate={j for j in H[g]}
    if any(set(rs[j][0])<=f for j in immediate) and len(f)<=4:
        return "agenda"
    parents={a for j in immediate for a in rs[j][0]}
    near=immediate|{j for a in parents for j in H[a]}
    live={j for a in f for j in U[a]}
    return "cone" if len(near)*2<len(rs) and len(live)>len(near)+2 else "agenda"


def _rows(rows):
    if type(rows) is not list or not 1<=len(rows)<=28:
        raise ValueError("bounded family observations")
    families=set(); shapes=set()
    for row in rows:
        if (type(row) is not dict or set(row)-{"family","instance","traces"} or
            not {"family","instance"}<=set(row) or type(row["family"]) is not str or not 1<=len(row["family"])<=80):
            raise ValueError("typed experiment row")
        sig=fingerprint(row["instance"])
        if sig in shapes:
            raise ValueError("duplicate notation-equivalent instance")
        shapes.add(sig); families.add(row["family"])
    return families,shapes


def _model(m,budget):
    if (type(m) is not dict or m.get("schema")!=FORMAT or m.get("budget")!=budget
        or set(m.get("weights",{}))!=set(ARMS) or type(m.get("prototypes")) is not list
        or not 1<=len(m["prototypes"])<=56):
        raise ValueError("Horn policy snapshot")
    def vec(w,n):
        return type(w) is list and len(w)==n and all(type(v) in (int,float) and abs(v)<=20 and isfinite(v) for v in w)
    if any(not vec(w,WIDTH) for w in m["weights"].values()) or any(
       type(p) is not dict or set(p)!={"x","scores"} or not vec(p["x"],WIDTH)
       or type(p["scores"]) is not list or len(p["scores"])!=len(ARMS)
       or any(type(v) not in (float,int) or not -1<=v<=2 for v in p["scores"])
       for p in m["prototypes"]
    ):
        raise ValueError("Horn policy numeric evidence")


def fit(rows,budget=48,seed=None,epochs=12):
    _budget(budget); fs,hs=_rows(rows)
    if type(epochs) is not int or not 1<=epochs<=32:
        raise ValueError("Horn policy epochs")
    if seed is not None:
        _model(seed,budget)
        if fs&set(seed["families"]) or hs&set(seed["fingerprints"]):
            raise ValueError("adaptation overlap")
    W={a:list(seed["weights"][a]) if seed else [0.]*WIDTH for a in ARMS}
    probes=[]; summaries=[]
    for row in rows:
        d=row["instance"]; x=_features(d); values=[]
        supplied=row.get("traces")
        if supplied is not None and (type(supplied) is not dict or set(supplied)!=set(ARMS)):
            raise ValueError("explicit paired traces")
        for a in ARMS:
            r=supplied[a] if supplied is not None else trace(d,budget,a)
            checked=replay(d,budget,r)
            if r["method"]!=a:
                raise ValueError("tactic label is not bound to replay")
            # A failed grant is zero closure, not a refutation; work is charged
            # in both cases. Verified closures dominate success-efficiency score.
            worth=2*int(checked["verified"])-checked["work"]/budget
            values.append(worth)
            summaries.append(dict(family=row["family"],fingerprint=fingerprint(d),tactic=a,
                                  proof=checked["verified"],work=checked["work"],hash=key(r),
                                  origin="submitted_rechecked" if supplied is not None else "generated_exact_control"))
        probes.append(dict(x=x,scores=values))
    for _ in range(epochs):
        for p in probes:
            x=p["x"]
            for i,a in enumerate(ARMS):
                w=W[a];target=p["scores"][i]
                delta=target-sum(u*v for u,v in zip(w,x))
                rate=.18/max(1.,sum(v*v for v in x))
                for j,v in enumerate(x):
                    w[j]=max(-20.,min(20.,.997*w[j]+rate*delta*v))
    model=dict(schema=FORMAT,budget=budget,weights=W,
               prototypes=[*(seed["prototypes"] if seed else []),*probes],
               families=sorted(fs|set(seed["families"] if seed else [])),
               fingerprints=sorted(hs|set(seed["fingerprints"] if seed else [])))
    _model(model,budget)
    return dict(model=model,receipts=summaries)


def decide(model,d,budget,confidence=True):
    _model(model,budget); x=_features(d)
    rows=sorted([(sqrt(sum((a-b)**2 for a,b in zip(x,p["x"]))),i,p["scores"])
                 for i,p in enumerate(model["prototypes"])],key=lambda q:q[:2])[:5]
    drift=rows[0][0]
    values={}
    for i,a in enumerate(ARMS):
        neighbors=[y[i] for _,_,y in rows]
        per=sum(neighbors)/len(neighbors)
        values[a]=.55*sum(u*v for u,v in zip(model["weights"][a],x))+.45*per
    estimated=max(ARMS,key=lambda a:values[a]); margin=abs(values["agenda"]-values["cone"])
    deltas=[r[2][0]-r[2][1] for r in rows];avg=sum(deltas)/len(deltas)
    spread=sqrt(sum((v-avg)**2 for v in deltas)/len(deltas))
    uncertain=drift>.48 or margin<.065+.4*spread or len(rows)<3
    return dict(action=heuristic(d) if confidence and uncertain else estimated,
                abstained=confidence and uncertain,heuristic=heuristic(d),
                drift=drift,margin=margin,spread=spread,values=values)


def guarded_adapt(seed,support,guard,budget=48,epochs=8):
    """Train an isolated support clone and require a replayed no-regression gate."""
    _model(seed,budget)
    fs,hs=_rows(guard);sf,sh=_rows(support)
    if (fs&(sf|set(seed["families"])) or hs&(sh|set(seed["fingerprints"]))
        or any("traces" in r for r in guard)):
        raise ValueError("adaptation guard overlap or labeled guard")
    candidate=fit(support,budget,seed,epochs)
    before=key(seed); proposed=key(candidate["model"])
    audited=[]
    for row in guard:
        d=row["instance"]
        opts={"baseline":heuristic(d),"seed":decide(seed,d,budget)["action"],
              "candidate":decide(candidate["model"],d,budget)["action"]}
        result={a:dict(tactic=m,**replay(d,budget,trace(d,budget,m))) for a,m in opts.items()}
        audited.append(dict(family=row["family"],fingerprint=fingerprint(d),arms=result))
    if before!=key(seed) or proposed!=key(candidate["model"]):
        raise ValueError("guard changed a policy snapshot")
    lost=[q["fingerprint"] for q in audited if not q["arms"]["candidate"]["verified"] and
          (q["arms"]["baseline"]["verified"] or q["arms"]["seed"]["verified"])]
    totals={a:dict(verified=sum(q["arms"][a]["verified"] for q in audited),
                   work=sum(q["arms"][a]["work"] for q in audited))
            for a in ("baseline","seed","candidate")}
    def better(left,right):
        return ((left["verified"],-left["work"])>(right["verified"],-right["work"]))
    accepted=(not lost and better(totals["candidate"],totals["baseline"])
              and better(totals["candidate"],totals["seed"]))
    return dict(status="candidate_passed" if accepted else "kept_seed",
                model=candidate["model"] if accepted else seed,
                excluded=lost,guard=audited,summary=totals,submitted_candidate=proposed,
                support_receipts=candidate["receipts"])


def evaluate(base,support,holdout,budget=48,guard=None):
    parts=[_rows(rows) for rows in (base,support,holdout)]
    for i,(f,h) in enumerate(parts):
        if any(f&a or h&b for a,b in parts[:i]):
            raise ValueError("heldout family or notation overlap")
    if any("traces" in r for r in holdout):
        raise ValueError("query answers cannot enter evaluation")
    cold=fit(base,budget);warm=fit(support,budget,cold["model"],epochs=8)
    protected=None
    if guard is not None:
        f,h=_rows(guard)
        if f&parts[2][0] or h&parts[2][1]:
            raise ValueError("guard overlaps heldout")
        protected=guarded_adapt(cold["model"],support,guard,budget)
    digest=key([cold["model"],warm["model"],protected["model"] if protected else None]); results=[]
    for q in holdout:
        d=q["instance"]
        arms=dict(heuristic=dict(action=heuristic(d),abstained=False),
                  cold=decide(cold["model"],d,budget),
                  warm=decide(warm["model"],d,budget),
                  warm_forced=decide(warm["model"],d,budget,confidence=False))
        if protected is not None:
            arms["warm_guarded"]=decide(protected["model"],d,budget)
        for k,p in arms.items():
            r=trace(d,budget,p["action"])
            p.update(replay(d,budget,r));p["trace"]=r
        results.append(dict(family=q["family"],instance=d,arms=arms))
    assert digest==key([cold["model"],warm["model"],protected["model"] if protected else None])
    summary={}
    for k in results[0]["arms"]:
        items=[q["arms"][k] for q in results]
        summary[k]=dict(verified=sum(x["verified"] for x in items),work=sum(x["work"] for x in items),
                        abstained=sum(x["abstained"] for x in items))
    return dict(scope="finite positive Horn entailment",budget=budget,heldout=len(results),
                adaptation_guard={k:v for k,v in protected.items() if k!="model"} if protected else None,
                base=cold["receipts"],support=warm["receipts"],policy_digest=digest,summary=summary,results=results)


def dispatch(command,d):
    c=command.upper().removeprefix("FRONTIER ").removeprefix("LOGOS ")
    fields={
        "PAIDEIA36 TRAIN":{"records","budget","epochs"},
        "PAIDEIA36 ADAPT":{"records","budget","epochs","seed","guard"},
        "PAIDEIA36 EVAL":{"base","support","holdout","budget","guard"},
        "PAIDEIA36 TRACE":{"instance","budget","method"},
        "PAIDEIA36 REPLAY":{"instance","budget","trace"},
    }
    if c not in fields or type(d) is not dict or set(d)-fields[c] or len(wire(d))>650000:
        raise ValueError("bounded PAIDEIA36 operation")
    b=d.get("budget",48)
    if c=="PAIDEIA36 TRAIN":
        return fit(d["records"],b,epochs=d.get("epochs",12))
    if c=="PAIDEIA36 ADAPT":
        if "guard" in d:
            return guarded_adapt(d["seed"],d["records"],d["guard"],b,d.get("epochs",8))
        return fit(d["records"],b,seed=d["seed"],epochs=d.get("epochs",8))
    if c=="PAIDEIA36 EVAL":
        return evaluate(d["base"],d["support"],d["holdout"],b,d.get("guard"))
    if c=="PAIDEIA36 TRACE":
        t=trace(d["instance"],b,d.get("method","agenda"))
        return dict(trace=t,replay=replay(d["instance"],b,t))
    return replay(d["instance"],b,d["trace"])
