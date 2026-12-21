"""Synthesize and distinguish finite algebras over ranked, branching term syntax.

The result quantifies over ALL finite ground terms of the input signature.
Search uses ground generation + congruence refinement. Replay checks closure
and homomorphism directly, and proves minimality by reverse pair separation.
"""
from collections import deque
from itertools import product
from .ir import digest, wire


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _nat(x, low, high):
    return type(x) is int and low <= x <= high


def _shape(x, keys):
    _require(type(x) is dict and set(x) == set(keys), "unexpected or missing fields")


def _algebra(a):
    _shape(a, ("states", "observe", "operations"))
    n = a["states"]
    _require(_nat(n, 1, 24), "carrier limit: 1..24")
    obs, ops = a["observe"], a["operations"]
    _require(type(obs) is list and len(obs) == n and
             all(type(x) is str and len(x) <= 128 for x in obs), "bad observation table")
    _require(type(ops) is dict and 1 <= len(ops) <= 12, "alphabet limit: 1..12")
    sig = []
    for s in sorted(ops):
        _require(type(s) is str and 1 <= len(s) <= 48, "invalid symbol")
        op = ops[s]
        _shape(op, ("arity", "table"))
        k, t = op["arity"], op["table"]
        _require(_nat(k, 0, 2) and type(t) is list and len(t) == n ** k and
                 all(_nat(i, 0, n - 1) for i in t), "invalid total operation")
        sig.append((s, k))
    _require(any(k == 0 for _, k in sig), "at least one constant required")
    return sig


def _parse(p):
    wire(p)
    _require(type(p) is dict, "problem must be an object")
    if p.get("kind") == "finite_term_synthesis":
        _shape(p, ("kind", "algebra"))
        return [p["algebra"]], _algebra(p["algebra"])
    _require(p.get("kind") == "finite_term_equivalence", "unsupported term problem")
    _shape(p, ("kind", "left", "right"))
    sig = _algebra(p["left"])
    _require(sig == _algebra(p["right"]), "ranked alphabets must agree")
    return [p["left"], p["right"]], sig


def _act(a, s, xs):
    i = 0
    for x in xs:
        i = i * a["states"] + x
    return a["operations"][s]["table"][i]


def _run(a, nodes):
    _require(type(nodes) is list and 1 <= len(nodes) <= 576, "invalid fold DAG")
    vals = []
    for step in nodes:
        _require(type(step) is list and len(step) == 2, "bad term instruction")
        s, children = step
        _require(type(s) is str and s in a["operations"] and type(children) is list and
                 len(children) == a["operations"][s]["arity"] and
                 all(_nat(x, 0, len(vals)-1) for x in children), "bad child or arity")
        vals.append(_act(a, s, [vals[i] for i in children]))
    return vals


def interpret_program(program, nodes, root=None):
    """Execute the synthesized table fold on a ground term in acyclic DAG form."""
    _algebra(program)
    vals = _run(program, nodes)
    i = len(vals) - 1 if root is None else root
    _require(_nat(i, 0, len(vals)-1), "bad root")
    return program["observe"][vals[i]]


class Budget(Exception):
    pass


def _generate(algs, sig, tick):
    queue, nodes, seen, vectors = deque(), [], {}, []
    def apply(s, children):
        tick()
        v = tuple(_act(a, s, [vectors[i][col] for i in children]) for col,a in enumerate(algs))
        if v not in seen:
            idx = seen[v] = len(vectors)
            vectors.append(v)
            nodes.append([s, list(children)])
            queue.append(idx)
            if len(v) == 2 and algs[0]["observe"][v[0]] != algs[1]["observe"][v[1]]:
                return idx
    for s,k in sig:
        if not k:
            bad = apply(s, ())
            if bad is not None:
                return vectors, nodes, bad
    while queue:
        i = queue.popleft()
        for s,k in sig:
            if k == 1:
                bad = apply(s, (i,))
                if bad is not None:
                    return vectors, nodes, bad
            elif k == 2:
                # Each ordered pair fires exactly once, when its later index is popped.
                for j in range(i+1):
                    bad = apply(s, (i,j))
                    if bad is not None:
                        return vectors, nodes, bad
                    if i != j:
                        bad = apply(s, (j,i))
                        if bad is not None:
                            return vectors, nodes, bad
    return vectors, nodes, None


def _contexts(sig, states):
    for s,k in sig:
        if k == 1:
            yield s, None, None
        elif k == 2:
            for t in states:
                yield s, 0, t
                yield s, 1, t


def _plug(a, ctx, x):
    s, pos, t = ctx
    return _act(a, s, (x,) if pos is None else ((x,t) if pos == 0 else (t,x)))


def _partition(keys):
    ids = {}
    return [ids.setdefault(k, len(ids)) for k in keys]


def _synth(a, sig, reach, tick):
    contexts = list(_contexts(sig, reach))
    block = _partition(a["observe"][x] for x in reach)
    while True:
        b = dict(zip(reach, block))
        keys = []
        for i,x in enumerate(reach):
            key = [block[i]]
            for c in contexts:
                tick()
                key.append(b[_plug(a,c,x)])
            keys.append(tuple(key))
        new = _partition(keys)
        if block == new:
            break
        block = new
    reps = [reach[block.index(i)] for i in range(max(block)+1)]
    operations = {}
    for s,k in sig:
        table = []
        for xs in product(reps, repeat=k):
            tick()
            table.append(b[_act(a,s,xs)])
        operations[s] = {"arity":k,"table":table}
    return ([b.get(i) for i in range(a["states"])],
            {"states":len(reps),"observe":[a["observe"][x] for x in reps],"operations":operations})


