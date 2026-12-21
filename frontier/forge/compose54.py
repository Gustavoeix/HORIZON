"""Return to a typed goal through independently replayed mathematical premises.

All accepted inferences are equality/containment transitivity, symmetry of
equality, antisymmetry, or transport of a *single* checked counterexample
through positive premises. Path selection and receipt-tag hints are untrusted.
"""
from collections import deque
from .ir import digest, wire

KIND = "discovery_return_bridge"
TAG = "checked_relation_composition.v1"
PATH = {"universal_path_identity", "universal_path_inclusion"}
LEAVES = PATH | {"finite_term_equivalence", "observable_comparison"}
INC = "universal_path_inclusion"
MAX_ITEMS = 96
ERR = (ValueError, TypeError, KeyError, IndexError, RecursionError, ArithmeticError)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def _frame(p):
    require(type(p) is dict and p.get("kind") in LEAVES, "unsupported relation contract")
    k = p["kind"]
    require(set(p) == ({"kind", "left", "right", "space"} if k in PATH
                       else {"kind", "left", "right"}), "unexpected relation hypothesis")
    family = ("universal_path", digest(p["space"])) if k in PATH else (k, "")
    return family, digest(p["left"]), digest(p["right"]), k


def _packet(p):
    require(type(p) is dict and set(p) == {"kind","goal","evidence"} and p["kind"] == KIND,
            "expected a typed goal and submitted evidence")
    bound = digest(p)
    evidence = p["evidence"]
    require(type(evidence) is list and 0 <= len(evidence) <= MAX_ITEMS, "evidence pool size")
    return bound, _frame(p["goal"]), evidence


def _path_sort_if_needed(p):
    if p["kind"] != INC:
        return
    # Even a chain of checked equalities on matrices must never entail a
    # purported *relation* inclusion on those matrices.
    from .objects52 import compile_objects, prove_path_identity
    space = compile_objects(p["space"])
    sorts = []
    for x in (p["left"], p["right"]):
        one = prove_path_identity(space, x, x)
        require(one["status"] == "verified", "unsupported path argument")
        sorts.append(one["certificate"]["normal"][:3])
    require(sorts[0] == sorts[1] and sorts[0][0] == "relation", "inclusion needs like-typed relations")


def _leaf(item, scope):
    require(type(item) is dict and set(item) == {"problem","certificate"}, "untyped evidence")
    family, a, b, k = _frame(item["problem"])
    require(family == scope, "different family or universe")
    c = item["certificate"]
    require(type(c) is dict and c.get("kind") == "forge_extensible_discovery/1" and
            type(c.get("receipt")) is dict, "missing native leaf receipt")
    return a, b, k


def _hint(item):
    # Only orders proposals. Never consulted by the replay function.
    c = item["certificate"]["receipt"]
    return "refutation" if (c.get("kind") == "ground_term_separation.v1" or
        c.get("conclusion") == "separated" or "counterinterpretation" in c) else "proof"


def _replay(item):
    from .explore_routes import verify as replay
    v = replay(item["problem"], item["certificate"])
    require(v.get("accepted") is True and v.get("polarity") in {"proof","refutation"},
            "native premise replay failed")
    return v["polarity"]


def _check(p, frame, c, resolve):
    require(type(c) is dict and set(c) == {"kind","problem","goal","rule","routes","witness"}
            and c["kind"] == TAG and c["problem"] == frame[0] and c["goal"] == digest(p["goal"]),
            "bridge does not bind the submitted goal or evidence pool")
    (_, a, b, target), leaves = frame[1:]
    paths = c["routes"]
    require(type(paths) is list and 1 <= len(paths) <= 2, "expected one or two paths")
    used = set()

    def get(i, direction, polarity):
        require(type(i) is int and 0 <= i < len(leaves) and type(direction) is int and
                direction in (1,-1), "invalid indexed premise")
        x,y,k = _leaf(leaves[i],frame[1][0])
        require(resolve(i) == polarity, "premise polarity mismatch")
        require(direction == 1 or k != INC, "a directional inclusion cannot be reversed")
        used.add(i)
        return (x,y) if direction == 1 else (y,x)

    def walk(path, start, end):
        require(type(path) is list and len(path) <= MAX_ITEMS*2, "invalid proof path")
        current = start
        for step in path:
            require(type(step) is list and len(step) == 2, "invalid edge address")
            x,y = get(step[0],step[1],"proof")
            require(x == current, "disconnected path")
            current = y
        require(current == end,"path does not entail the requested endpoint")

    rule, w = c["rule"], c["witness"]
    if rule in {"path","two_paths"}:
        require(w is None, "unexpected negative premise")
        if target == INC:
            require(rule == "path" and len(paths) == 1, "containment requires a directed proof")
            walk(paths[0], a,b)
        else:
            require(rule == "two_paths" and len(paths) == 2, "identity needs both directions")
            walk(paths[0],a,b); walk(paths[1],b,a)
        require(used, "vacuous proof would not type-check the endpoints")
        return "proof"
    require(rule == "countertransport" and len(paths)==2 and type(w) is list and len(w)==3,
            "expected one checked negative premise")
    i, direction, goal_direction = w
    require(type(goal_direction) is int and goal_direction in (1,-1) and
            (goal_direction == 1 or target != INC), "cannot reverse the target containment")
    u,v = get(i,direction,"refutation")
    # A disequality is not a failed directed inclusion. No path identity
    # counterexamples are exported as one-sided obstructions.
    if target in PATH:
        require(leaves[i]["problem"]["kind"] == INC, "need an oriented counterinclusion")
    start,stop = (a,b) if goal_direction == 1 else (b,a)
    walk(paths[0],u,start); walk(paths[1],stop,v)
    return "refutation"


