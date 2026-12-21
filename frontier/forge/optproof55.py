"""Minimum cost of a shared conditional ground-Horn proof. No host calls.

The search and its labels are NOT trusted. The reader below checks an upper
witness plus either a critical-path dual or a cut potential for the lower bound.
"""
from __future__ import annotations

from collections import defaultdict
from heapq import heappop, heappush

from .ir import digest

KIND = "minimum_horn_proof"
BOUNDS = "mra.horn_bounds.v1"
NEG = "mra.horn_nonentailment.v1"
MAX_RULES, MAX_ATOMS, MAX_COST = 512, 256, 10**12
MAX_SETTLED, MAX_OPEN, MAX_REPLAY = 8192, 32768, 2_000_000


def _ident(x):
    return type(x) is str and 0 < len(x) <= 128


def _ids(xs):
    if type(xs) is not list or len(xs) > MAX_ATOMS or not all(map(_ident, xs)) or len(set(xs)) != len(xs):
        raise ValueError("expected distinct bounded atom names")
    return tuple(xs)


def _nat(x):
    return type(x) is int and x >= 0


def _parse(p):
    if (type(p) is not dict or set(p) != {"kind", "hypotheses", "goal", "rules"} or p["kind"] != KIND
            or not _ident(p["goal"]) or type(p["rules"]) is not list or len(p["rules"]) > MAX_RULES):
        raise ValueError("invalid bounded conditional Horn packet")
    hs = _ids(p["hypotheses"])
    atoms, rules = set(hs) | {p["goal"]}, {}
    for row in p["rules"]:
        if type(row) is not dict or set(row) != {"id","premises","conclusion","cost"}:
            raise ValueError("invalid Horn rule fields")
        rid, head, c = row["id"], row["conclusion"], row["cost"]
        if not _ident(rid) or rid in rules or not _ident(head) or not _nat(c) or c > MAX_COST:
            raise ValueError("invalid rule ID, conclusion or cost")
        prem = _ids(row["premises"])
        atoms.update(prem)
        atoms.add(head)
        if len(atoms) > MAX_ATOMS:
            raise ValueError("Horn atom cap")
        rules[rid] = (prem, head, c)
    if len(atoms) > MAX_ATOMS:
        raise ValueError("Horn atom cap")
    return set(hs), p["goal"], rules, sorted(atoms)


def _projection(hs, goal, rules):
    by_head = defaultdict(list)
    for ident, (prem, head, _) in rules.items():
        by_head[head].append((ident, prem))
    seen, todo, relevant = {goal}, [goal], set()
    while todo:
        a = todo.pop()
        if a in hs:
            continue
        for ident, parents in by_head[a]:
            relevant.add(ident)
            for u in parents:
                if u not in seen:
                    seen.add(u)
                    todo.append(u)
    return seen, sorted(relevant)


