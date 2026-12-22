"""Exact term induction in previously undeclared finite many-sorted algebras.

The goal table is read only as a specification; it is never callable as an
instruction. Discovery quotients partial terms by extensional equality on
*all* assignments. Replay interprets serialized programs, not search states.
"""
from itertools import product
from math import prod

from .ir import digest

KIND = "finite_operator_synthesis"
TAG = "finite_term_operator.v1"
NEG = "finite_term_obstruction.v1"
MAX_WORK = 2_000_000
MAX_CLASSES = 4096
MAX_CELLS = 32768


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Meter:
    def __init__(self, limit):
        require(type(limit) is int and 0 <= limit <= MAX_WORK, "invalid work limit")
        self.limit, self.used = limit, 0

    def tick(self, n=1):
        require(n <= self.limit-self.used, "work limit; no claim")
        self.used += n


def name(x):
    return type(x) is str and 0 < len(x) <= 80


class Algebra:
    def __init__(self, p):
        require(type(p) is dict and set(p) == {"kind","sorts","operations","inputs","output","target"}
                and p["kind"] == KIND, "expected a closed finite_operator_synthesis specification")
        cs = p["sorts"]
        require(type(cs) is dict and 1 <= len(cs) <= 8, "need 1..8 finite sorts")
        self.carriers = {}
        for s,c in sorted(cs.items(), key=lambda it:str(it[0])):
            require(name(s) and type(c) is list and 1 <= len(c) <= 16 and all(name(x) for x in c)
                    and len(set(c)) == len(c), "invalid finite sort, duplicate or non-string label")
            self.carriers[s] = tuple(c)
        self.indices = {s:{a:i for i,a in enumerate(c)} for s,c in self.carriers.items()}

        def sig(t,k):
            require(type(t) is list and len(t) <= k and all(name(s) and s in cs for s in t),
                    "non-declared sort or arity limit")
            return tuple(t)

        def table(t,r,count):
            require(name(r) and r in cs and type(t) is list and len(t)==count
                    and all(name(v) and v in self.indices[r] for v in t), "non-total or ill-sorted table")
            return tuple(self.indices[r][v] for v in t)

        self.inputs = sig(p["inputs"],4)
        self.output = p["output"]
        self.ranges = lambda sorts: tuple(range(len(cs[s])) for s in sorts)
        size = prod(map(len,self.ranges(self.inputs)))
        require(size <= 256, "over 256 assignments")
        self.rows = tuple(product(*self.ranges(self.inputs)))
        self.target = table(p["target"],self.output,size)
        ops = p["operations"]
        require(type(ops) is dict and len(ops) <= 16 and all(name(k) for k in ops), "invalid operation signature")
        self.ops = {}
        for k,o in sorted(ops.items()):
            require(type(o) is dict and set(o)=={"inputs","output","table"}, "invalid operation")
            args = sig(o["inputs"],3)
            dims = tuple(map(len,self.ranges(args)))
            self.ops[k] = (args,o["output"],dims,table(o["table"],o["output"],prod(dims)))


def scalar(op, args):
    # Index the original table directly, independently of discovery's vector loops.
    index = 0
    for radix, x in zip(op[2],args):
        index = radix*index+x
    return op[3][index]


def lifted(op, vals, size):
    # Vectorized extensional candidate in a finite direct power.
    if not vals:
        return (op[3][0],)*size
    indices = vals[0]
    for radix, entries in zip(op[2][1:], vals[1:]):
        indices = tuple(i*radix+j for i,j in zip(indices,entries))
    return tuple(op[3][i] for i in indices)


def projection(a, i):
    return tuple(row[i] for row in a.rows)