class _GoalTree:
    """Lazy breadth-first discovery in one *fixed* hinted graph.

    The generator is paused at the exact edge admitting a requested endpoint.
    If later asked for another endpoint it continues that adjacency list, not a
    fresh traversal. A found predecessor is already final in unweighted BFS.
    No global state is reused after a hint correction or removal.
    """
    def __init__(self, start, adjacency, spend):
        self.start = start
        self.prev = {start: None}
        self.stream = self._discover(adjacency, spend)

    def _discover(self, adjacency, spend):
        queue = deque([self.start])
        while queue:
            q = queue.popleft()
            for n, i, d in adjacency.get(q, ()):
                spend()
                if n not in self.prev:
                    self.prev[n] = q, i, d
                    queue.append(n)
                    yield n

    def route(self, end, reverse=False):
        if end not in self.prev:
            for found in self.stream:
                if found == end:
                    break
            else:
                return None
        steps = []
        while end != self.start:
            end, i, d = self.prev[end]
            steps.append([i, d])
        return steps if reverse else steps[::-1]


def _quotient_problem(k, obj):
    if k == "finite_term_equivalence":
        return {"kind":"finite_term_synthesis","algebra":obj}
    require(k == "observable_comparison" and type(obj) is dict and
            set(obj) == {"matrix","initial","observables"}, "no audited quotient for this language")
    return {"kind":"observable_quotient",**obj}


def _quotient_model(k, c):
    c = c["receipt"]
    if k == "finite_term_equivalence":
        return c["program"]
    if not c["P"]:  # Realize the zero-dimensional output by a constant zero state.
        return {"matrix":[[0]], "initial":[0], "observables":[[0] for h in c["C"]]}
    return {"matrix":c["U"],"initial":c["y0"],"observables":c["C"]}


def _span_check(p, frame, cert):
    require(type(cert) is dict and set(cert) == {"kind","problem","goal","rule","quotients","reduced"}
            and cert["kind"] == TAG and cert["rule"] == "quotient_span" and not p["evidence"] and
            cert["problem"] == frame[0] and cert["goal"] == digest(p["goal"]), "wrong auto-quotient goal")
    g = p["goal"]; k = g["kind"]; qs = cert["quotients"]
    require(type(qs) is list and len(qs)==2, "need both semantic reductions")
    out = {"kind":k}
    for side,q in zip(("left","right"),qs):
        typ = _quotient_problem(k,g[side])
        require(_replay({"problem":typ,"certificate":q}) == "proof", "invalid reduction")
        out[side] = _quotient_model(k,q)
    return _replay({"problem":out,"certificate":cert["reduced"]})


def _span(p, frame, budget):
    # Construct two semantic quotients from the goal itself. No proposed
    # middle object, hard-coded output sequence, or case label is an input.
    from .explore_routes import solve
    spent = 0; qs=[]; reduced={"kind":p["goal"]["kind"]}; g=p["goal"]; k=g["kind"]
    try:
        for side in ("left","right"):
            typ = _quotient_problem(k,g[side])
            outcome = solve(typ,budget=budget-spent)
            spent += outcome["work"]
            require(outcome["status"] == "verified", "source reduction open or out of budget")
            qs.append(outcome["certificate"])
            reduced[side] = _quotient_model(k,qs[-1])
        outcome = solve(reduced,budget=budget-spent)
        spent += outcome["work"]
        require(outcome["status"] in ("verified","refuted"), "reduced comparison remains open")
        cert={"kind":TAG,"problem":frame[0],"goal":digest(g),"rule":"quotient_span",
              "quotients":qs,"reduced":outcome["certificate"]}
        polarity = _span_check(p,frame,cert)
        return {"status":"verified" if polarity=="proof" else "refuted","certificate":cert,"work":spent,
                "replayed_leaves":3,"used_leaves":3,"rule":"quotient_span",
                "scope":"the supplied typed goal only","goal":cert["goal"]}
    except ERR as exc:
        return {"status":"open","certificate":None,"work":spent,"reason":str(exc)[:160]}


