"""Invent internal product coordinates and evaluate a quantified property by types."""
from itertools import combinations,product
from math import isqrt

from .representation import quotient, synthesize, check_witness, second_order
from .ir import digest
from . import masks, symmetry
from .logic import Fuel, Limit, Reader, atomic, holds, lookup, need, prenex, structure

KIND = "structure_sentence"


def parse(p):
    need(type(p) is dict and set(p)-{"selector"}=={"kind","structure","sentence"} and p["kind"]==KIND)
    if "selector" in p:
        need(type(p["selector"]) is list and 1<=len(p["selector"])<=64)
    reader = Reader()
    form = reader.read(p["sentence"])
    structure(p["structure"],reader.signature,extra=True)
    return p["structure"],form


def functions(m):
    return [(f,t) for f,t in sorted(m["symbols"].items()) if t["kind"]=="function"]


def translations(m,fuel):
    """Translations are unary contexts from fixing every slot except one."""
    n = m["order"]
    moves = set()
    for name,item in functions(m):
        arity = item["arity"]
        for slot in range(arity):
            for args in product(range(n),repeat=arity-1):
                fuel.take()
                moves.add(tuple(lookup(m,name,args[:slot]+(i,)+args[slot:]) for i in range(n)))
    return sorted(moves)


def partition(n,edges,moves,fuel):
    parent = list(range(n))
    def root(i):
        while parent[i]!=i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    queue = list(edges)
    for i,j in queue:
        a,b = root(i),root(j)
        if a==b:
            continue
        parent[b] = a
        fuel.take(1+len(moves))
        queue.extend((f[a],f[b]) for f in moves if f[a]!=f[b])
    labels = {}
    return tuple(labels.setdefault(root(i),len(labels)) for i in range(n))


def project(m,coordinates,fuel):
    """Rebuild both quotient tables and check all original tuples."""
    n = m["order"]
    need(type(coordinates) is list and len(coordinates)==2)
    for col in coordinates:
        need(type(col) is list and len(col)==n and all(type(x) is int and 0<=x<n for x in col))
    sizes = [len(set(c)) for c in coordinates]
    need(min(sizes)>1 and sizes[0]*sizes[1]==n and len(set(zip(*coordinates)))==n)
    need(all(set(c)==set(range(k)) for c,k in zip(coordinates,sizes)))
    factors = [dict(order=k,symbols={}) for k in sizes]
    for name,item in m["symbols"].items():
        arity,kind = item["arity"],item["kind"]
        for factor,col in zip(factors,coordinates):
            fields = [-1]*(factor["order"]**arity)
            for args,value in zip(product(range(n),repeat=arity),item["table"]):
                fuel.take()
                idx = 0
                for x in args:
                    idx = idx*factor["order"]+col[x]
                if kind=="function":
                    need(fields[idx] in (-1,col[value]),"coordinate not a congruence")
                    fields[idx] = col[value]
                else:
                    fields[idx] = max(fields[idx],value)
            factor["symbols"][name] = dict(kind=kind,arity=arity,table=fields)
        if kind=="predicate":
            for args,value in zip(product(range(n),repeat=arity),item["table"]):
                fuel.take()
                need(value==int(all(lookup(f,name,[c[x] for x in args])
                                    for f,c in zip(factors,coordinates))),"relation does not factor")
    return factors


