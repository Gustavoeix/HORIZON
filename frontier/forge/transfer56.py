"""Recover and certify isomorphisms of two finite typed operator specifications.

Dynamic operators can be reused across renamed sorts, symbols and arbitrary
permutations of carrier elements. A bijection of sizes alone is never enough:
the commuting squares of every primitive, *including unused ones*, and of the
target must hold. No executable code is accepted in the input.
"""
from itertools import product

from .ir import digest, wire
from . import operator56 as op

KIND = "finite_operator_transport"
TAG = "finite_operator_transport.v1"
SCOPE = "only the two supplied finite typed algebras and their target specifications"


def _contracts(p):
    op.require(type(p) is dict and set(p) == {"kind", "source", "source_certificate", "target"}
               and p["kind"] == KIND, "expected a closed finite_operator_transport contract")
    c = p["source_certificate"]
    op.require(type(c) is dict and set(c) == {"kind", "source", "program"} and c["kind"] == op.TAG,
               "a source proof program (not a search record or refutation) is required")
    return op.Algebra(p["source"]), op.Algebra(p["target"])


def _relation(a):
    # The target is checked as an additional relation, not made available
    # as a primitive to the proof language.
    return (a.inputs, a.output, tuple(map(len, a.ranges(a.inputs))), a.target)


def _prescribed(a, b):
    if len(a.inputs) != len(b.inputs):
        return None
    fixed = {}
    for s, t in zip((*a.inputs, a.output), (*b.inputs, b.output)):
        if s in fixed and fixed[s] != t:
            return None
        fixed[s] = t
    return fixed if len(set(fixed.values())) == len(fixed) else None


def _sort_candidates(a, b):
    fixed = _prescribed(a, b)
    if fixed is None or len(a.ops) != len(b.ops):
        return {}
    def profile(alg, s):
        # Role occurrences are invariant under any signature isomorphism.
        return (len(alg.carriers[s]), sorted((len(t[0]), tuple(i for i, u in enumerate(t[0]) if u == s),
                                             t[1] == s) for t in alg.ops.values()))
    return {s: [t for t in b.carriers if (s not in fixed or fixed[s] == t) and profile(a,s) == profile(b,t)]
            for s in a.carriers}


def _bijections(options, n, meter):
    if len(options) != n:
        return
    keys = sorted(options, key=lambda s: (len(options[s]), s))
    def visit(i, acc, taken):
        if i == len(keys):
            yield dict(acc)
            return
        s = keys[i]
        for t in options[s]:
            meter.tick()
            if t not in taken:
                acc[s] = t
                yield from visit(i+1, acc, taken | {t})
                del acc[s]
    yield from visit(0, {}, set())


def _facts(a, b, names, meter):
    # Precompute finite equations. A single candidate assignment can force
    # values for others (nullaries force their images even before branching).
    facts = []
    pairs = [(_relation(a), _relation(b))] + [(r, b.ops[names[k]]) for k,r in a.ops.items()]
    for r, q in pairs:
        for ix, row in enumerate(product(*(range(d) for d in r[2]))):
            meter.tick()
            facts.append((tuple(zip(r[0], row)), (r[1], r[3][ix]), q))
    return facts


def _find_elements(a, b, sortmap, facts, meter):
    keys = [(s, i) for s, values in a.carriers.items() for i in range(len(values))]

    def assign(forward, used, key, v):
        if key in forward:
            return forward[key] == v
        s, _ = key
        if (s,v) in used:
            return False
        forward[key] = v
        used.add((s,v))
        return True

    def visit(partial, used):
        while True:
            n = len(partial)
            for args, out, q in facts:
                meter.tick()
                if all(k in partial for k in args):
                    if not assign(partial, used, out, op.scalar(q, [partial[k] for k in args])):
                        return None
            if n == len(partial):
                break
        if len(partial) == len(keys):
            return {s:[partial[s,i] for i in range(len(vs))] for s,vs in a.carriers.items()}
        # Fail first: choose the sort with the fewest unused target elements.
        remaining = {}
        for s,i in keys:
            if (s,i) not in partial:
                remaining[s] = remaining.get(s, 0)+1
        key = min((k for k in keys if k not in partial), key=lambda k:(remaining[k[0]],k))
        s = key[0]
        for v in range(len(b.carriers[sortmap[s]])):
            meter.tick()
            new, seen = partial.copy(), used.copy()
            if assign(new, seen, key, v):
                result = visit(new, seen)
                if result is not None:
                    return result
        return None
    return visit({}, set())


