"""Bounded first-order theory synthesis. No model, network or fixed domain vocabulary."""
from itertools import permutations, product, islice

from frontier.forge import engine
from frontier.forge.ir import digest
from frontier.forge.relational import KIND, explain, parse, require, variables


def render(literals):
    sides = [[],[]]
    for s,name,args in literals:
        sides[int(s>0)].append(name+"("+",".join(args)+")")
    return " & ".join(sides[0])+" -> "+" | ".join(sides[1])


def resolve(left,right):
    """Binary resolution on disjointly renamed universally quantified clauses."""
    def rename(r,prefix):
        return [(s,f,tuple(prefix+str(variables(r).index(x)) for x in args)) for s,f,args in r]
    a,b = rename(left,"a"),rename(right,"b")
    for i,(s,f,xs) in enumerate(a):
        for j,(t,g,ys) in enumerate(b):
            if f!=g or s==t or f=="eq":
                continue
            sub = {}
            def root(x):
                while x in sub:
                    x = sub[x]
                return x
            for x,y in zip(xs,ys):
                if root(x)!=root(y):
                    sub[root(x)] = root(y)
            merged = a[:i]+a[i+1:]+b[:j]+b[j+1:]
            r = list(dict.fromkeys((u,h,tuple(root(x) for x in args)) for u,h,args in merged))
            if not r or len(r)>10 or len(variables(r))>6 or any((-u,h,args) in r for u,h,args in r):
                continue
            yield r


def key(rule):
    names = variables(rule)
    def canonical(order):
        ids = dict(zip(names,order))
        return tuple(sorted((s,f,tuple(sorted(ids[x] for x in args)) if f=="eq"
                             else tuple(ids[x] for x in args)) for s,f,args in rule))
    order = range(len(names))
    if len(names)<=5 and len(rule)<=10:
        return min(map(canonical,permutations(order)))
    return canonical(order)


def invent(problem,limit):
    """Compose up to two generations, prioritizing the goal vocabulary."""
    _,rules,goal,_ = parse(problem)
    pool = [r for r in rules if len(r)<=10 and len(variables(r))<=6][:16]
    wanted = {(s,f) for s,f,_ in goal}
    seen = {key(r) for r in rules+[goal]}
    ranked = []
    for generation in range(2):
        new = []
        for l,r in islice(product(pool,repeat=2),256):
            for candidate in resolve(l,r):
                k = key(candidate)
                if k in seen:
                    continue
                seen.add(k)
                score = 4*len(wanted.intersection((s,f) for s,f,_ in candidate))-len(candidate)
                new.append((score,candidate))
                if len(new)>=64:
                    break
            if len(new)>=64:
                break
        if not new:
            break
        new.sort(key=lambda x:-x[0])
        pool = [r for _,r in new[:8]]+pool[:8]
        ranked.extend(new)
    return [render(r) for _,r in sorted(ranked,key=lambda x:-x[0])[:limit]]


class Lab:
    def __init__(self,budget):
        require(type(budget) is int and 0<=budget<=1000000)
        self.remaining = self.initial = budget
        self.cache = {}

    def check(self,p):
        k = digest(p)
        if k in self.cache:
            return self.cache[k]
        if self.remaining<2:
            return None
        result = engine.research(p,budget=self.remaining-1,evaluation=True)
        self.remaining -= result["work"]+1
        cert = result.get("certificate")
        if cert and engine.verify(p,cert).get("accepted"):
            self.cache[k] = cert
            return cert
        return None

    def compose(self,p,lemmas):
        """Reprove each proposed line. Never accept a line on attribution alone."""
        require(type(lemmas) is list and len(lemmas)<=24)
        axioms = list(p["axioms"])
        chain = []
        for line in lemmas+[p["goal"]]:
            q = dict(kind=KIND,axioms=axioms,goal=line)
            c = self.check(q)
            if not c or "model" in c["receipt"]:
                return dict(status="refuted_step" if c else "open",step=len(chain),
                            obligation=q,witness=c)
            chain.append([line,c["receipt"]])
            axioms = axioms+[line]
        if not lemmas:
            return dict(status="verified",certificate=c)
        receipt = dict(contract=digest(p),chain=chain[:-1],last=chain[-1][1])
        cert = dict(kind=engine.EXPLORE_TAG,problem=digest(p),receipt=receipt)
        require(engine.verify(p,cert)["accepted"],"composed proof rejected")
        return dict(status="verified",certificate=cert)

    def weaken(self,p,cert,limit):
        """Delete premises and alternatives only after a new proof. Save barriers."""
        _,_,goal,_ = parse(p)
        axioms = p["axioms"][:]
        q = p
        barriers = []
        tried = 0
        for kind,parts in (("axiom",axioms),("literal",goal)):
            for item in list(parts):
                if tried>=limit or self.remaining<2:
                    break
                if kind=="literal" and len(parts)==1:
                    break
                reduced = parts.copy()
                reduced.remove(item)
                trial = q | ({"axioms":reduced} if kind=="axiom" else {"goal":render(reduced)})
                tried += 1
                c = self.check(trial)
                if c and "model" not in c["receipt"]:
                    parts[:] = reduced
                    q,cert = trial,c
                elif c:
                    barriers.append(dict(problem=trial,certificate=c))
        return dict(problem=q,certificate=cert,barriers=barriers,attempts=tried)