def split(m,fuel):
    n = m["order"]
    if not any(n%k==0 for k in range(2,isqrt(n)+1)):
        return None
    moves = translations(m,fuel)
    pool,seen,partials = [],set(),[]
    def add(col):
        if col in seen or len(pool)>=128:
            return None
        seen.add(col)
        size = len(set(col))
        if size in (1,n):
            return None
        # A partial kernel with unequal class sizes can become uniform after
        # joining it with another congruence. Do not discard it prematurely.
        if len(partials)<96:
            partials.append(col)
        if n%size or any(col.count(t)*size!=n for t in set(col)):
            return None
        for other in pool:
            fuel.take()
            if len(set(other))*size!=n or len(set(zip(col,other)))!=n:
                continue
            coords = [list(other),list(col)]
            try:
                return coords,project(m,coords,fuel)
            except Limit:
                raise
            except ValueError:
                continue
        pool.append(col)
        return None

    def join(a,b):
        # The transitive closure of the union of two congruences is a congruence.
        edges = [(i,c.index(x)) for c in (a,b) for i,x in enumerate(c)]
        return partition(n,edges,[],fuel)

    pending = 0
    for i,j in combinations(range(n),2):
        if len(pool)>=128:
            break
        found = add(partition(n,[(i,j)],moves,fuel))
        if found:
            return found
        # Once a quotient is known, look for a complementary projection
        # among nonuniform joins, rejecting pairs that already lose a point.
        while pool and pending<len(partials):
            a = partials[pending]
            for b in partials[:pending]:
                fuel.take()
                if not any(len(set(zip(a,q)))==n and len(set(zip(b,q)))==n for q in pool):
                    continue
                found = add(join(a,b))
                if found:
                    return found
            pending += 1
    for i,a in enumerate(partials):
        for b in partials[:i]:
            fuel.take()
            found = add(join(a,b))
            if found:
                return found
    return None


def by_types(form,factors,fuel):
    """Finite Feferman–Vaught evaluation. Atoms intersect before any negation."""
    prefix,body = prenex(form)
    atoms = {}
    def index(t):
        if t[0]=="lit":
            atoms.setdefault(t[2:],len(atoms))
        else:
            index(t[1])
            index(t[2])
    index(body)
    def evaluate(t,mask):
        if t[0]=="lit":
            return bool(mask & (1<<atoms[t[2:]]))==t[1]
        left = evaluate(t[1],mask)
        return (left and evaluate(t[2],mask)) if t[0]=="&" else (left or evaluate(t[2],mask))
    def types(m):
        env = {}
        levels = [{} for _ in prefix]
        def classify(i):
            if i==len(prefix):
                fuel.take(len(atoms))
                return sum(1<<j for (name,args),j in atoms.items() if atomic(name,args,m,env))
            ids = set()
            for x in range(m["order"]):
                env[prefix[i][1]] = x
                ids.add(classify(i+1))
            key = tuple(sorted(ids))
            return levels[i].setdefault(key,len(levels[i]))
        top = classify(0)
        return top,[list(level) for level in levels]
    (a,A),(b,B) = map(types,factors)
    memo = {}
    def combine(i,left,right):
        k = i,left,right
        if k not in memo:
            fuel.take()
            if i==len(prefix):
                value = evaluate(body,left & right)
            else:
                quantifier = all if prefix[i][0] else any
                value = quantifier(combine(i+1,x,y) for x in A[i][left] for y in B[i][right])
            memo[k] = value
        return memo[k]
    return combine(0,a,b),len(memo)


