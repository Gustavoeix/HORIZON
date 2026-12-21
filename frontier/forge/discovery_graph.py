"""Scoped proof workspace: event-driven ground Horn hypergraph with editable hypotheses.

Conditional implications are part of the *statement*, not self-certified lemmas.
The reverse relevance slice contains every antecedent of every route into it.
Thus an underivable goal has an actual model: use the least closure on that
slice and TRUE on its complement. Denials force the distinguished bottom to
remain false. The independent verifier checks every clause of the full theory.
"""
from collections import defaultdict, deque
from heapq import heappop, heappush
from .ir import digest, wire

BOTTOM = "#false"
SCOPE = "entailment in the supplied finite propositional Horn theory; not an external mathematical interpretation"
ERR = (TypeError, ValueError, KeyError, IndexError, ArithmeticError, RecursionError)


def must(condition, msg):
    if not condition:
        raise ValueError(msg)


def labels(ls, lim):
    must(type(ls) is list and len(ls) <= lim and
         all(type(x) is str and 0 < len(x) <= 96 and x != BOTTOM for x in ls), "invalid atom list")
    must(len(set(ls)) == len(ls), "repeated atom")
    return frozenset(ls)


def _theory(p):
    must(type(p) is dict and {"kind","atoms","facts","edges","goal"} <= set(p) <= {"kind","atoms","facts","edges","goal","evidence","repair_choices"}
         and p.get("kind") == "research_hypergraph", "incorrect hypergraph packet")
    atoms = labels(p["atoms"], 2048)
    must(p["goal"] in atoms, "undeclared goal")
    facts = labels(p["facts"], 2048)
    must(facts <= atoms, "undeclared fact")
    ev = p.get("evidence", {})
    must(type(ev) is dict and len(ev) <= 16 and ev.keys() <= atoms
         and not (facts & ev.keys()), "invalid evidence atom binding")
    if "repair_choices" in p:
        opts = labels(p["repair_choices"], 12)
        must(opts <= atoms - facts - {p["goal"]} and not opts & ev.keys(),
             "candidate assumptions must be undeclared as facts/evidence and cannot be the goal")
    for v in ev.values():
        must(type(v) is dict and set(v) == {"problem", "certificate"} and type(v["problem"]) is dict,
             "a bound positive receipt needs its original contract")
        # Do not recursively accept workspace references as their own leaves.
        sub = v["problem"]
        nodes = [sub]
        while nodes:
            cur = nodes.pop()
            if type(cur) is dict:
                must(cur.get("kind") != "research_hypergraph", "recursive evidence is unsupported")
                nodes.extend(cur.values())
            elif type(cur) is list:
                nodes.extend(cur)
        from .engine import verify as verify_forge, _exact_goal
        checked = verify_forge(sub, v["certificate"])
        must(checked.get("accepted") is True and checked.get("polarity") != "refutation"
             and _exact_goal(sub, v["certificate"]), "incomplete, negative or invalid source certificate")
    clauses = {}
    def put(body, head):
        key = digest([sorted(body), head])
        clauses[key] = (frozenset(body), head)
    edges = p["edges"]
    must(type(edges) is list and len(edges) <= 8192, "edge limit")
    for e in edges:
        must(type(e) is dict, "untyped edge")
        role = e.get("relation")
        if role == "incompatible":
            must(set(e) == {"relation","premises"}, "malformed denial")
            body = labels(e["premises"], 128)
            must(body <= atoms, "undeclared atom in denial")
            put(body, BOTTOM)
        else:
            must(role in ("implies","sufficient","equivalent","specializes_to","generalizes_to")
                 and set(e) == {"relation","premises","conclusion"}, "unsupported directional relation")
            body = labels(e["premises"], 128); head = e["conclusion"]
            must(body <= atoms and head in atoms, "undeclared premise/conclusion")
            put(body, head)
            if role == "equivalent":
                for b in sorted(body):
                    put([head], b)
    source = {x: "assumed" for x in facts}
    source.update({x:"replayed:"+digest(v) for x,v in ev.items()})
    return atoms, source, clauses


def _row_ok(row, supported, sources, clauses):
    if type(row) is not list or len(row) != 2 or not all(type(x) is str for x in row):
        return False
    a, how = row
    return a not in supported and ((a in sources and sources[a] == how)
        or (how in clauses and clauses[how][1] == a and clauses[how][0] <= supported.keys()))


