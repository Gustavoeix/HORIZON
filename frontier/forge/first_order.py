"""Sound bounded refutation for arbitrary closed first-order sentences with equality.

Skolem names are fresh. The grounded clauses are necessary conditions only.
Satisfiability of an incomplete grounding never yields a counterexample.
"""
from itertools import combinations, product
from .ir import digest
from .logic import Fuel, Limit, Reader, holds, need, prenex, structure
from .relational import search, dependencies

KIND = "first_order_consequence"


def parse(p):
    need(type(p) is dict and set(p)-{"max_depth"}=={"kind","axioms","goal"} and p["kind"]==KIND)
    need(type(p["axioms"]) is list and len(p["axioms"])<=24)
    need(type(p.get("max_depth",3)) is int and 0<=p.get("max_depth",3)<=32)
    reader = Reader()
    axioms = [reader.read(a) for a in p["axioms"]]
    goal = reader.read(p["goal"])
    return reader.signature,axioms,goal


def models(sig,max_size):
    """Concrete, total interpretations, independent of Skolem terms."""
    for n in range(1,max_size+1):
        fields = [(name,k,a,n**a) for name,(k,a) in sorted(sig.items())]
        if sum(t for _,_,_,t in fields)>128:
            break
        domains = [range(n if k=="function" else 2) for _,k,_,width in fields for _ in range(width)]
        for row in product(*domains):
            start,symbols = 0,{}
            for name,k,a,t in fields:
                symbols[name] = dict(kind=k,arity=a,table=list(row[start:start+t]))
                start += t
            yield dict(order=n,symbols=symbols)


def ground(p,depth,fuel):
    sig,axioms,goal = parse(p)
    symbols = {f:a for f,(k,a) in sig.items() if k=="function"}
    blocks = []
    for formula,neg in [(f,False) for f in axioms]+[(goal,True)]:
        prefix,body = prenex(formula,neg)
        universals,witnesses = [],{}
        for universal,x in prefix:
            if universal:
                universals.append(x)
            else:
                name = "$"+str(x)
                symbols[name] = len(universals)
                witnesses[x] = (name,tuple(universals))
        blocks.append((universals,witnesses,body))

    terms,atoms,rows,seen = {},{},[],set()
    def term(f,args):
        key = (f,args)
        if key not in terms:
            need(len(terms)<96,"ground term limit")
            terms[key] = len(terms)
        return terms[key]
    def atom(f,args):
        if f=="=":
            args = tuple(sorted(args))
        return atoms.setdefault((f,args),len(atoms)+1)
    def emit(lits):
        row = frozenset(lits)
        if row not in seen and not any(-i in row for i in row):
            need(len(rows)<50000 and len(row)<=128,"ground clause limit")
            fuel.take()
            rows.append(tuple(sorted(row,key=abs)))
            seen.add(row)

    for name,k in symbols.items():
        if k==0:
            term(name,())
    if not terms:
        term("$unit",())
    for _ in range(depth):
        domain = range(len(terms))
        for name,k in symbols.items():
            for args in product(domain,repeat=k):
                fuel.take()
                term(name,args)
    domain = range(len(terms))
    for universals,witnesses,body in blocks:
        for values in product(domain,repeat=len(universals)):
            fuel.take()
            env = dict(zip(universals,values))
            for x,(f,xs) in witnesses.items():
                env[x] = term(f,tuple(env[y] for y in xs))

            def value(t):
                return env[t] if type(t) is int else term(t[0],tuple(value(s) for s in t[1]))

            def cnf(t):
                if t[0]=="lit":
                    _,sign,f,args = t
                    return [(atom(f,tuple(value(s) for s in args))*(1 if sign else -1),)]
                a,b = cnf(t[1]),cnf(t[2])
                if t[0]=="&":
                    return a+b
                need(len(a)*len(b)<=512,"CNF distribution limit")
                return [x+y for x in a for y in b]
            for row in cnf(body):
                emit(row)

    # Congruence is imposed only on occurring ground terms and predicates.
    if any(f=="=" for f,_ in atoms):
        need(len(terms)<=36,"equality closure limit")
        def eq(i,j):
            return atom("=",(i,j))
        for i in range(len(terms)):
            emit([eq(i,i)])
        for i,j,k in combinations(range(len(terms)),3):
            x,y,z = eq(i,j),eq(j,k),eq(i,k)
            emit([-x,-y,z])
            emit([-x,y,-z])
            emit([x,-y,-z])
        for table,predicate in ((terms,False),(atoms,True)):
            items = [(f,xs,v) for (f,xs),v in table.items() if f!="="]
            for (f,xs,v),(g,ys,w) in combinations(items,2):
                fuel.take()
                if f==g:
                    guards = [-eq(x,y) for x,y in zip(xs,ys) if x!=y]
                    if predicate:
                        emit(guards+[-v,w])
                        emit(guards+[v,-w])
                    else:
                        emit(guards+[eq(v,w)])
    return rows,len(atoms)


