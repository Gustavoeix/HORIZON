"""Universal relational consequence with equality, proof traces and finite witnesses.

A counterexample to a universal clause in a purely relational signature
restricts to the induced substructure on the witnesses. Witnesses may coincide.
The search proposes a trace. Replay checks each unit and both sides of each
split, or evaluates a concrete structure directly on the original formulas.
"""
from collections import defaultdict
from itertools import product
import re

from .ir import digest

KIND = "relational_consequence"
NAME = r"[A-Za-z][A-Za-z0-9_]{0,31}"
ATOM = re.compile(rf"(!?)({NAME})\(({NAME}(?:,{NAME}){{0,3}})\)")
MAX_TRACE = 30000


class Limit(ValueError):
    pass


def require(test, msg="invalid relational packet"):
    if not test:
        raise ValueError(msg)


def clause(text, signature):
    require(type(text) is str and 0 < len(text) <= 4096)
    fields = text.split("->")
    require(len(fields) == 2, "use antecedent -> conclusion")
    literals = []
    for side, sep, sign in zip(fields, ("&","|"), (-1,1)):
        if not side.strip():
            continue
        for token in side.split(sep):
            match = ATOM.fullmatch(token.strip())
            require(match, "use P(x,y) or !P(x,y)")
            neg, name, args = match.groups()
            args = tuple(args.split(","))
            require(signature.setdefault(name,len(args)) == len(args), "arity mismatch")
            literals.append((-sign if neg else sign,name,args))
    require(1 <= len(literals) <= 96, "clause size")
    return literals


def variables(rule):
    return tuple(dict.fromkeys(x for _,_,args in rule for x in args))


def parse(p):
    require(type(p) is dict and set(p)=={"kind","axioms","goal"} and p["kind"]==KIND)
    require(type(p["axioms"]) is list and len(p["axioms"])<=64)
    sig = {"eq":2}
    axioms = [clause(t,sig) for t in p["axioms"]]
    goal = clause(p["goal"],sig)
    names = variables(goal)
    n = len(names)
    require(n<=12 and len(sig)<=40, "signature or witness limit")
    size = sum(n**len(variables(r))*len(r) for r in axioms)
    size += sum(k*n**(k+1) for k in sig.values())
    require(size<=400000, "grounding limit")
    return sig,axioms,goal,names


def ground(p):
    sig,axioms,goal,names = parse(p)
    universe = range(len(names))
    table, rows, seen, sources = {}, [], set(), []

    def atom(name,args):
        if name=="eq":
            args = tuple(sorted(args))
        return table.setdefault((name,args),len(table)+1)

    def emit(items,origin):
        row = frozenset(items)
        if row not in seen and not any(-v in row for v in row):
            seen.add(row)
            rows.append(tuple(sorted(row,key=abs)))
            sources.append(origin)

    assignment = dict(zip(names,universe))
    for i,(s,f,args) in enumerate(goal):
        emit([-s*atom(f,tuple(assignment[x] for x in args))], ("goal",i))
    for i in universe:
        emit([atom("eq",(i,i))],("equality",0))
    for i,j,k in product(universe,repeat=3):
        emit([-atom("eq",(i,j)),-atom("eq",(j,k)),atom("eq",(i,k))],("equality",0))
    for i,r in enumerate(axioms):
        xs = variables(r)
        for values in product(universe,repeat=len(xs)):
            env = dict(zip(xs,values))
            emit([s*atom(f,tuple(env[x] for x in args)) for s,f,args in r],("axiom",i))
    # Every predicate respects the witness equivalence relation in each slot.
    for f,k in sig.items():
        if f=="eq":
            continue
        for args in product(universe,repeat=k):
            for pos,old in enumerate(args):
                for new in universe:
                    if old!=new:
                        other = args[:pos]+(new,)+args[pos+1:]
                        emit([-atom("eq",(old,new)),-atom(f,args),atom(f,other)],("equality",0))
    return rows,table,sources,names


class Symmetry:
    """Permutations of witness labels fixing the negated goal and prior choices."""
    def __init__(self,table,assumptions):
        self.table = table
        self.atoms = {v:k for k,v in table.items()}
        self.assumptions = frozenset(assumptions)
        self.n = max(max(t) for _,t in table)+1
        self.maps = {}

    def swap(self,lit,i,j):
        key = (lit,i,j)
        if key not in self.maps:
            name,args = self.atoms[abs(lit)]
            xs = tuple(i if x==j else j if x==i else x for x in args)
            if name=="eq":
                xs = tuple(sorted(xs))
            self.maps[key] = (1 if lit>0 else -1)*self.table[name,xs]
        return self.maps[key]

    def valid(self,i,j,decisions):
        return all(self.swap(v,i,j) in self.assumptions for v in self.assumptions) and all(
            self.swap(v,i,j) in decisions for v in decisions)

    def orbit(self,v,facts,decisions):
        _,args = self.atoms[v]
        best = None
        for i in dict.fromkeys(args):
            swap = [i]
            for j in range(self.n):
                if j in args:
                    continue
                t = self.swap(v,i,j)
                if t not in facts and -t not in facts and self.valid(i,j,decisions):
                    swap.append(j)
            if len(swap)>1 and (not best or len(swap)>len(best)-1):
                best = [v]+swap
        return best

    def branches(self,token,facts,decisions):
        if type(token) is int:
            require(-len(self.table)<=token<0 and token not in facts and -token not in facts)
            return [(-token,),(token,)]
        require(type(token) is list and 3<=len(token)<=self.n+1 and all(type(x) is int for x in token))
        v,i,*others = token
        require(v in self.atoms and i in self.atoms[v][1] and len(set(token[1:]))==len(token)-1)
        orbit = [v]
        for j in others:
            require(0<=j<self.n and j not in self.atoms[v][1] and self.valid(i,j,decisions))
            orbit.append(self.swap(v,i,j))
        require(all(t not in facts and -t not in facts for t in orbit))
        # Star transpositions generate every permutation. Only the count of
        # positive entries matters for satisfiability under these assumptions.
        return [tuple(orbit[:k]+[-v for v in orbit[k:]]) for k in range(len(orbit)+1)]


