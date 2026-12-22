"""Proof-directed concept generation and recursive selection of source claims."""
import re
from frontier.forge import engine
from frontier.forge.first_order import KIND,parse
from frontier.forge.ir import digest
from frontier.forge.logic import Reader,need,prenex,sentence
from .semantic import translate


def shape(text):
    reader = Reader()
    form = reader.read(text)
    return sentence(*prenex(form)),reader.signature


def terms(t):
    if type(t) is int:
        return
    yield t
    for arg in t[1]:
        yield from terms(arg)


def atoms(f):
    if f[0]=="atom":
        yield f
    elif f[0]=="!":
        yield from atoms(f[1])
    elif f[0] in ("forall","exists"):
        yield from atoms(f[2])
    else:
        yield from atoms(f[1])
        yield from atoms(f[2])


def concepts(problem):
    """Invent image predicates for subterms. A candidate has no logical force yet."""
    sig,axioms,goal = parse(problem)
    result = {}
    prefix = "w"
    while any(k.startswith(prefix) for k in sig):
        prefix += "w"
    def text(t,ids):
        if type(t) is int:
            return ids.setdefault(t,prefix+str(len(ids)))
        return t[0]+"("+",".join(text(a,ids) for a in t[1])+")"
    for f in [goal]+axioms:
        for _,_,args in atoms(f):
            for a in args:
                for t in terms(a):
                    ids = {}
                    value = text(t,ids)
                    if not ids or len(ids)>4:
                        continue
                    body = "exists "+",".join(ids.values())+". "+value+"="+prefix
                    result.setdefault("forall "+prefix+". "+body,
                                      dict(parameter=prefix,definition=body,origin="term image"))
                    if len(result)>=32:
                        return result
    return result


def investigate(target,budget=100000,limit=12,documents=None):
    sig,_,_ = parse(target)
    need(type(budget) is int and 0<=budget<=1000000)
    need(type(limit) is int and 0<=limit<=32)
    documents = [] if documents is None else documents
    need(type(documents) is list and len(documents)<=64)
    library = {}
    for d in documents:
        need(type(d) is dict and set(d)=={"id","text","references"})
        k = d["id"]
        need(type(k) is str and 0<len(k)<=180 and k not in library and type(d["text"]) is str)
        need(type(d["references"]) is list and all(type(x) is str for x in d["references"]))
        library[k] = d
    need(all(x in library for d in documents for x in d["references"]),"unknown local reference")
    # A citation component may have no root. Seed it by symbol overlap.
    unread = set(library)
    linked = set()
    index = {k:set(re.findall(r"[A-Za-z][A-Za-z0-9_]*",d["text"])) for k,d in library.items()}
    visited,records,attempts = set(),[],[]
    candidates = concepts(target)
    cache = {}
    remaining = budget
    trials = 0

    def prove(axioms,goal,phase):
        nonlocal remaining
        p = dict(kind=KIND,axioms=axioms,goal=goal)
        k = digest(p)
        if k in cache:
            return cache[k]
        if remaining<2:
            return None
        out = engine.research(p,budget=min(100000,remaining-1),evaluation=True)
        remaining -= out["work"]+1
        c = out["certificate"]
        verdict = engine.verify(p,c) if c else {}
        if not verdict.get("accepted"):
            c = None
        attempts.append(dict(phase=phase,goal=goal,assumptions=axioms,status=out["status"],
                             work=out["work"]+1,reason=out.get("reason")))
        cache[k] = c
        return c

    def consult(wanted):
        # Traverse local citations only when an obligation did not close.
        names = set(shape(wanted)[1])
        eligible = [k for k in unread if index[k] & names]
        if not eligible or len(visited)>=limit:
            return False
        def relevance(key):
            return (key not in linked,-len(index[key]&names),key)
        key = min(eligible,key=relevance)
        unread.remove(key)
        visited.add(key)
        d = library[key]
        report = translate(d["text"])
        records.append(dict(id=key,obstacle=wanted,via_reference=key in linked,translation=report))
        linked.update(d["references"])
        if any(r.get("reason")!="one explicit conclusion is required" for r in report["unresolved"]):
            return True
        for row in report["statements"]:
            if row["role"]=="axiom":
                continue
            expr = row["formula"]
            if all(sig.get(k)==v for k,v in shape(expr)[1].items()):
                candidates[expr] = dict(origin=key,line=row["line"])
        return True

    def solve(goal,ancestors):
        nonlocal trials
        c = prove(target["axioms"],goal,"base")
        if c:
            if "countermodel" in c["receipt"]:
                return None
            return [dict(claim=goal,inputs=list(range(len(target["axioms"]))),receipt=c["receipt"])]
        if trials>=limit or remaining<2 or len(ancestors)>=12:
            return None
        key,signature = shape(goal)
        seen = ancestors|{key}
        while remaining>=2 and trials<limit:
            consulted = consult(goal)
            def priority(t):
                _,s = shape(t)
                return (candidates[t]["origin"]=="term image",-len(signature.keys() & s.keys()),len(t),t)
            choice = next((t for t in sorted(candidates,key=priority)
                           if shape(t)[0] not in seen and signature.keys() & shape(t)[1].keys()),None)
            if choice is None:
                if consulted:
                    continue
                break
            seen.add(shape(choice)[0])
            trials += 1
            bridge = prove([choice],goal,"sufficiency")
            if not bridge or "countermodel" in bridge["receipt"]:
                continue
            prefix = solve(choice,ancestors|{key})
            if prefix:
                return prefix+[dict(claim=goal,inputs=[len(target["axioms"])+len(prefix)-1],
                                    receipt=bridge["receipt"])]
        return None

    steps = solve(target["goal"],set())
    cert = cache.get(digest(target))
    if steps and len(steps)>1:
        witness = steps[0]["receipt"]["consistency"]
        # Extend the original theory's model to goal-only symbols.
        symbols = dict(witness["symbols"])
        for f,(k,a) in sig.items():
            symbols.setdefault(f,dict(kind=k,arity=a,table=[0]*witness["order"]**a))
        receipt = dict(contract=digest(target),steps=steps,consistency=witness | {"symbols":symbols})
        cert = dict(kind=engine.EXPLORE_TAG,problem=digest(target),receipt=receipt)
    verdict = engine.verify(target,cert) if cert else {}
    if not verdict.get("accepted"):
        cert = None
    status = ("verified" if verdict.get("polarity")=="proof" else "refuted") if cert else "open"
    return dict(status=status,certificate=cert,replay=verdict,work=budget-remaining,
                invented=[dict(claim=t,**meta) for t,meta in candidates.items()],
                chain=[s["claim"] for s in steps] if status=="verified" else [],
                attempts=attempts,reading=records,unread=sorted(set(library)-visited),
                scope="Only the replayed conclusion is certified. Source assumptions are never imported.")