def _reader(p, cert, *, require_minimum):
    hs, goal, rules, atoms = _parse(p)
    if type(cert) is not dict or cert.get("problem") != digest(p):
        raise ValueError("incorrect original contract")
    if cert.get("kind") == NEG:
        if set(cert) != {"kind","problem","model"}:
            raise ValueError("invalid model fields")
        model = set(_ids(cert["model"]))
        if not hs <= model <= set(atoms) or goal in model:
            raise ValueError("model does not separate goal")
        for prem, head, _ in rules.values():
            if all(a in model for a in prem) and head not in model:
                raise ValueError("purported model violates a supplied rule")
        return {"accepted": True, "polarity":"refutation", "scope":KIND}
    fields = {"kind","problem","steps","cost","lower_bound","potential"}
    if set(cert) not in (fields, fields | {"atom_potential"}) or cert["kind"] != BOUNDS:
        raise ValueError("invalid Horn receipt")
    steps, ub, lb = cert["steps"], cert["cost"], cert["lower_bound"]
    if not (_nat(ub) and _nat(lb) and lb <= ub) or type(steps) is not list or len(steps) > len(atoms):
        raise ValueError("invalid primal or dual values")
    proven, total = set(hs), 0
    for ident in steps:
        if not _ident(ident) or ident not in rules:
            raise ValueError("unknown primitive assumption")
        prem, head, c = rules[ident]
        if head in proven or not all(x in proven for x in prem):
            raise ValueError("forward proof cites a missing premise or repeats a head")
        proven.add(head)
        total += c
    if goal not in proven or total != ub:
        raise ValueError("incorrect conclusion or cost")
    # A dual over atoms gives a lower bound on the cost of every proof prefix,
    # including shared proofs. Assumed facts have value zero.
    if "atom_potential" in cert:
        w = cert["atom_potential"]
        if type(w) is not dict or not set(w) <= set(atoms) or cert["potential"] != []:
            raise ValueError("invalid atom potential")
        if any(not _nat(n) or n > ub for n in w.values()) or any(w.get(a, 0) != 0 for a in hs):
            raise ValueError("invalid atom weights")
        if w.get(goal, 0) != lb or any(w.get(v, 0) > c + max((w.get(u, 0) for u in q), default=0)
                                        for q, v, c in rules.values()):
            raise ValueError("invalid critical-path lower bound")
    else:
        # State coordinates use the backward cone. Non-cone steps project to
        # no change; projecting away premise bits only grants MORE transitions.
        # This intentionally checks all projected original rules, independently
        # of search queue, incumbent, and search-rule enablement.
        selected, _ = _projection(hs, goal, rules)
        bits = {a:1<<i for i,a in enumerate(sorted(selected))}
        initial = sum(bits[a] for a in hs & selected)
        goal_bit, full = bits[goal], (1 << len(bits)) - 1
        edges = [(sum(bits.get(a, 0) for a in q), bits[v], c)
                 for q,v,c in rules.values() if v in bits and v not in hs]
        rows = cert["potential"]
        if (type(rows) is not list or len(rows) > MAX_SETTLED or
                len(rows)*max(1,len(edges)) > MAX_REPLAY):
            raise ValueError("state potential exceeds checker limits")
        d = {}
        for row in rows:
            if type(row) is not list or len(row) != 2:
                raise ValueError("invalid state entry")
            state, w = row
            if (not _nat(state) or state > full or state & initial != initial or state & goal_bit or
                     state in d or not _nat(w) or w >= lb):
                raise ValueError("invalid sparse state potential")
            d[state] = w
        if d.get(initial, lb) != 0:
            raise ValueError("nonzero initial potential")
        for state,val in d.items():
            for need,head,c in edges:
                if state & need == need and not state & head and d.get(state | head, lb) > val+c:
                    raise ValueError("dual inequality violated")
    exact = ub == lb
    if require_minimum and not exact:
        raise ValueError("valid bounds are not optimality")
    return {"accepted": True, "polarity": "proof" if exact else "partial", "scope":KIND,
            "cost":ub,"lower_bound":lb,"optimal":exact}


def verify_bounds(problem, certificate):
    try:
        return _reader(problem, certificate, require_minimum=False)
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return {"accepted":False, "scope":KIND}


def verify(problem, certificate):
    """True proof polarity is reserved for a matching primal and dual."""
    try:
        return _reader(problem, certificate, require_minimum=True)
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return {"accepted":False, "scope":KIND}