def _check_model(false, atoms, sources, clauses, goal):
    f = labels(false, len(atoms))
    return (f <= atoms and goal in f and not sources.keys() & f and
            all((h not in f and h != BOTTOM) or b & f for b,h in clauses.values()))


def verify(problem, certificate):
    """Replay a derivation or all clauses of a model. No call to run()."""
    try:
        wire(problem); wire(certificate)
        atoms, sources, clauses = _theory(problem)
        must(type(certificate) is dict and certificate.get("problem_key") == digest(problem), "wrong original statement")
        c = certificate; kind = c.get("kind"); goal = problem["goal"]
        if kind == "horn_model" and set(c) == {"kind","problem_key","false_atoms"}:
            must(_check_model(c["false_atoms"],atoms,sources,clauses,goal), "assignment is not a countermodel")
            return {"accepted":True,"polarity":"refutation","scope":SCOPE}
        must(kind == "horn_derivation" and set(c) == {"kind","problem_key","steps","finish"}, "unsupported receipt")
        steps = c["steps"]; support = {}
        must(type(steps) is list and 0 < len(steps) <= len(atoms)+1, "oversized or empty derivation")
        for step in steps:
            must(_row_ok(step,support,sources,clauses), "step lacks an original source or earlier premises")
            support[step[0]] = step[1]
        must((c["finish"] == "goal" and goal in support) or
             (c["finish"] == "inconsistent_premises" and BOTTOM in support), "derivation misses goal")
        return {"accepted":True,"polarity":"proof","scope":SCOPE,"finish":c["finish"]}
    except ERR as exc:
        return {"accepted":False,"reason":str(exc)[:200]}