def solve(problem, *, budget=100000):
    work = 0
    def tick():
        nonlocal work
        if work >= budget:
            raise Budget
        work += 1
    try:
        _require(_nat(budget, 0, 10000000), "bad work budget")
        algs, sig = _parse(problem)
        reach, nodes, bad = _generate(algs, sig, tick)
        cert = {"source":digest(problem)}
        if len(algs) == 1:
            proj, program = _synth(algs[0],sig,sorted(v[0] for v in reach),tick)
            cert.update(kind="minimal_ground_fold.v1", projection=proj, program=program, ground=nodes)
        elif bad is not None:
            cert.update(kind="ground_term_separation.v1", nodes=nodes, root=bad)
        else:
            cert.update(kind="ground_term_bisimulation.v1", pairs=[list(v) for v in reach])
        replay = verify(problem, cert)
        if not replay["accepted"]:
            return {"status":"open","work":work,"reason":"independent replay failed"}
        return {"status":"refuted" if bad is not None else "verified","work":work,"certificate":cert}
    except Budget:
        return {"status":"open","work":work,"reason":"search budget exhausted"}
    except (ValueError,TypeError) as e:
        return {"status":"open","work":work,"reason":str(e)}


def _all_distinguished(a, sig):
    """Independent pair-marking test: recursively lift actual unary contexts."""
    n = a["states"]
    pairs = [(i,j) for i in range(n) for j in range(i+1,n)]
    ds = {p for p in pairs if a["observe"][p[0]] != a["observe"][p[1]]}
    if len(ds) == len(pairs):
        return True
    # Build the deterministic transformations of the quotient once.
    images = [tuple(_plug(a,c,i) for i in range(n)) for c in _contexts(sig,range(n))]
    while True:
        todo = set()
        for i,j in pairs:
            if (i,j) in ds:
                continue
            if any((min(v[i],v[j]), max(v[i],v[j])) in ds for v in images):
                todo.add((i,j))
        if not todo:
            return len(ds) == len(pairs)
        ds.update(todo)


def verify(problem, certificate):
    try:
        algs, sig = _parse(problem)
        wire(certificate)
        c = certificate
        _require(type(c) is dict and c.get("source") == digest(problem), "wrong source")
        kind = c.get("kind")
        polarity = "proof"
        if len(algs) == 1:
            _shape(c, ("kind","source","projection","program","ground"))
            _require(kind == "minimal_ground_fold.v1", "wrong synthesis certificate")
            a = algs[0]
            q, p = c["program"], c["projection"]
            _require(_algebra(q) == sig, "changed signature")
            _require(type(p) is list and len(p) == a["states"] and
                     all(i is None or _nat(i,0,q["states"]-1) for i in p), "bad projection")
            dom = [i for i in range(a["states"]) if p[i] is not None]
            _require(len(c["ground"]) == len(dom), "bad generating witness count")
            _require(set(_run(a,c["ground"])) == set(dom), "claimed reachable state lacks a term")
            _require({p[x] for x in dom} == set(range(q["states"])), "program has unreachable class")
            _require(all(a["observe"][x] == q["observe"][p[x]] for x in dom), "wrong observable")
            for s,k in sig:
                for xs in product(dom, repeat=k):
                    _require(p[_act(a,s,xs)] == _act(q,s,[p[x] for x in xs]),
                             "non-closed domain or non-homomorphic operation")
            _require(_all_distinguished(q,sig), "sound evaluator is not minimal")
        elif kind == "ground_term_separation.v1":
            _shape(c, ("kind","source","nodes","root"))
            results = [interpret_program(a,c["nodes"],c["root"]) for a in algs]
            _require(_nat(c["root"],0,len(c["nodes"])-1) and results[0] != results[1], "not a counterterm")
            polarity = "refutation"
        else:
            _shape(c, ("kind","source","pairs"))
            _require(kind == "ground_term_bisimulation.v1","wrong equivalence certificate")
            a,b = algs
            pairs = c["pairs"]
            _require(type(pairs) is list and 1 <= len(pairs) <= a["states"]*b["states"], "bad relation size")
            for pair in pairs:
                _require(type(pair) is list and len(pair) == 2 and _nat(pair[0],0,a["states"]-1)
                         and _nat(pair[1],0,b["states"]-1), "bad pair")
            R = {tuple(p) for p in pairs}
            _require(len(R) == len(pairs) and all(a["observe"][i] == b["observe"][j] for i,j in R),
                     "non-uniform or repeated observations")
            for s,k in sig:
                for args in product(R, repeat=k):
                    _require((_act(a,s,[p[0] for p in args]),_act(b,s,[p[1] for p in args])) in R,
                             "relation not closed under source operation")
        return {"accepted":True,"polarity":polarity}
    except (ValueError, TypeError, KeyError, IndexError) as e:
        return {"accepted":False,"polarity":None,"reason":str(e)}