def verify(problem, certificate):
    try:
        frame = _packet(problem)
        _path_sort_if_needed(problem["goal"])
        if type(certificate) is dict and certificate.get("rule") == "quotient_span":
            return {"accepted":True,"polarity":_span_check(problem,frame,certificate),
                    "scope":"the supplied typed goal only"}
        cache = {}
        def get(i):
            if i not in cache:
                cache[i] = _replay(frame[2][i])
            return cache[i]
        polarity = _check(problem,frame,certificate,get)
        return {"accepted":True,"polarity":polarity,"scope":"the supplied typed goal only"}
    except ERR as exc:
        return {"accepted":False,"reason":str(exc)[:160]}


def discover(problem, *, budget=10000):
    work = calls = invalid = 0
    def spend():
        nonlocal work
        require(work < budget, "bridge work budget exhausted")
        work += 1
    try:
        require(type(budget) is int and 0 <= budget <= 1000000, "invalid bridge budget")
        frame = _packet(problem)
        bound,(scope,a,b,target),ev = frame
        if not ev:
            return _span(problem,frame,budget)
        _path_sort_if_needed(problem["goal"])
        # First index endpoints, not native proofs. Selecting paths before
        # replay spares disconnected, duplicated and otherwise unused receipts.
        candidates = {}
        for i,item in enumerate(ev):
            spend()
            try:
                x,y,k = _leaf(item,scope)
                candidates[i] = (x,y,k,_hint(item))
            except ERR:
                continue
        cache = {}
        def check_leaf(i):
            nonlocal calls
            if i not in cache:
                spend(); calls += 1
                try: cache[i] = _replay(ev[i])
                except ERR: cache[i] = None
            return cache[i]

        while True:
            pos, incoming, neg = {}, {}, []
            for i,(x,y,k,pol) in candidates.items():
                spend()
                for u,v,d in ((x,y,1),) if k == INC else ((x,y,1),(y,x,-1)):
                    if pol == "proof":
                        pos.setdefault(u,[]).append((v,i,d))
                        incoming.setdefault(v,[]).append((u,i,d))
                    elif target not in PATH or k == INC: neg.append((u,v,i,d))
            # At most four BFS trees, rooted ONLY at goal endpoints, even
            # with many alternative potential obstructions. Reverse trees
            # preserve the direction of actual evidence edges.
            trees = {}
            def path(u,v,reverse=False):
                if u == v: return []
                # A nontrivial directed path requires an outgoing edge from
                # its source and an incoming edge at its destination. This
                # prunes only this grounded evidence route, never the theorem.
                if u not in pos or v not in incoming:
                    return None
                start,end = (v,u) if reverse else (u,v)
                anchor = start, reverse
                if anchor not in trees:
                    trees[anchor] = _GoalTree(start, incoming if reverse else pos, spend)
                return trees[anchor].route(end, reverse)

            rule = "path" if target == INC else "two_paths"
            routes = [path(a,b)] if target == INC else [path(a,b), path(b,a)]
            witness = None
            if None in routes or not any(routes):
                routes = None
                for u,v,i,d in neg:
                    for s,t,gd in ((a,b,1),) if target == INC else ((a,b,1),(b,a,-1)):
                        spend()
                        left = path(u,s,reverse=True)
                        if left is None:
                            continue
                        right = path(t,v)
                        if right is not None:
                            rule,routes,witness = "countertransport",[left,right],[i,d,gd]
                            break
                    if routes is not None: break
            if routes is None:
                raise ValueError("no grounded return path to the typed goal")
            cand = {"kind":TAG,"problem":bound,"goal":digest(problem["goal"]),
                    "rule":rule,"routes":routes,"witness":witness}
            indices = {i for route in routes for i,d in route}
            if witness is not None: indices.add(witness[0])
            # After invalid evidence is removed, retry an alternative route.
            wrong = [i for i in sorted(indices) if check_leaf(i) != candidates[i][3]]
            if wrong:
                invalid += len(wrong)
                for i in wrong:
                    if cache[i] is None: del candidates[i]
                    else: candidates[i] = (*candidates[i][:3],cache[i])
                continue
            polarity = _check(problem,frame,cand,check_leaf)
            return {"status":"verified" if polarity=="proof" else "refuted","certificate":cand,
                    "work":work,"replayed_leaves":calls,"used_leaves":len(indices),
                    "rejected_hints":invalid,"goal":cand["goal"],"rule":rule}
    except ERR as exc:
        return {"status":"open","work":work,"replayed_leaves":calls,
                "rejected_hints":invalid,"certificate":None,"reason":str(exc)[:160]}