def discover(problem, *, budget=10000):
    """Budget charges one rule during setup and one edge scan per popped state.

    Input parsing, fixed-width index construction and certificate checking are
    outside the search tariff. The hard shape limits bound this overhead.
    """
    hs, goal, rules, atoms = _parse(problem)
    if not _nat(budget):
        raise ValueError("budget must be a nonnegative integer")
    selected, rel = _projection(hs, goal, rules)
    bits = {a:1 << i for i,a in enumerate(sorted(selected))}
    initial = sum(bits[a] for a in selected & hs)
    target, digest0 = bits[goal], digest(problem)
    edges = [(sum(bits[x] for x in rules[i][0]), bits[rules[i][1]], rules[i][2], i) for i in rel]
    work = expanded = generated = 0

    def result(status, cert, reason, partial=None):
        b = cert if cert and cert["kind"] == BOUNDS else partial
        return {"status":status, "certificate":cert, "incumbent":partial, "cost":b["cost"] if b else None,
                "lower_bound":b["lower_bound"] if b else None, "optimal":bool(b and b["cost"] == b["lower_bound"]),
                "work":work, "expanded_states":expanded, "generated_states":generated,
                "backward_pruned_rules":len(rules)-len(rel), "reason":reason}

    def receipt(trace, lb, pot, atom=None):
        d = {"kind":BOUNDS, "problem":digest0, "steps":trace,
             "cost":sum(rules[i][2] for i in trace), "lower_bound":lb, "potential":pot}
        if atom is not None:
            d["atom_potential"] = atom
        return d

    if initial & target:
        return result("verified", receipt([], 0, []), "goal is an original hypothesis")
    if budget < max(1,len(rel)):
        return result("open", None, "insufficient rule-setup budget")
    work += max(1,len(rel))
    # A label-setting pass computes the minimum maximum-branch cost of derivation
    # trees. A cheapest branch need not give a cheapest shared DAG. We extract
    # both an upper witness and a replayable lower certificate from the labels.
    waiting, left, heap, value, source, order = defaultdict(list), {}, [], {}, {}, []
    for a in hs & selected:
        heappush(heap,(0,a,""))
    for i in rel:
        q, h, c = rules[i]
        left[i] = len(q)
        for a in q:
            waiting[a].append(i)
        if not q:
            heappush(heap,(c,h,i))
    while heap:
        distance, a, i = heappop(heap)
        if a in value:
            continue
        value[a], source[a] = distance, i
        order.append(a)
        for j in waiting[a]:
            left[j] -= 1
            if not left[j]:
                _, v, c = rules[j]
                heappush(heap,(distance+c,v,j))
    if goal not in source:
        # All atoms outside the cone may be set TRUE: there is no outside
        # premise of a relevant rule headed by a non-hypothesis in the cone.
        model = sorted((set(atoms) - selected) | set(source))
        return result("refuted", {"kind":NEG, "problem":digest0, "model":model}, "checked separating Horn model")
    needed, stack = set(), [goal]
    while stack:
        a = stack.pop()
        if a in needed or a in hs:
            continue
        needed.add(a)
        stack.extend(rules[source[a]][0])
    trace = [source[a] for a in order if a in needed]
    upper = sum(rules[i][2] for i in trace)
    branch_lb = value[goal]
    def crit():
        w = {a:min(value.get(a,upper),upper) for a in selected if a not in hs}
        return receipt(trace,branch_lb,[], {a:v for a,v in w.items() if v})
    if upper == branch_lb:
        return result("verified", crit(), "proof and critical-path lower certificate agree")

    # Dijkstra in the finite monotone knowledge-state graph. Every step adds a
    # genuinely new atom: no circular self-support; a reused conclusion is free.
    hp, best, finalized, parent = [(0,initial)], {initial:0}, {}, {}
    generated = 1
    cut, reason = 0, "search exhausted"
    statecap = min(MAX_SETTLED, MAX_REPLAY//max(1,len(edges)))
    perstate = max(1,len(edges))
    while hp:
        cost, s = heappop(hp)
        if best[s] != cost or s in finalized:
            continue
        cut = min(cost,upper)
        if cost >= upper:
            break
        if s & target:
            seq = []
            while s != initial:
                s,j = parent[s]
                seq.append(j)
            trace, upper, cut = list(reversed(seq)), cost, cost
            break
        if work+perstate > budget or len(finalized) >= statecap or len(best)+len(edges) > MAX_OPEN:
            reason = "budget or state cap: lower and upper bounds only"
            break
        work += perstate
        finalized[s] = cost
        expanded += 1
        for need, bit, c, j in edges:
            if s & bit or need & s != need:
                continue
            t, nd = s | bit, cost+c
            if nd >= upper or nd >= best.get(t,upper):
                continue
            best[t], parent[t] = nd, (s,j)
            heappush(hp,(nd,t))
        generated = len(best)
    else:
        cut = upper
    if cut < branch_lb:
        cert = crit()
    else:
        cert = receipt(trace,cut,[[s,c] for s,c in finalized.items() if c < cut])
    if cert["lower_bound"] == upper:
        return result("verified",cert,"matching feasible proof and certified lower bound")
    return result("open",None,reason,cert)