def translations(source,target,limit):
    """Propose vocabulary and argument permutations, never assumed isomorphisms."""
    sig,_,goal,_ = parse(source)
    other,_,wanted,_ = parse(target)
    symbols = sorted({f for _,f,_ in goal if f!="eq"})
    if not 1<=len(symbols)<=6:
        return
    options = [[(name,order) for name,k in other.items() if k==sig[f] and name!="eq"
                for order in permutations(range(k))] for f in symbols]
    for values in islice(product(*options),limit):
        if len({name for name,_ in values})!=len(symbols):
            continue
        mapping = dict(zip(symbols,values))
        translated = []
        for s,f,args in goal:
            name,order = mapping.get(f,(f,range(len(args))))
            translated.append((s,name,tuple(args[i] for i in order)))
        yield render(translated),mapping


def investigate(target, *, articles=None, budget=50000, limit=6):
    """Audit complete formal arguments, try transfer, synthesize and generalize."""
    parse(target)
    require(type(limit) is int and 0<=limit<=16)
    articles = [] if articles is None else articles
    require(type(articles) is list and len(articles)<=12)
    lab = Lab(budget)
    audits,transfers,lemmas = [],[],[]
    for article in articles:
        require(type(article) is dict and set(article)=={"source","domain","problem","steps"})
        require(all(type(article[k]) is str and article[k] for k in ("source","domain")))
        source = article["problem"]
        parse(source)
        audit = lab.compose(source,article["steps"])
        audits.append(dict(source=article["source"],domain=article["domain"],problem=source,**audit))
        if audit["status"]!="verified":
            continue
        for line,mapping in translations(source,target,limit):
            if line in target["axioms"] or line in lemmas or line==target["goal"]:
                continue
            test = target | {"goal":line}
            c = lab.check(test)
            if c and "model" not in c["receipt"]:
                transfers.append(dict(source=article["source"],mapping=mapping,problem=test,certificate=c))
                lemmas.append(line)
                break
    proposed = invent(target,limit) if limit and lab.remaining else []
    discovered = []
    for line in proposed:
        if len(lemmas)>=limit or lab.remaining<budget//2:
            break
        test = target | {"goal":line}
        c = lab.check(test)
        if c and "model" not in c["receipt"]:
            discovered.append(dict(problem=test,certificate=c))
            if line not in lemmas:
                lemmas.append(line)
    # Check the original goal separately. Its answer never depends on believing a source.
    direct = lab.check(target)
    general = composed = None
    if direct and "model" not in direct["receipt"]:
        general = lab.weaken(target,direct,limit)
    if lemmas and lab.remaining and limit:
        composed = lab.compose(target,lemmas[:min(limit,4,64-len(target["axioms"]))])
    if not direct and composed and composed["status"]=="verified":
        direct = composed["certificate"]
    explanation = explain(target,direct["receipt"]) if direct else None
    return dict(audits=audits,transfers=transfers,generated=discovered,explanation=explanation,
                generalization=general,composition=composed,certificate=direct,
                spent=lab.initial-lab.remaining,
                scope="Consequences of the declared relational axioms only. Transfers are re-proved in the destination.")