def program_types(a, p):
    require(type(p) is dict and set(p)=={"nodes","root"}, "invalid program")
    nodes,root = p["nodes"],p["root"]
    require(type(nodes) is list and 1<=len(nodes)<=MAX_CLASSES and type(root) is int
            and root==len(nodes)-1, "invalid program root or excessive size")
    types, deps = [], set()
    for i,n in enumerate(nodes):
        require(type(n) is dict, "invalid instruction")
        if set(n)=={"var"}:
            v=n["var"]
            require(type(v) is int and 0<=v<len(a.inputs), "invalid variable")
            types.append(a.inputs[v])
        else:
            require(set(n)=={"op","args"} and name(n["op"]) and n["op"] in a.ops, "unknown primitive")
            arg = n["args"]
            require(type(arg) is list and len(arg)<=3 and all(type(j) is int and 0<=j<i for j in arg),
                    "bad dependency; programs must be acyclic")
            op = a.ops[n["op"]]
            require(tuple(types[j] for j in arg)==op[0], "wrong argument sorts")
            types.append(op[1])
            deps.update(arg)
    require(types[root]==a.output and len(deps)==len(nodes)-1, "wrong output sort or unreachable code")
    return nodes


def replay(a,p,meter):
    nodes = program_types(a,p)
    for ix,row in enumerate(a.rows):
        meter.tick(len(nodes))
        vals=[]
        for ins in nodes:
            if "var" in ins:
                vals.append(row[ins["var"]])
            else:
                vals.append(scalar(a.ops[ins["op"]],[vals[j] for j in ins["args"]]))
        if vals[-1]!=a.target[ix]:
            return {"inputs":[a.carriers[s][v] for s,v in zip(a.inputs,row)],
                    "actual":a.carriers[a.output][vals[-1]],"expected":a.carriers[a.output][a.target[ix]]}
    return None


def replay_closed(a, families, m):
    require(type(families) is dict and set(families)==set(a.carriers), "missing sorts in obstruction")
    sets={}
    classes=0
    for s,vs in families.items():
        require(type(vs) is list and len(vs)<=MAX_CLASSES, "invalid obstruction size")
        classes+=len(vs)
        require(classes<=MAX_CLASSES and classes*len(a.rows)<=MAX_CELLS, "obstruction cap")
        vectors=set()
        for v in vs:
            m.tick(len(a.rows))
            require(type(v) is list and len(v)==len(a.rows) and
                    all(type(j) is int and 0<=j<len(a.carriers[s]) for j in v), "invalid obstruction table")
            vectors.add(tuple(v))
        require(len(vectors)==len(vs), "repeated obstruction table")
        sets[s]=vectors
    for i,s in enumerate(a.inputs):
        require(projection(a,i) in sets[s],"obstruction omits a projection")
    require(a.target not in sets[a.output],"target is inside obstruction")
    for op in a.ops.values():
        for args in product(*(sorted(sets[s]) for s in op[0])):
            m.tick(len(a.rows))
            v=tuple(scalar(op,[arg[i] for arg in args]) for i in range(len(a.rows)))
            require(v in sets[op[1]], "obstruction not closed under every primitive")


def verify(problem,certificate,*,budget=MAX_WORK):
    meter=None
    try:
        meter=Meter(budget)
        a=Algebra(problem)
        c=certificate
        require(type(c) is dict and c.get("source")==digest(problem), "original contract binding mismatch")
        if c.get("kind")==TAG and set(c)=={"kind","source","program"}:
            bad=replay(a,c["program"],meter)
            if bad is not None:
                return {"accepted":False,"polarity":None,"reason":"operator disagrees with specification",
                        "counterexample":bad,"work":meter.used}
            polarity="proof"
        elif c.get("kind")==NEG and set(c)=={"kind","source","closed"}:
            replay_closed(a,c["closed"],meter)
            polarity="refutation"
        else:
            raise ValueError("invalid proof or obstruction envelope")
        return {"accepted":True,"polarity":polarity,"work":meter.used,"scope":"supplied finite algebra and term grammar"}
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        return {"accepted":False,"polarity":None,"reason":str(exc),"work":meter.used if meter else 0}