def _check_names(m, left, right, label):
    op.require(type(m) is dict and set(m) == set(left) and all(type(v) is str for v in m.values())
               and len(set(m.values())) == len(m) and set(m.values()) == set(right),
               "not a bijection of "+label)


def _check_structure(a, b, sm, om, em, meter):
    _check_names(sm, a.carriers, b.carriers, "sorts")
    _check_names(om, a.ops, b.ops, "operations")
    op.require(type(em) is dict and set(em) == set(a.carriers), "missing carrier maps")
    for s, vals in a.carriers.items():
        images = em[s]
        op.require(type(images) is list and len(images) == len(vals) and
                   all(type(v) is int for v in images) and sorted(images) == list(range(len(b.carriers[sm[s]]))),
                   "carrier map is not a typed bijection")
    def commute(r, q):
        op.require(tuple(sm[s] for s in r[0]) == q[0] and sm[r[1]] == q[1], "signature or argument order changed")
        # Direct mixed-radix evaluation in target order, independent of the
        # partial-equation solver and its search state.
        for idx, row in enumerate(product(*(range(d) for d in r[2]))):
            meter.tick()
            j = 0
            for x,s,d in zip(row,r[0],q[2]):
                j = d*j+em[s][x]
            op.require(em[r[1]][r[3][idx]] == q[3][j], "operation or goal square does not commute")
    commute(_relation(a), _relation(b))
    for name, r in a.ops.items():
        commute(r,b.ops[om[name]])


def _rebind(program, om):
    return {"root":program["root"], "nodes":[({"var":n["var"]} if "var" in n else
                                               {"op":om[n["op"]],"args":list(n["args"])}) for n in program["nodes"]]}


def verify(problem, certificate, *, budget=op.MAX_WORK):
    meter = None
    try:
        meter = op.Meter(budget)
        a, b = _contracts(problem)
        c = certificate
        op.require(type(c) is dict and set(c) == {"kind","source","sorts","operations","elements","target_certificate"}
                   and c["kind"] == TAG and c["source"] == digest(problem), "invalid transport certificate binding")
        _check_structure(a,b,c["sorts"],c["operations"],c["elements"],meter)
        for side, proof in (("source", problem["source_certificate"]), ("target", c["target_certificate"])):
            chk = op.verify(problem[side], proof, budget=meter.limit-meter.used)
            meter.tick(chk["work"])
            op.require(chk["accepted"] and chk["polarity"] == "proof", "invalid "+side+" operator replay: "+str(chk.get("reason","not a proof")))
        op.require(wire(_rebind(problem["source_certificate"]["program"],c["operations"])) ==
                   wire(c["target_certificate"]["program"]),"target program is not exactly the transported source")
        return {"accepted":True,"polarity":"proof","work":meter.used,"scope":SCOPE}
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        return {"accepted":False,"polarity":None,"reason":str(exc),"work":meter.used if meter else 0}


def discover(problem, *, budget=10000):
    meter = None
    try:
        meter = op.Meter(budget)
        a,b = _contracts(problem)
        original = problem["source_certificate"]
        op.require(original["source"] == digest(problem["source"]), "source operator binding mismatch")
        op.program_types(a,original["program"])
        key = digest(problem)
        sort_options = _sort_candidates(a,b)
        for sm in _bijections(sort_options, len(b.carriers), meter):
            option = {s:[t for t,q in b.ops.items() if tuple(sm[k] for k in r[0]) == q[0] and sm[r[1]] == q[1]]
                      for s,r in a.ops.items()}
            for om in _bijections(option, len(b.ops), meter):
                facts = _facts(a,b,om,meter)
                elements = _find_elements(a,b,sm,facts,meter)
                if elements is None:
                    continue
                t = {"kind":op.TAG, "source":digest(problem["target"]), "program":_rebind(original["program"],om)}
                c = {"kind":TAG,"source":key,"sorts":sm,"operations":om,"elements":elements,"target_certificate":t}
                search_work = meter.used
                checked = verify(problem,c,budget=meter.limit-meter.used)
                meter.tick(checked["work"])
                op.require(checked["accepted"],checked.get("reason","replay failed"))
                return {"status":"verified","polarity":"proof","work":meter.used,"search_work":search_work,
                        "replay_work":checked["work"],"certificate":c,"scope":SCOPE,
                        "insight":"Use the source term with the certified primitive renaming; no target term search was run."}
        raise ValueError("no transport found; no claim of target impossibility")
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        return {"status":"open","polarity":None,"certificate":None,"work":meter.used if meter else 0,"reason":str(exc)}