def run(problem, *, budget=10000, checkpoint=None):
    """Budget counts new firings only; indexing and mandatory replay have costs too.

    A checkpoint never confers truth. Previously founded supports are replayed
    in order, so removing a source invalidates only its recorded dependents.
    Alternative proofs, if needed, can subsequently fire. Countermodel reuse
    requires a complete assignment check against the current theory and goal.
    """
    wire(problem)
    must(type(budget) is int and 0 <= budget <= 1000000, "invalid work budget")
    atoms, sources, clauses = _theory(problem); goal = problem["goal"]
    keys = {}; ledger = []; invalidated = 0; reused = 0; work = 0; hit = False
    if checkpoint is not None:
        wire(checkpoint)
        must(type(checkpoint) is dict and set(checkpoint) == {"schema","supports","falsifiers"}
             and checkpoint["schema"] == 1 and type(checkpoint["supports"]) is list
             and len(checkpoint["supports"]) <= 2049 and type(checkpoint["falsifiers"]) is list
             and len(checkpoint["falsifiers"]) <= 4, "malformed workspace cursor")
        for row in checkpoint["supports"]:
            if _row_ok(row, keys, sources, clauses):
                keys[row[0]] = row[1]; reused += 1
            else:
                invalidated += 1
        for witness in checkpoint["falsifiers"]:
            oldfalse = labels(witness, 2048)
            projection = sorted(oldfalse & atoms)
            if projection and not (set(projection) & sources.keys()) and all(
                    (h not in oldfalse and h != BOTTOM) or b & oldfalse for b,h in clauses.values()):
                ledger.append(projection)
    # Backwards from the sought atom AND potential inconsistency; forward
    # consequences outside that cone cannot be required by a route within it.
    producers = defaultdict(list)
    for ident,(body,head) in clauses.items():
        producers[head].append(ident)
    levels = {goal:0}
    q = deque([goal])
    if BOTTOM in producers:
        levels[BOTTOM] = 0; q.append(BOTTOM)
    used = set()
    while q:
        head = q.popleft()
        for ident in producers[head]:
            if ident in used: continue
            used.add(ident)
            for b in sorted(clauses[ident][0]):
                if b not in levels:
                    levels[b] = levels[head] + 1; q.append(b)
    near = lambda a: levels.get(a,len(atoms)+1)
    # Countermodels were checked against all edges, not just the reverse cone.
    cachedfalse = next((ls for ls in ledger if goal in ls),None)
    hit = cachedfalse is not None
    queue = []; missing = {}; watchers = defaultdict(list)
    if not hit and goal not in keys and BOTTOM not in keys:
        for n,how in sources.items():
            if n in levels and n not in keys:
                heappush(queue,(near(n),n,how))
        for ident in used:
            body,head = clauses[ident]
            if head in keys: continue
            unseen = body - keys.keys(); missing[ident] = len(unseen)
            if not unseen: heappush(queue,(near(head),head,ident))
            else:
                for atom in unseen: watchers[atom].append(ident)
    while queue and goal not in keys and BOTTOM not in keys:
        _,a,how = heappop(queue)
        if a in keys: continue
        if work >= budget:
            heappush(queue,(near(a),a,how)); break
        keys[a] = how; work += 1
        for ident in watchers[a]:
            missing[ident] -= 1
            if missing[ident] == 0:
                head = clauses[ident][1]
                if head not in keys: heappush(queue,(near(head),head,ident))
    cert = None; status = "open"; reason = "work budget before a checked conclusion"
    if goal in keys or BOTTOM in keys:
        end = goal if goal in keys else BOTTOM
        ancestors = {end}; s = [end]
        while s:
            how = keys[s.pop()]
            for b in clauses[how][0] if how in clauses else ():
                if b not in ancestors: ancestors.add(b); s.append(b)
        cert = {"kind":"horn_derivation","problem_key":digest(problem),
                "finish":"goal" if end == goal else "inconsistent_premises",
                "steps":[[a,h] for a,h in keys.items() if a in ancestors]}
        status = "verified"; reason = cert["finish"]
    elif hit or not queue:
        false = cachedfalse if hit else sorted((atoms & levels.keys()) - keys.keys())
        cert = {"kind":"horn_model","problem_key":digest(problem),"false_atoms":false}
        if false not in ledger: ledger.append(false)
        status = "refuted"; reason = "explicit countermodel, not bounded search exhaustion"
    # Report only failing immediate routes; a concrete complete model (when
    # present) witnesses all these gaps at once. Unknown never becomes false.
    obstruct = []
    if status != "verified":
        for ident in sorted(producers[goal]):
            b,h = clauses[ident]
            absent = sorted(b & set(cert["false_atoms"]) if cert else b - keys.keys())
            if absent:
                obstruct.append({"route":ident,"needs":absent})
                if len(obstruct) >= 16: break
    if cert is not None:
        must(verify(problem,cert).get("accepted") is True, "generated certificate did not replay")
    result = {"status":status,"reason":reason,"certificate":cert,"work":work,"scope":SCOPE,
            "obstructions":obstruct,"falsifier_reused":hit,
            "counts":{"reused_supports":reused,"invalidated_supports":invalidated,
                      "relevant_edges":len(used),"all_edges":len(clauses)},
            "graph_checkpoint":{"schema":1,"supports":[[a,h] for a,h in keys.items()],
                                "falsifiers":ledger[-4:]}}
    if "repair_choices" in problem and status == "refuted":
        result["repair"] = _repair(problem,cert,budget-work,result["graph_checkpoint"])
        result["work"] += result["repair"]["work"]
    return result


def bootstrap_problem(vertices, edges, seeds, target, threshold=2):
    """Compile progressive k-neighbour infection into a positive Horn closure.

    In this model, infection at time t means closure after <=t forward rounds.
    Each transition persists; induction in both directions shows exactness.
    This helper is deliberately bounded: avoid exponential local neighborhoods.
    """
    from itertools import combinations
    from math import comb
    nodes = labels(vertices, 256)
    must(target in nodes and labels(seeds,len(nodes)) <= nodes, "invalid seeds or target")
    must(type(threshold) is int and 0 <= threshold <= len(nodes), "bad threshold")
    adj = {v:set() for v in vertices}
    for pair in edges:
        must(type(pair) in (list,tuple) and len(pair) == 2 and pair[0] != pair[1]
             and all(v in nodes for v in pair), "non-simple edge")
        a,b = pair
        must(b not in adj[a], "duplicate edge")
        adj[a].add(b); adj[b].add(a)
    must(sum(comb(len(n),threshold) for n in adj.values()) <= 8192, "expanded rule limit")
    return {"kind":"research_hypergraph","atoms":sorted(nodes),"facts":sorted(seeds),"goal":target,
            "edges":[{"relation":"sufficient","premises":list(c),"conclusion":v}
                     for v in sorted(nodes) for c in combinations(sorted(adj[v]),threshold)]}