def apply_operator(problem,program,rename=None,*,budget=MAX_WORK):
    """Transfer a candidate definition by role; demand an independent *target* check."""
    try:
        require(rename is None or (type(rename) is dict and all(name(k) and name(v) for k,v in rename.items())),
                "invalid symbol rebind")
        require(type(program) is dict and set(program)=={"nodes","root"} and type(program["nodes"]) is list
                and len(program["nodes"])<=MAX_CLASSES, "invalid program")
        ns=[]
        for n in program["nodes"]:
            require(type(n) is dict and set(n) in ({"var"},{"op","args"}),"invalid instruction")
            ns.append(dict(n) if "var" in n else {"op":(rename or {}).get(n["op"],n["op"]),"args":n["args"]})
        c={"kind":TAG,"source":digest(problem),"program":{"nodes":ns,"root":program["root"]}}
        result=verify(problem,c,budget=budget)
        if result["accepted"]:
            result["certificate"]=c
        return result
    except (ValueError,TypeError,KeyError) as exc:
        return {"accepted":False,"polarity":None,"reason":str(exc),"work":0}


def discover(problem,budget=10000):
    m=None
    try:
        m=Meter(budget)
        a=Algebra(problem)
        key=digest(problem)
        size=len(a.rows)
        pools={s:[] for s in a.carriers}
        seen={}
        terms=[]
        vectors=[]
        def intern(s,v,t):
            k=(s,v)
            if k not in seen:
                require(len(terms)<MAX_CLASSES and (len(terms)+1)*size<=MAX_CELLS,"semantic state limit; no claim")
                i=len(terms)
                seen[k]=i
                pools[s].append(i)
                terms.append(t)
                vectors.append(v)
            return seen[k]
        def compact(root):
            live={root}
            for i in range(root,-1,-1):
                if i in live:
                    live.update(terms[i].get("args",[]))
            order=sorted(live)
            ids={j:i for i,j in enumerate(order)}
            ns=[{"var":terms[j]["var"]} if "var" in terms[j] else
                {"op":terms[j]["op"],"args":[ids[v] for v in terms[j]["args"]]} for j in order]
            return {"nodes":ns,"root":len(ns)-1}
        def emit(c, insight):
            sw=m.used
            val=verify(problem,c,budget=m.limit-sw)
            m.tick(val["work"])
            require(val["accepted"],val.get("reason","replay failed"))
            return {"status":"verified" if val["polarity"]=="proof" else "refuted","polarity":val["polarity"],
                    "certificate":c,"work":m.used,"search_work":sw,"replay_work":val["work"],"insight":insight,
                    "semantic_classes":len(terms),"assignments":size}
        def success(idx):
            p=compact(idx)
            return emit({"kind":TAG,"source":key,"program":p},
                        f"A {len(p['nodes'])}-node term DAG realizes the specified operator on all {size} assignments.")
        for i,s in enumerate(a.inputs):
            m.tick(size)
            idx=intern(s,projection(a,i),{"var":i})
            if s==a.output and a.target==vectors[idx]:
                return success(idx)
        # Layered semi-naive closure: pick the first operand in the newest layer.
        # This enumerates every well-sorted tuple of prior classes exactly once.
        start=0
        first=True
        while True:
            end=len(terms)
            old={s:[i for i in v if i<start] for s,v in pools.items()}
            fresh={s:[i for i in v if i>=start] for s,v in pools.items()}
            all_prior={s:tuple(v) for s,v in pools.items()}
            for k,op in a.ops.items():
                isorts,osort=op[:2]
                if not isorts:
                    groups=[((),)] if first else []
                else:
                    groups=[product(*(old[s] if j<loc else fresh[s] if j==loc else all_prior[s]
                                       for j,s in enumerate(isorts))) for loc in range(len(isorts))]
                for group in groups:
                    for args in group:
                        m.tick(size)
                        v=lifted(op,[vectors[i] for i in args],size)
                        idx=intern(osort,v,{"op":k,"args":list(args)})
                        if osort==a.output and v==a.target:
                            return success(idx)
            if len(terms)==end:
                break
            start=end
            first=False
        c={"kind":NEG,"source":key,"closed":{s:[list(vectors[i]) for i in ids] for s,ids in pools.items()}}
        return emit(c,"The separately checked finite family contains all projections, is closed under the "
                      "allowed primitives and excludes the target. No term in this grammar realizes it.")
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        return {"status":"open","polarity":None,"reason":str(exc),"work":m.used if m else 0,"certificate":None}