def symmetry(rows,table,sources):
    return Symmetry(table,[r[0] for r,s in zip(rows,sources) if s[0]=="goal"])


def search(rows,budget,group):
    uses = defaultdict(list)
    initial = []
    for i,row in enumerate(rows):
        if len(row)<=1:
            initial.append(i)
        for t in row:
            uses[t].append(i)
    trace = []
    spent = 0

    def tick():
        nonlocal spent
        if spent>=budget or len(trace)>=MAX_TRACE:
            raise Limit("clause inspection or proof length limit")
        spent += 1

    def visit(facts,queue,depth,decisions):
        if depth>100:
            raise Limit("branch depth")
        for i in queue:
            tick()
            row = rows[i]
            if any(v in facts for v in row):
                continue
            free = [v for v in row if -v not in facts]
            if len(free)>1:
                continue
            trace.append(i)
            if not free:
                return None
            v = free[0]
            facts.add(v)
            queue.extend(uses[-v])
        best = None
        for row in rows:
            tick()
            if any(v in facts for v in row):
                continue
            free = [v for v in row if -v not in facts]
            if best is None or len(free)<len(best):
                best = free
                if len(best)<=2:
                    break
        if best is None:
            return facts
        v = max(best,key=lambda x:len(uses[-x])+len(uses[x]))
        choice = group.orbit(abs(v),facts,decisions) or -abs(v)
        trace.append(choice)
        for branch in group.branches(choice,facts,decisions):
            pending = [i for t in branch for i in uses[-t]]
            model = visit(facts.union(branch),pending,depth+1,decisions.union(branch))
            if model is not None:
                return model
        return None

    try:
        model = visit(set(),initial,0,set())
        return model,trace,spent
    except Limit as exc:
        return None,None,spent


def quotient(facts,table,names):
    reps = [next(j for j in range(i+1) if table["eq",(j,i)] in facts) for i in range(len(names))]
    labels = {t:k for k,t in enumerate(sorted(set(reps)))}
    values = [labels[t] for t in reps]
    atoms = {(f,tuple(values[i] for i in args)) for (f,args),v in table.items()
             if f!="eq" and v in facts}
    return dict(values=values, true=[[f,*args] for f,args in sorted(atoms)])


def dependencies(rows,trace):
    """Compute the actual support of an unbranched unit contradiction."""
    known,steps = {},[]
    for idx in trace:
        row = rows[idx]
        links = [known[-v] for v in row if -v in known]
        conclusion = next((v for v in row if -v not in known),None)
        if conclusion is not None:
            known[conclusion] = len(steps)
        steps.append((idx,links,conclusion))
    live = {len(steps)-1}
    for i in reversed(range(len(steps))):
        if i in live:
            live.update(steps[i][1])
    return steps,live


def explain(problem,receipt):
    """Render only replayed non-branching deductions in original witness names."""
    trace = receipt.get("trace")
    if not trace or len(trace)>256 or any(type(t) is not int or t<0 for t in trace):
        return None
    require(verify_leaf(problem,receipt).get("polarity")=="proof")
    rows,table,sources,names = ground(problem)
    labels = {v:f+"("+",".join(names[i] for i in args)+")" for (f,args),v in table.items()}
    def literal(v):
        return ("!" if v<0 else "")+labels[abs(v)]
    steps,_ = dependencies(rows,trace)
    return [dict(source=list(sources[idx]),clause=[literal(v) for v in rows[idx]],
                 uses=links,concludes=literal(t) if t else "contradiction") for idx,links,t in steps]


