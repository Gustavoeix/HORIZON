"""Verified *conditional* reasoning bottlenecks in finite positive Horn portfolios.

A gap is a possible extra premise, never a fact. A cut removes permission
to assume its gaps, not the ability to derive them from the original rules.
Enumeration is projected onto the backward cone; the reader does not trust
that projection and checks both boundary witnesses against ALL original rules.
"""
from __future__ import annotations

from collections import defaultdict, deque
from .ir import digest

KIND = "reasoning_bottleneck"
RECEIPT = "mra.horn_gap_boundary.v1"
MAX_GAPS, MAX_ATOMS, MAX_RULES = 10, 96, 96
_SCOPE = "conditional Horn derivability within the declared rules and candidate gaps"


def _require(ok, text):
    if not ok:
        raise ValueError(text)


def _id(v):
    return type(v) is str and 0 < len(v) <= 96


def _ids(xs, cap, desc):
    _require(type(xs) is list and len(xs) <= cap and all(_id(s) for s in xs)
             and len(set(xs)) == len(xs), desc)
    return tuple(xs)


def _parse(p):
    _require(type(p) is dict and set(p) == {"kind","hypotheses","rules","goal","gaps"}
             and p["kind"] == KIND and _id(p["goal"]), "invalid Horn diagnosis packet")
    h = set(_ids(p["hypotheses"], MAX_ATOMS, "invalid hypotheses"))
    g = tuple(sorted(_ids(p["gaps"], MAX_GAPS, "invalid candidate gaps")))
    _require(h.isdisjoint(g), "a declared gap cannot simultaneously be a base hypothesis")
    rr = p["rules"]
    _require(type(rr) is list and len(rr) <= MAX_RULES, "invalid rules")
    rules, atoms = {}, h | set(g) | {p["goal"]}
    for r in rr:
        _require(type(r) is dict and set(r) == {"id","premises","conclusion"}, "invalid rule fields")
        rid, head = r["id"], r["conclusion"]
        _require(_id(rid) and rid not in rules and _id(head), "invalid rule name/head")
        prem = _ids(r["premises"], MAX_ATOMS, "invalid rule premises")
        rules[rid] = prem, head
        atoms.update(prem)
        atoms.add(head)
    _require(len(atoms) <= MAX_ATOMS, "too many atoms")
    return h, g, p["goal"], rules, atoms


def _names(mask, keys):
    return [x for i,x in enumerate(keys) if mask & (1 << i)]


def _bits(mask):
    while mask:
        v = mask & -mask
        yield v
        mask ^= v


class _Limit(Exception):
    pass


def _summary(gaps, rr, cc):
    rs = sorted((list(x) for x in rr), key=lambda x:(len(x),x))
    cs = sorted((list(x) for x in cc), key=lambda x:(len(x),x))
    state = "unreachable_even_with_all_gaps" if not rs else (
        "already_entailed" if rs == [[]] else "repairable")
    used = {v for row in rs for v in row}
    needed = {row[0] for row in cs if len(row)==1}
    return {"state":state, "repairs":rs, "cuts":cs, "mandatory":sorted(needed),
            "optional":sorted(used-needed), "irrelevant":sorted(set(gaps)-used),
            "scope":_SCOPE}