def macro_search(definition,certificate,symbol,new_goal,budget=10000):
    """Use a freshly synthesized operation in a *second* search; inline it before acceptance.

    The second obligation must use exactly the first algebra/signature, though
    its variables, output and target may differ. No mutation or global install.
    Negative certificates on an extended signature are not promoted here.
    """
    m=None
    try:
        m=Meter(budget)
        require(name(symbol) and type(certificate) is dict and certificate.get("kind")==TAG,
                "a proved operator definition and a fresh symbol are required")
        a=Algebra(new_goal)
        require(definition["sorts"]==new_goal["sorts"] and definition["operations"]==new_goal["operations"]
                and symbol not in a.ops,"source and target signature must coincide; symbol must be fresh")
        checked=verify(definition,certificate,budget=m.limit-m.used)
        m.tick(checked["work"])
        require(checked["accepted"] and checked["polarity"]=="proof", "unverified operator definition")
        ops=dict(new_goal["operations"])
        ops[symbol]={"inputs":definition["inputs"],"output":definition["output"],"table":definition["target"]}
        with_macro=dict(new_goal,operations=ops)
        extended=discover(with_macro,m.limit-m.used)
        m.tick(extended["work"])
        require(extended["status"]=="verified","extended search returned no positive proof: "+str(extended["status"]))
        code=extended["certificate"]["program"]
        actual=0
        interned={}
        expanded=[]
        def add(ins):
            k=("v",ins["var"]) if "var" in ins else ("p",ins["op"],tuple(ins["args"]))
            if k not in interned:
                require(len(expanded)<MAX_CLASSES,"inlining cap")
                interned[k]=len(expanded)
                expanded.append(ins)
            return interned[k]
        for_call=[]
        for ins in code["nodes"]:
            m.tick()
            if "var" in ins:
                result=add(ins)
            elif ins["op"]!=symbol:
                result=add({"op":ins["op"],"args":[for_call[j] for j in ins["args"]]})
            else:
                actual+=1
                par=[for_call[j] for j in ins["args"]]
                translated=[]
                for atom in certificate["program"]["nodes"]:
                    m.tick()
                    translated.append(par[atom["var"]] if "var" in atom else
                                      add({"op":atom["op"],"args":[translated[j] for j in atom["args"]]}))
                result=translated[-1]
            for_call.append(result)
        # An unused formal variable or coincident subterm may leave dead nodes.
        root=for_call[-1]
        live={root}
        for i in range(root,-1,-1):
            if i in live:
                live.update(expanded[i].get("args",[]))
        order=sorted(live)
        ren={i:j for j,i in enumerate(order)}
        ns=[expanded[i] if "var" in expanded[i] else
            {"op":expanded[i]["op"],"args":[ren[j] for j in expanded[i]["args"]]} for i in order]
        ordinary={"kind":TAG,"source":digest(new_goal),"program":{"nodes":ns,"root":len(ns)-1}}
        final=verify(new_goal,ordinary,budget=m.limit-m.used)
        m.tick(final["work"])
        require(final["accepted"],"inlined operator failed original replay")
        return {"status":"verified","certificate":ordinary,"macro_calls":actual,"macro_program":code,"work":m.used,
                "scope":"verified against the second goal and its original primitives"}
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        return {"status":"open","reason":str(exc),"certificate":None,"work":m.used if m else 0}