def discover(problem, *, budget):
    try:
        rows,table,sources,names = ground(problem)
        if len(rows)>budget:
            return dict(work=budget,certificate=None,reason="ground clause budget")
        model,trace,work = search(rows,budget-len(rows),symmetry(rows,table,sources))
        if trace is None:
            return dict(work=work+len(rows),certificate=None,reason="bounded search exhausted")
        work += len(rows)
        if model is not None:
            c = {"model":quotient(model,table,names)}
        else:
            # A nonempty universal theory must have a one-element submodel.
            r,t,s,x = ground(problem | {"goal":"eq(x,x) ->"})
            if work+len(r)>budget:
                return dict(work=work,certificate=None,reason="consistency budget")
            witness,_,extra = search(r,budget-work-len(r),symmetry(r,t,s))
            work += len(r)+extra
            if witness is None:
                return dict(work=work,certificate=None,reason="no consistency witness within budget")
            if all(type(v) is int and v>=0 for v in trace):
                _,live = dependencies(rows,trace)
                trace = [trace[i] for i in sorted(live)]
            c = {"trace":trace, "consistency":quotient(witness,t,x)}
        return dict(work=work,certificate=dict(c,contract=digest(problem)))
    except (ValueError,KeyError,TypeError) as exc:
        return dict(work=0,certificate=None,reason=str(exc))


def check_model(p,m):
    sig,axioms,goal,names = parse(p)
    require(type(m) is dict and set(m)=={"values","true"})
    vals,atoms = m["values"],m["true"]
    require(type(vals) is list and len(vals)==len(names) and all(type(v) is int and 0<=v<len(vals) for v in vals))
    domain = set(vals)
    require(type(atoms) is list and len(atoms)<=20000)
    truth = set()
    for a in atoms:
        require(type(a) is list and a and type(a[0]) is str and a[0]!="eq"
                and sig.get(a[0])==len(a)-1 and all(type(t) is int and t in domain for t in a[1:]))
        truth.add(tuple(a))

    def holds(rule,env):
        for sign,f,args in rule:
            xs = tuple(env[x] for x in args)
            value = xs[0]==xs[1] if f=="eq" else (f,*xs) in truth
            if value == (sign>0):
                return True
        return False

    work = 1
    for rule in axioms:
        xs = variables(rule)
        for v in product(domain,repeat=len(xs)):
            require(holds(rule,dict(zip(xs,v))),"model violates an axiom")
            work += 1
    require(not holds(goal,dict(zip(names,vals))),"model satisfies goal")
    return dict(accepted=True,polarity="refutation",work=work,order=len(domain),
                scope="explicit countermodel of the declared universal implication")


def verify_leaf(problem,c):
    try:
        require(type(c) is dict and c.get("contract")==digest(problem))
        if set(c)=={"contract","model"}:
            return check_model(problem,c["model"])
        require(set(c)=={"contract","trace","consistency"})
        check_model(problem | {"goal":"eq(x,x) ->"}, c["consistency"])
        rows,table,sources,_ = ground(problem)
        trace = c["trace"]
        require(type(trace) is list and 0<len(trace)<=MAX_TRACE)
        pos = 0
        used = set()
        group = symmetry(rows,table,sources)
        def replay(facts,depth,decisions):
            nonlocal pos
            require(depth<=100)
            while pos<len(trace):
                i = trace[pos]
                pos += 1
                if type(i) is list or (type(i) is int and i<0):
                    for branch in group.branches(i,facts,decisions):
                        replay(facts.union(branch),depth+1,decisions.union(branch))
                    return
                require(type(i) is int and 0<=i<len(rows))
                used.add(sources[i])
                free = [t for t in rows[i] if -t not in facts]
                require(len(free)<=1,"non-unit inference")
                if not free:
                    return
                require(free[0] not in facts)
                facts.add(free[0])
            raise ValueError("unfinished branch")
        replay(set(),0,set())
        require(pos==len(trace),"trailing proof data")
        return dict(accepted=True,polarity="proof",work=len(trace),splits=sum(type(i) is list or i<0 for i in trace),
                    used_axioms=sorted(i for tag,i in used if tag=="axiom"),
                    scope="all nonempty structures satisfying the supplied universal axioms")
    except (ValueError,KeyError,TypeError,IndexError,RecursionError) as exc:
        return dict(accepted=False,reason=str(exc)[:150])


def verify(problem,c):
    """A derived lemma is available only after replay in the preceding context."""
    if type(c) is not dict or "chain" not in c:
        return verify_leaf(problem,c)
    try:
        require(set(c)=={"contract","chain","last"} and c["contract"]==digest(problem))
        sig,_,_,_ = parse(problem)
        chain = c["chain"]
        require(type(chain) is list and 1<=len(chain)<=24)
        axioms = list(problem["axioms"])
        total = 0
        for item in chain:
            require(type(item) is list and len(item)==2)
            lemma,receipt = item
            clause(lemma,sig)
            q = dict(kind=KIND,axioms=axioms,goal=lemma)
            verdict = verify_leaf(q,receipt)
            require(verdict.get("polarity")=="proof","unproved intermediate lemma")
            total += verdict["work"]
            axioms.append(lemma)
        final = verify_leaf(problem | {"axioms":axioms},c["last"])
        require(final.get("polarity")=="proof","last inference failed")
        return dict(accepted=True,polarity="proof",work=total+final["work"],lemmas=len(chain),
                    scope="composed universal proof in the original signature and its consistent extensions")
    except (ValueError,KeyError,TypeError):
        return dict(accepted=False,reason="invalid proof chain")