def discover(problem, *, budget):
    fuel = Fuel(budget)
    try:
        if "prefix" in problem:
            truth = second_order(problem,fuel)
            return dict(work=fuel.used,certificate=dict(contract=digest(problem),truth=truth))
        if "synthesize" in problem:
            need(set(problem)=={"kind","synthesize","structure","sentence"} and problem["kind"]==KIND)
            witness = synthesize(problem,fuel)
            return dict(work=fuel.used,certificate=dict(contract=digest(problem),witness=witness,truth=True))
        m,form = parse(problem)
        packed = masks.plan(form) if "selector" not in problem and m["order"] >= 12 else None
        if packed:
            probe = Fuel(min(128,budget//20))
            try:
                truth = holds(form,m,probe)
            except Limit:
                fuel.take(probe.used)
            else:
                fuel.take(probe.used)
                return dict(work=fuel.used,certificate=dict(contract=digest(problem),
                            coordinates=None,selector=None,truth=truth))
            if "=" in problem["sentence"] or not masks.repeated_rows(m,problem["sentence"],fuel):
                truth = masks.evaluate(m,packed,fuel)
                return dict(work=fuel.used,certificate=dict(contract=digest(problem),method="masks",truth=truth))
        if "=" not in problem["sentence"] and "selector" not in problem:
            attempt = Fuel(budget//4)
            try:
                labels, reduced = quotient(m,problem["sentence"],attempt)
            except ValueError:
                fuel.take(attempt.used)
            else:
                fuel.take(attempt.used)
                truth = holds(form,reduced,fuel)
                return dict(work=fuel.used,certificate=dict(contract=digest(problem),classes=labels,truth=truth))
        if packed:
            truth = masks.evaluate(m,packed,fuel)
            return dict(work=fuel.used,certificate=dict(contract=digest(problem),method="masks",truth=truth))
        if ("selector" not in problem and form[0] in ("forall","exists")
                and form[2][0] in ("forall","exists") and m["order"]>=6):
            names = symmetry.vocabulary(problem["sentence"])
            if ("function",1) in names.values():
                # Resolve cheap cases before spending work on symmetry discovery.
                probe = Fuel(min(64,budget//20))
                try:
                    truth = holds(form,m,probe)
                except Limit:
                    fuel.take(probe.used)
                else:
                    fuel.take(probe.used)
                    return dict(work=fuel.used,certificate=dict(contract=digest(problem),
                                coordinates=None,selector=None,truth=truth))
                attempt = Fuel(min(50000,(budget-fuel.used)//8))
                try:
                    perm = symmetry.invent(m,names,attempt)
                except Limit:
                    perm = None
                fuel.take(attempt.used)
                if perm:
                    truth = symmetry.evaluate(m,form,perm,fuel)
                    return dict(work=fuel.used,certificate=dict(contract=digest(problem),automorphism=perm,truth=truth))
        branch = Fuel(min(budget//2,300000))
        try:
            found = rebind(problem["selector"],m,branch) if "selector" in problem else split(m,branch)
        except Limit:
            if "selector" in problem:
                raise
            found = None
        fuel.take(branch.used)
        if found:
            coords,factors = found
            truth,states = by_types(form,factors,fuel)
        else:
            coords = None
            truth = holds(form,m,fuel)
        code = None
        if found:
            extra = Fuel(min(30000,budget-fuel.used))
            try:
                code = problem["selector"] if "selector" in problem else selector_search(m,factors,extra)
            except Limit:
                pass
            fuel.take(extra.used)
        return dict(work=fuel.used,type_pairs=states if found else None,certificate=dict(contract=digest(problem),coordinates=coords,
                                                   selector=code,truth=truth))
    except (ValueError,KeyError,TypeError,RecursionError) as exc:
        return dict(work=fuel.used,certificate=None,reason=str(exc)[:150])


def verify(p,c):
    try:
        fuel = Fuel(2000000)
        need(type(c) is dict and c["contract"]==digest(p))
        if "prefix" in p:
            need(set(c)=={"contract","truth"})
            truth = second_order(p,fuel)
            need(c["truth"] is truth)
            return dict(accepted=True,polarity="proof" if truth else "refutation",work=fuel.used,scope="finite second order")
        if "synthesize" in p:
            need(set(p)=={"kind","synthesize","structure","sentence"} and p["kind"]==KIND)
            need(set(c)=={"contract","witness","truth"} and c["truth"] is True)
            check_witness(p,c["witness"],fuel)
            return dict(accepted=True,polarity="proof",work=fuel.used,scope="finite expansion")
        m,form = parse(p)
        if "method" in c:
            need(set(c)=={"contract","method","truth"} and c["method"]=="masks" and "selector" not in p)
            truth = masks.evaluate(m,masks.plan(form),fuel,replay=True)
            need(c["truth"] is truth)
            return dict(accepted=True,polarity="proof" if truth else "refutation",work=fuel.used,scope="finite relation masks")
        if "automorphism" in c:
            need(set(c)=={"contract","automorphism","truth"} and "selector" not in p)
            symmetry.validate(m,symmetry.vocabulary(p["sentence"]),c["automorphism"],fuel)
            truth = symmetry.evaluate(m,form,c["automorphism"],fuel)
            need(c["truth"] is truth)
            return dict(accepted=True,polarity="proof" if truth else "refutation",work=fuel.used,scope="finite orbits")
        if "classes" in c:
            need(set(c)=={"contract","classes","truth"} and "selector" not in p and c["classes"] is not None)
            _, reduced = quotient(m,p["sentence"],fuel,c["classes"])
            truth = holds(form,reduced,fuel)
            need(c["truth"] is truth)
            return dict(accepted=True,polarity="proof" if truth else "refutation",work=fuel.used,scope="finite quotient")
        need(type(c) is dict and set(c)=={"contract","coordinates","truth","selector"} and c["contract"]==digest(p))
        if "selector" in p:
            need(c["coordinates"] is not None and c["selector"]==p["selector"])
        fuel = Fuel(2000000)
        extra = {}
        if c["coordinates"] is None:
            need(c["selector"] is None)
            truth = holds(form,m,fuel)
        else:
            factors = project(m,c["coordinates"],fuel)
            if c["selector"] is not None:
                check_selector(c["selector"],factors,fuel)
            truth = replay_rectangles(form,factors,fuel)
            extra = dict(factor_orders=[f["order"] for f in factors],method="rectangles")
        need(type(c["truth"]) is bool and c["truth"]==truth)
        return dict(accepted=True,polarity="proof" if truth else "refutation",work=fuel.used,
                    scope="sentence in the supplied finite structure only",**extra)
    except (ValueError,KeyError,TypeError,RecursionError):
        return dict(accepted=False)


def selector_search(m,factors,fuel):
    """Learn a binary term selecting the first input on A, the second on B.

    A disagreement with a candidate term becomes a new test context. Terms
    indistinguishable on the accumulated contexts share a column.
    """
    primitives = [(name,t["arity"]) for name,t in functions(m) if t["arity"]<=3]
    tests = [(i,0,1) for i in range(2)]
    for _ in range(16):
        target = tuple((x,y)[i] for i,x,y in tests)
        nodes,columns,known = [],[],{}
        def insert(code,column):
            if column not in known:
                known[column] = len(nodes)
                columns.append(column)
                nodes.append(code)
        insert(["x"],tuple(x for _,x,y in tests))
        insert(["y"],tuple(y for _,x,y in tests))
        start = 0
        while target not in known:
            stop = len(nodes)
            if stop==start or stop>=256:
                return None
            for name,k in primitives:
                for parents in product(range(stop),repeat=k):
                    if start and all(j<start for j in parents):
                        continue
                    fuel.take()
                    column = tuple(lookup(factors[i],name,[columns[j][t] for j in parents])
                                   for t,(i,x,y) in enumerate(tests))
                    insert([name,*parents],column)
                    if target in known or len(nodes)>=256:
                        break
                if target in known or len(nodes)>=256:
                    break
            start = stop
        if target not in known:
            return None
        live = {known[target]}
        for i in reversed(range(len(nodes))):
            if i in live:
                live.update(nodes[i][1:])
        renumber = {i:j for j,i in enumerate(sorted(live))}
        code = [[nodes[i][0],*(renumber[j] for j in nodes[i][1:])] for i in sorted(live)]
        if len(code)>64:
            return None
        bad = next(((i,x,y) for i,f in enumerate(factors) for x,y in product(range(f["order"]),repeat=2)
                    if run_term(code,f,x,y,fuel)!=(x,y)[i]),None)
        if bad is None:
            return code
        tests.append(bad)
    return None


def run_term(code,m,x,y,fuel):
    need(type(code) is list and 1<=len(code)<=64)
    values = []
    for node in code:
        fuel.take()
        need(type(node) is list and node and type(node[0]) is str)
        if node==["x"] or node==["y"]:
            values.append(x if node==["x"] else y)
        else:
            f = m["symbols"][node[0]]
            need(f["kind"]=="function" and len(node)==1+f["arity"])
            need(all(type(i) is int and 0<=i<len(values) for i in node[1:]))
            values.append(lookup(m,node[0],[values[i] for i in node[1:]]))
    return values[-1]


def check_selector(code,factors,fuel):
    for i,f in enumerate(factors):
        for x,y in product(range(f["order"]),repeat=2):
            need(run_term(code,f,x,y,fuel)==(x,y)[i],"term fails selector law")


def rebind(code,m,fuel):
    n = m["order"]
    cols = []
    for i in range(2):
        names = {}
        col = []
        for x in range(n):
            v = run_term(code,m,x,0,fuel) if i==0 else run_term(code,m,0,x,fuel)
            col.append(names.setdefault(v,len(names)))
        cols.append(col)
    factors = project(m,cols,fuel)
    check_selector(code,factors,fuel)
    return cols,factors


def replay_rectangles(form,factors,fuel):
    """Check product satisfaction on the original AST, without prenex conversion.

    Represent the satisfying environments of a subformula as a union of A×B
    rectangles. Projecting either side forgets the final quantified variable.
    """
    sizes = [f["order"] for f in factors]

    def clean(pairs):
        groups = {}
        for a,b in pairs:
            if a and b:
                groups[a] = groups.get(a,0) | b
        merged = {}
        for a,b in groups.items():
            merged[b] = merged.get(b,0) | a
        if len(merged)>128:
            raise Limit("rectangle width")
        return [(a,b) for b,a in merged.items()]

    def negate(rects,full):
        out = [full]
        for x,y in rects:
            fuel.take(len(out))
            out = clean(pair for a,b in out for pair in ((a & ~x,b),(a & x,b & ~y)))
        return out

    def widths(ids):
        lengths = [n**len(ids) for n in sizes]
        if max(lengths)>1000000:
            raise Limit("rectangle table cap")
        return lengths

    def compute(t,ids):
        lengths = widths(ids)
        full = tuple((1<<n)-1 for n in lengths)
        if t[0]=="atom":
            pair = []
            for n,m,length in zip(sizes,factors,lengths):
                fuel.take(length)
                bits = bytearray((length+7)//8)
                for j,xs in enumerate(product(range(n),repeat=len(ids))):
                    if atomic(t[1],t[2],m,dict(zip(ids,xs))):
                        bits[j//8] |= 1<<(j%8)
                pair.append(int.from_bytes(bits,"little"))
            return clean([pair])
        if t[0] in ("forall","exists"):
            subids = ids+(t[1],)
            out = compute(t[2],subids)
            if t[0]=="forall":
                out = negate(out,tuple((1<<n)-1 for n in widths(subids)))
            def project_bits(mask,n,length):
                fuel.take(length)
                if not mask:
                    return 0
                # One factor tuple per bit. Any set bit in a fiber gives a witness.
                data = mask.to_bytes((n*length+7)//8,"little")
                result = bytearray((length+7)//8)
                for j in range(length):
                    start,shift = divmod(j*n,8)
                    block = int.from_bytes(data[start:start+(n+shift+7)//8],"little")
                    if (block>>shift) & ((1<<n)-1):
                        result[j//8] |= 1<<(j%8)
                return int.from_bytes(result,"little")
            projected = clean(tuple(project_bits(value,n,length)
                                    for value,n,length in zip(pair,sizes,lengths)) for pair in out)
            return negate(projected,full) if t[0]=="forall" else projected
        left = compute(t[1],ids)
        if t[0]=="!":
            return negate(left,full)
        right = compute(t[2],ids)
        if t[0]=="&":
            fuel.take(len(left)*len(right))
            return clean((a & x,b & y) for a,b in left for x,y in right)
        return clean((negate(left,full) if t[0]=="->" else left)+right)
    return bool(compute(form,()))