def _extend(p, extra):
    return {k:(sorted(set(p["facts"]) | set(extra)) if k == "facts" else v)
            for k,v in p.items() if k != "repair_choices"}


def verify_repair(problem, certificate):
    """A minimum sufficient *change of statement*, never a proof of the original.

    A countermodel with false coordinates F excludes every repair disjoint
    from F. If every cheaper set is excluded, and the proposed set suffices,
    the cardinality certificate is exact. Unlisted hypotheses are out of scope.
    """
    from itertools import combinations
    try:
        wire(problem); wire(certificate)
        a, s, edges = _theory(problem)
        c = certificate
        must(not any(h == BOTTOM for _, h in edges.values()), "consistent definite-Horn scope only")
        must(set(c) == {"kind","original_key","added","positive","false_sets"} and c["kind"] == "minimum_sufficient_change"
             and c["original_key"] == digest(problem), "wrong repair specification")
        choices = labels(problem["repair_choices"],12); added=labels(c["added"],12)
        must(added <= choices, "unapproved new premise")
        pos = verify(_extend(problem,added), c["positive"])
        must(pos.get("accepted") and pos.get("finish") == "goal", "no proof for the new statement")
        fs = c["false_sets"]
        must(type(fs) is list and len(fs) <= 64, "invalid lower-bound witnesses")
        for w in fs:
            must(_check_model(w,a,s,edges,problem["goal"]), "not an original countermodel")
        masks = [choices & frozenset(row) for row in fs]
        # It suffices to rule out size k-1: any smaller repair could be
        # extended to that cardinality without sacrificing entailment.
        if added:
            must(all(any(not (block & set(option)) for block in masks)
                     for option in combinations(sorted(choices),len(added)-1)), "lower bound does not cover cheaper repairs")
        return {"accepted":True,"scope":"minimum cardinality among the declared additions; original goal remains unproved"}
    except ERR as exc:
        return {"accepted":False,"reason":str(exc)[:200]}


def _repair(p, original, budget, cp):
    from itertools import combinations
    if any(e["relation"] == "incompatible" for e in p["edges"]):
        return {"status":"unsupported","work":0,"reason":"do not propose inconsistent/vacuous repairs"}
    choices = sorted(p["repair_choices"]); fs = [original["false_atoms"]]; spent = 0; tries = 0
    def opened(why):
        return {"status":"open","reason":why,"work":spent,"trials":tries}
    for k in range(1,len(choices)+1):
        for option in combinations(choices,k):
            if spent >= budget: return opened("repair budget reached")
            spent += 1  # a subset-elimination test
            if any(not (set(option) & set(w)) for w in fs):
                continue
            q = _extend(p,option)
            r = run(q,budget=budget-spent,checkpoint=cp)
            spent += r["work"]; tries += 1
            if r["status"] == "verified":
                c = {"kind":"minimum_sufficient_change","original_key":digest(p),"added":list(option),
                     "positive":r["certificate"],"false_sets":fs}
                must(verify_repair(p,c)["accepted"], "repair optimality failed independent replay")
                return {"status":"verified_conditional_repair","scope":"changed hypotheses only","work":spent,
                        "trials":tries,"added":list(option),"certificate":c}
            if r["status"] != "refuted": return opened("trial unfinished; cannot claim minimum")
            if len(fs) >= 64: return opened("countermodel archive limit")
            fs.append(r["certificate"]["false_atoms"])
    # With monotone definite Horn clauses, failure under the strongest
    # admissible augmentation suffices; a replayable model is mandatory.
    witness = next((w for w in fs if not (set(choices) & set(w))),None)
    c = {"kind":"horn_model","problem_key":digest(_extend(p,choices)),"false_atoms":witness}
    must(verify(_extend(p,choices),c).get("accepted"), "no exact impossibility witness")
    return {"status":"no_sufficient_change","scope":"even assuming all listed options is insufficient",
            "work":spent,"trials":tries,"strongest_case_countermodel":c}