def discover(problem, *, budget=10000):
    """Return a complete boundary or 'open' with NO partial certification.

    Search tariff: backward-cone rule/premise visits, subset decisions,
    predecessor tests and fired/inspected projected rules or premises. Input
    validation, fixed-cap indexing, output materialization and independent
    certificate reading have separate bounds; work is not wall time or tokens.
    """
    h, gaps, goal, rules, atoms = _parse(problem)
    _require(type(budget) is int and budget >= 0, "invalid logical budget")
    work = 0
    def tick(n=1):
        nonlocal work
        if n > budget-work:
            work = budget
            raise _Limit()
        work += n
    by_head = defaultdict(list)
    for i,(_,a) in rules.items():
        by_head[a].append(i)
    try:
        tick()
        cone, todo, projected = {goal}, [goal], {}
        while todo:
            a = todo.pop()
            if a in h:
                continue
            for rid in sorted(by_head.get(a,())):
                ps,_ = rules[rid]
                tick(1+len(ps))
                projected[rid] = rules[rid]
                for q in ps:
                    if q not in cone:
                        cone.add(q)
                        todo.append(q)
        outside = atoms-cone
        gg = tuple(x for x in gaps if x in cone)
        allbits = (1 << len(gg))-1
        triggers, roots = defaultdict(list), []
        for i,(ps,a) in sorted(projected.items()):
            for q in ps:
                triggers[q].append(i)
            if not ps:
                roots.append(i)

        def closure(mask):
            start = (h & cone) | set(_names(mask, gg))
            queue = deque(sorted(start))
            parents, trace = {}, []
            left = {}
            def infer(i):
                v = projected[i][1]
                if v not in start:
                    start.add(v)
                    parents[v]=i
                    trace.append(i)
                    queue.append(v)
            for i in roots:
                tick()
                infer(i)
            while queue and goal not in start:
                src = queue.popleft()
                for i in triggers[src]:
                    tick()
                    left[i] = left.get(i,len(projected[i][0]))-1
                    if left[i] == 0:
                        infer(i)
            if goal not in start:
                # All outside atoms may be true: any rule with non-base head
                # in the cone has ALL its premises in the cone.
                return False, sorted(start | outside)
            used, stack = set(), [goal]
            while stack:
                i=parents.get(stack.pop())
                if i is not None and i not in used:
                    tick()
                    used.add(i)
                    stack.extend(projected[i][0])
            return True, [i for i in trace if i in used]

        success, failures = {}, {}
        ok, first = closure(0)
        if ok:
            success[0] = first
        else:
            okmax, last = closure(allbits) if allbits else (False,first)
            if not okmax:
                failures[0] = last   # empty unavailable set suffices
            else:
                yes=bytearray(allbits+1)
                witnesses={0:first}
                for m in range(1,allbits+1):
                    tick()
                    inherited=False
                    for bit in _bits(m):
                        tick()
                        if yes[m^bit]:
                            inherited=True
                            break
                    if inherited:
                        yes[m]=1
                        continue
                    ans, w = (True,last) if m==allbits else closure(m)
                    if ans:
                        yes[m]=1
                        success[m]=w
                    else:
                        witnesses[m]=w
                for m,w in witnesses.items():
                    tick()
                    blocked=allbits^m
                    for bit in _bits(blocked):
                        tick()
                        if not yes[m|bit]:
                            break
                    else:
                        failures[blocked]=w
        rr=[{"gaps":_names(m,gg),"steps":w} for m,w in sorted(success.items())]
        cc=[{"gaps":_names(m,gg),"model":w} for m,w in sorted(failures.items())]
        cert={"kind":RECEIPT,"problem":digest(problem),"repairs":rr,"cuts":cc}
        replay=verify(problem,cert)
        _require(replay["accepted"], "internal boundary replay failed")
        return {"status":"verified","work":work,"certificate":cert,"diagnosis":replay["diagnosis"],
                "reason":"exact diagnosis of the supplied portfolio; gaps are not facts"}
    except _Limit:
        return {"status":"open","work":work,"certificate":None,"diagnosis":None,
                "reason":"logical work limit before complete gap-boundary diagnosis"}


def analyze(problem, *, budget=10000):
    return discover(problem,budget=budget)


def verify(problem, certificate):
    """Independent boundary reader: derivations, models and exhaustive coverage.

    For each minimal repair: replay an original derivation from H plus just that
    repair. For each cut: the countermodel contains H and EVERY non-cut gap.
    All powerset points must have exactly one polarity. The two antichains
    must be irredundant. No call to search, its cone or its agenda is made.
    """
    try:
        h,gaps,goal,rules,atoms=_parse(problem)
        c=certificate
        _require(type(c) is dict and set(c)=={"kind","problem","repairs","cuts"} and
                 c["kind"]==RECEIPT and c["problem"]==digest(problem), "contract mismatch")
        index={x:1 << i for i,x in enumerate(gaps)}
        size=1 << len(gaps)
        keys={"repairs":"steps","cuts":"model"}
        boundaries={}
        masks={}
        for kind,field in keys.items():
            rows=c[kind]
            _require(type(rows) is list and len(rows)<=size, "invalid portfolio boundary")
            subsets={}
            for r in rows:
                _require(type(r) is dict and set(r)=={"gaps",field}, "invalid witness fields")
                gs=_ids(r["gaps"],len(gaps),"invalid gap set")
                _require(set(gs)<=set(gaps),"foreign gap")
                n=sum(index[x] for x in gs)
                _require(n not in subsets,"duplicate boundary")
                subsets[n]=sorted(gs)
                if kind=="repairs":
                    facts=h|set(gs)
                    for i in _ids(r[field],len(atoms),"invalid derivation"):
                        _require(i in rules,"unknown rule")
                        ps,head=rules[i]
                        _require(head not in facts and all(x in facts for x in ps), "invalid derivation")
                        facts.add(head)
                    _require(goal in facts,"no goal derivation")
                else:
                    model=set(_ids(r[field],len(atoms),"invalid separating model"))
                    _require(model<=atoms and (h | (set(gaps)-set(gs)))<=model and goal not in model,
                             "model does not separate the required hypotheses")
                    _require(all(a in model or not all(p in model for p in ps)
                                 for ps,a in rules.values()),"model violates original rule")
            # Exact upward membership via subset DP; also proves antichain
            # minimality locally: immediate deletion of any bit must leave it.
            up=bytearray(size)
            for m in range(size):
                contained=any(up[m^v] for v in _bits(m))
                _require(not (contained and m in subsets),"redundant boundary member")
                up[m]=int(contained or m in subsets)
            masks[kind]=up
            boundaries[kind]=list(subsets.values())
        full=size-1
        _require(all(masks["repairs"][s]+masks["cuts"][full^s]==1 for s in range(size)),
                 "boundary does not partition all gap assignments")
        return {"accepted":True,"polarity":"proof","scope":KIND,
                "diagnosis":_summary(gaps,boundaries["repairs"],boundaries["cuts"])}
    except (ValueError,TypeError,KeyError):
        return {"accepted":False,"scope":KIND}