class Binary:
    @staticmethod
    def orbit(v,facts,decisions):
        return None

    @staticmethod
    def branches(token,facts,decisions):
        return [(-token,),(token,)]


def discover(problem, *, budget):
    fuel = Fuel(budget)
    try:
        sig,axioms,goal = parse(problem)
        witness = None
        for i,m in enumerate(models(sig,2)):
            if i>=256 or (witness is not None and fuel.used>budget//6):
                break
            if all(holds(f,m,fuel) for f in axioms):
                if not holds(goal,m,fuel):
                    return dict(work=fuel.used,certificate=dict(contract=digest(problem),countermodel=m))
                if witness is None:
                    witness = m
        if witness is None:
            raise Limit("no small consistency witness")
        for depth in range(problem.get("max_depth",3)+1):
            rows,_ = ground(problem,depth,fuel)
            model,trace,used = search(rows,budget-fuel.used,Binary)
            fuel.take(used)
            if trace is None:
                break
            if model is None:
                if all(i>=0 for i in trace):
                    _,live = dependencies(rows,trace)
                    trace = [trace[i] for i in sorted(live)]
                return dict(work=fuel.used,certificate=dict(contract=digest(problem),
                            consistency=witness,depth=depth,trace=trace))
        raise Limit("no refutation at the explored ground depths")
    except (ValueError,TypeError,KeyError,RecursionError) as exc:
        return dict(work=fuel.used,certificate=None,reason=str(exc)[:160])


def verify_leaf(p,c):
    try:
        sig,axioms,goal = parse(p)
        need(type(c) is dict and c.get("contract")==digest(p))
        fuel = Fuel(2000000)
        if set(c)=={"contract","countermodel"}:
            m = c["countermodel"]
            structure(m,sig)
            need(all(holds(f,m,fuel) for f in axioms) and not holds(goal,m,fuel))
            return dict(accepted=True,polarity="refutation",work=fuel.used,
                        scope="explicit finite countermodel of the original formulas")
        need(set(c)=={"contract","consistency","depth","trace"})
        m = c["consistency"]
        structure(m,sig)
        need(all(holds(f,m,fuel) for f in axioms))
        need(type(c["depth"]) is int and 0<=c["depth"]<=p.get("max_depth",3))
        rows,n = ground(p,c["depth"],fuel)
        trace = c["trace"]
        need(type(trace) is list and 0<len(trace)<=30000)
        pos = 0
        def replay(facts,depth):
            nonlocal pos
            need(depth<=100)
            while pos<len(trace):
                k = trace[pos]
                pos += 1
                need(type(k) is int and -n<=k<len(rows))
                if k<0:
                    need(k not in facts and -k not in facts)
                    replay(facts|{k},depth+1)
                    replay(facts|{-k},depth+1)
                    return
                left = [x for x in rows[k] if -x not in facts]
                if not left:
                    return
                need(len(left)==1 and left[0] not in facts)
                facts.add(left[0])
            raise ValueError("missing contradiction")
        replay(set(),0)
        need(pos==len(trace))
        return dict(accepted=True,polarity="proof",work=fuel.used+pos,
                    scope="all nonempty first-order structures satisfying the stated axioms")
    except (ValueError,KeyError,TypeError,IndexError,RecursionError):
        return dict(accepted=False)


def verify(p,c):
    """Check a sequence of cuts using explicitly selected earlier premises."""
    if type(c) is not dict or "steps" not in c:
        return verify_leaf(p,c)
    try:
        need(set(c)=={"contract","steps","consistency"} and c["contract"]==digest(p))
        sig,axioms,_ = parse(p)
        fuel = Fuel(2000000)
        structure(c["consistency"],sig)
        need(all(holds(f,c["consistency"],fuel) for f in axioms))
        steps = c["steps"]
        need(type(steps) is list and 1<=len(steps)<=24)
        known = p["axioms"][:]
        reader = Reader()
        reader.signature.update(sig)
        for step in steps:
            need(type(step) is dict and set(step)=={"inputs","claim","receipt"})
            ids = step["inputs"]
            need(type(ids) is list and all(type(i) is int and 0<=i<len(known) for i in ids))
            claim = step["claim"]
            reader.read(claim)
            need(reader.signature==sig,"cut introduces undeclared symbols")
            sub = dict(p,axioms=[known[i] for i in ids],goal=claim)
            r = verify_leaf(sub,step["receipt"])
            need(r.get("accepted") and r.get("polarity")=="proof")
            fuel.take(r["work"])
            known.append(claim)
        need(known[-1]==p["goal"])
        return dict(accepted=True,polarity="proof",work=fuel.used,lemmas=len(steps)-1,
                    scope="first-order consequence by replay of all cuts under original assumptions")
    except (ValueError,TypeError,IndexError,KeyError,RecursionError):
        return dict(accepted=False)
