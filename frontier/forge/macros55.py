"""Mine checked, alpha-renamable subproofs in finite positive Horn derivations.

The caller supplies *conditional* ground rules. A macro is syntax, not an
additional axiom: its instantiation expands only to uniquely identified
original rules, and the checker never trusts the miner's proof or accounting.
"""
from collections import defaultdict, deque
from .ir import digest, wire

KIND = "proof_macro_synthesis"
TAG = "checked_horn_macro.v1"
APPLY_KIND = "proof_macro_application"
APPLY_TAG = "checked_horn_macro_application.v1"
SCOPE = "macro compression of proofs conditional on the supplied finite positive Horn theory"
ERR = (TypeError, ValueError, KeyError, IndexError, ArithmeticError, RecursionError)


def _ok(test, message):
    if not test:
        raise ValueError(message)


def _name(x):
    return type(x) is str and 0 < len(x) <= 96


def _names(seq, cap):
    return (type(seq) is list and len(seq) <= cap and all(_name(x) for x in seq)
            and len(set(seq)) == len(seq))


def _integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def _parse(p):
    key = digest(p)
    required = {"kind", "hypotheses", "rules"}
    _ok(type(p) is dict and p.get("kind") == KIND and required <= p.keys() <=
        required | {"goal", "goals", "traces", "max_span"}, "not a macro problem")
    _ok(("goal" in p) != ("goals" in p), "supply goal or goals")
    goals = p.get("goals", [p.get("goal")])
    _ok(_names(goals, 64) and goals, "need distinct goals")
    _ok(_names(p["hypotheses"], 2048), "invalid hypotheses")
    hypotheses = set(p["hypotheses"])
    span = p.get("max_span", 6)
    _ok(_integer(span, 2, 12), "max_span must be between 2 and 12")
    _ok(type(p["rules"]) is list and len(p["rules"]) <= 4096, "rule limit")
    rules, index = {}, {}
    for r in p["rules"]:
        _ok(type(r) is dict and {"id", "premises", "conclusion"} <= r.keys() <=
            {"id", "premises", "conclusion", "cost"}, "malformed rule")
        ident, b, h, c = r["id"], r["premises"], r["conclusion"], r.get("cost", 1)
        _ok(_name(ident) and ident not in rules and _names(b, 32) and _name(h) and
            _integer(c, 0, 10**9), "invalid rule fields")
        rules[ident] = (tuple(b), h, c)
        sig = (frozenset(b), h)
        index[sig] = None if sig in index else ident  # never substitute a differently priced duplicate
    src = p.get("traces")
    if "traces" in p:
        _ok(type(src) is list and len(src) == len(goals), "one original trace per goal")
        for g, t in zip(goals, src):
            _ok(type(t) is dict and set(t) == {"goal", "steps"} and t["goal"] == g and
                _names(t["steps"], 512), "trace must name the corresponding goal and original rule IDs")
        _ok(sum(len(t["steps"]) for t in src) <= 4096, "total trace limit")
    return key, goals, hypotheses, rules, index, span, src


def _validate_trace(steps, goal, hypotheses, rules):
    """Premise order, no circular/redundant introduction and no padding."""
    _ok(_names(steps, 512), "invalid trace steps")
    seen = set(hypotheses)
    for ident in steps:
        _ok(ident in rules, "unknown primitive rule")
        body, head, _ = rules[ident]
        _ok(head not in seen and seen.issuperset(body), "non-fresh conclusion or unjustified rule")
        seen.add(head)
    _ok(goal in seen, "goal not proved")
    need = {goal}
    for ident in reversed(steps):
        body, head, _ = rules[ident]
        _ok(head in need, "padding or disconnected source steps")
        need.remove(head)
        need.update(body)
    _ok(need <= hypotheses, "open proof obligations")


def _produce(goals, hypotheses, rules, tick):
    watch = defaultdict(list)
    missing = {}
    for ident, (body, _, _) in rules.items():
        tick()
        missing[ident] = len(set(body) - hypotheses)
        for x in body:
            if x not in hypotheses:
                watch[x].append(ident)
    ready = deque(k for k in rules if not missing[k])
    seen = set(hypotheses); producer = {}; topo = []
    while ready and not set(goals) <= seen:
        tick(); ident = ready.popleft()
        _, head, _ = rules[ident]
        if head in seen:
            continue
        seen.add(head); producer[head] = ident; topo.append(ident)
        for k in watch[head]:
            tick()
            missing[k] -= 1
            if not missing[k]:
                ready.append(k)
    _ok(set(goals) <= seen, "a requested goal has no forward proof")
    traces = []
    for g in goals:
        todo = [g]; used = set()
        while todo:
            tick(); atom = todo.pop()
            k = producer.get(atom)
            if k is not None and k not in used:
                used.add(k); todo.extend(rules[k][0])
        steps = [k for k in topo if k in used]
        _ok(len(steps) <= 512, "generated proof exceeds trace limit")
        traces.append(steps)
    _ok(sum(map(len, traces)) <= 4096, "generated tapes exceed total limit")
    return traces


def _window(steps, start, stop, last_use, rules, index):
    """Single-export connected AND-DAG region. Never hide a premise of a later consumer."""
    segment = steps[start:stop]
    need = {rules[segment[-1]][1]}
    for ident in reversed(segment):
        body, head, _ = rules[ident]
        if head not in need or (ident != segment[-1] and last_use.get(head, -1) >= stop):
            return None
        if index.get((frozenset(body), head)) != ident:
            return None
        need.remove(head); need.update(body)
    slots = {}; pattern = []
    def slot(atom):
        if atom not in slots:
            slots[atom] = len(slots)
        return slots[atom]
    for ident in segment:
        b, h, _ = rules[ident]
        pattern.append((tuple(slot(a) for a in b), slot(h)))
    return tuple(pattern), tuple(slots)


def _schema(pattern):
    shapes = [[list(body), head] for body, head in pattern]
    produced = set(); params = []
    for body, head in pattern:
        for x in body:
            if x not in produced and x not in params:
                params.append(x)
        produced.add(head)
    return {"arguments": params, "result": pattern[-1][1], "steps": shapes}


def _schema_check(template, span):
    _ok(type(template) is dict and set(template) == {"arguments", "result", "steps"},
        "invalid operator contract")
    steps = template["steps"]
    _ok(type(steps) is list and 2 <= len(steps) <= span, "invalid operator length")
    seen = set(); produced = set(); params = []
    for row in steps:
        _ok(type(row) is list and len(row) == 2, "invalid schema instruction")
        body, head = row
        _ok(type(body) is list and len(body) <= 32 and
            all(_integer(x, 0, 395) for x in body) and len(set(body)) == len(body)
            and _integer(head, 0, 395) and head not in produced and head not in params
            and head not in body, "cyclic or captured schema")
        for x in body:
            if x not in produced and x not in params:
                params.append(x)
        for x in body + [head]:
            if x not in seen:
                _ok(x == len(seen), "noncanonical slot introduction")
                seen.add(x)
        produced.add(head)
    _ok(type(template["arguments"]) is list and all(type(x) is int for x in template["arguments"])
        and params == template["arguments"] and type(template["result"]) is int
        and template["result"] == steps[-1][1], "wrong operator interface")
    needed = {steps[-1][1]}
    for body, head in reversed(steps):
        _ok(head in needed, "unused schema instruction")
        needed.remove(head); needed.update(body)
    _ok(needed == set(params), "incorrect operator guards")
    return len(seen)


def _expand(template, arity, binding, visible, used, index):
    _ok(_names(binding, 396) and len(binding) == arity, "alpha-renaming must be total and injective")
    entry = {binding[x] for x in template["arguments"]}
    _ok(entry <= visible, "operator guard not established")
    local = set(entry); ids = []
    for body, head in template["steps"]:
        premises = frozenset(binding[i] for i in body); conclusion = binding[head]
        _ok(premises <= local and conclusion not in used and conclusion not in local,
            "non-fresh auxiliary or unjustified local step")
        ident = index.get((premises, conclusion))
        _ok(ident is not None, "no unique original rule supports this instance")
        ids.append(ident); local.add(conclusion)
    return ids


def instantiate(problem, template, binding, established):
    """Check a candidate instantiation *conditional on* explicitly named entry facts.

    This helper does not prove that the caller established them. Embedded proof
    replay below computes established facts from the original hypotheses.
    """
    try:
        _, _, _, rules, index, span, _ = _parse(problem)
        wire(template); wire(binding)
        arity = _schema_check(template, span)
        _ok(_names(established, 8192), "invalid entry facts")
        hs = set(established)
        ids = _expand(template, arity, binding, hs, hs, index)
        return {"accepted":True, "conditional_on":[binding[i] for i in template["arguments"]],
                "conclusion":binding[template["result"]], "steps":ids,
                "primitive_cost":sum(rules[k][2] for k in ids)}
    except ERR as exc:
        return {"accepted":False, "reason":str(exc)[:160]}


def _check(frame, certificate):
    key, goals, facts, rules, index, span, src = frame
    wire(certificate)
    c = certificate
    _ok(type(c) is dict and set(c) == {"kind", "problem", "operator", "tapes"}
        and c["kind"] == TAG and c["problem"] == key, "wrong original problem or certificate type")
    template = c["operator"]; arity = _schema_check(template, span)
    tapes = c["tapes"]
    _ok(type(tapes) is list and len(tapes) == len(goals), "missing goal tapes")
    calls = count = items = cost = 0; expansions = []; groundings = set()
    for i, (goal, tape) in enumerate(zip(goals, tapes)):
        visible = set(facts); used = set(facts); expanded = []
        _ok(type(tape) is list and len(tape) <= 512, "tape limit")
        for entry in tape:
            items += 1
            if type(entry) is str:
                _ok(entry in rules, "unknown primitive")
                body, head, _ = rules[entry]
                _ok(set(body) <= visible and head not in used, "missing exposed premise or non-fresh head")
                ids = [entry]; visible.add(head)
            else:
                _ok(type(entry) is dict and set(entry) == {"apply"}, "invalid macro application")
                binding = entry["apply"]
                ids = _expand(template, arity, binding, visible, used, index)
                head = binding[template["result"]]; visible.add(head)
                groundings.add(tuple(binding)); calls += 1
            used.update(rules[k][1] for k in ids); expanded.extend(ids)
            _ok(len(expanded) <= 512 and count + len(expanded) <= 4096, "expanded tape limit")
        _ok(goal in visible, "requested result is hidden or unproved")
        _validate_trace(expanded, goal, facts, rules)
        if src is not None:
            _ok(expanded == src[i]["steps"], "macro changed the original tape")
        expansions.append(expanded); count += len(expanded); cost += sum(rules[k][2] for k in expanded)
    _ok(calls >= 2 and len(groundings) >= 2, "reuse requires two genuinely distinct ground instances")
    schema_len = len(template["steps"]); saved = count - items
    return {"scope":SCOPE, "goals":len(goals), "macro_calls":calls,
            "distinct_groundings":len(groundings), "primitive_steps_before":count,
            "primitive_steps_replayed":count, "primitive_cost_replayed":cost,
            "presentation_steps":items, "presentation_steps_saved":saved,
            "one_time_definition_steps":schema_len, "net_presentation_steps_saved":saved - schema_len,
            "break_even_calls":(schema_len + schema_len - 2) // (schema_len - 1),
            "original_tapes_json_bytes":len(wire(expansions)),
            "macro_plus_tapes_json_bytes":len(wire([template, tapes])),
            "host_tokens":None}


def verify(problem, certificate):
    if type(problem) is dict and problem.get("kind") == APPLY_KIND:
        return _verify_application(problem, certificate)
    try:
        return {"accepted":True, "polarity":"proof", **_check(_parse(problem), certificate)}
    except ERR as exc:
        return {"accepted":False, "reason":str(exc)[:160]}


def discover(problem, *, budget=10000):
    """Rank observed templates by amortized presentation steps, then by gross savings.

    Fix input premise and proof order; no global optimum over all compressions is
    implied. Units: one per source check, index/agenda/dependency event, candidate
    window, or candidate placement inspected. Verification costs reported separately.
    """
    if type(problem) is dict and problem.get("kind") == APPLY_KIND:
        return _apply_search(problem, budget=budget)
    work = 0
    def tick():
        nonlocal work
        _ok(work < budget, "macro discovery budget exhausted")
        work += 1
    try:
        _ok(_integer(budget, 0, 1000000), "invalid macro budget")
        frame = _parse(problem)
        key, goals, facts, rules, index, span, src = frame
        raw = _produce(goals, facts, rules, tick) if src is None else [t["steps"] for t in src]
        windows = defaultdict(list)
        stored_slots = 0
        for j, (g, tape) in enumerate(zip(goals, raw)):
            for _ in tape: tick()
            _validate_trace(tape, g, facts, rules)
            last = {x:i for i,k in enumerate(tape) for x in rules[k][0]}
            for a in range(len(tape)):
                for n in range(2, min(span, len(tape)-a) + 1):
                    tick()
                    w = _window(tape, a, a+n, last, rules, index)
                    if w:
                        pattern, binding = w
                        stored_slots += len(binding)
                        _ok(stored_slots <= 250000, "macro candidate memory limit")
                        windows[pattern].append((j,a,binding))
        best = None; best_score = None; picks = None
        for pattern, matches in windows.items():
            if len(matches) < 2: continue
            selected = []; next_free = defaultdict(int); length = len(pattern)
            for j, a, binding in matches:
                tick()
                if a >= next_free[j]:
                    selected.append((j,a,binding)); next_free[j] = a + length
            if len({b for _, _, b in selected}) < 2: continue
            score = (len(selected)*(length-1)-length, len(selected)*(length-1), -length)
            if best_score is None or score > best_score:
                best, best_score, picks = pattern, score, selected
        _ok(best is not None, "no repeated, distinct, single-export subproofs in this window grammar")
        by_pos = {(j,a):b for j,a,b in picks}
        packed = []
        for j,tape in enumerate(raw):
            a = 0; out = []
            while a < len(tape):
                b = by_pos.get((j,a))
                if b is None:
                    out.append(tape[a]); a += 1
                else:
                    out.append({"apply":list(b)}); a += len(best)
            packed.append(out)
        cert = {"kind":TAG, "problem":key, "operator":_schema(best), "tapes":packed}
        metrics = _check(frame, cert)
        return {"status":"verified", "work":work, "certificate":cert, "metrics":metrics, "scope":SCOPE}
    except ERR as exc:
        return {"status":"open", "work":work, "certificate":None, "reason":str(exc)[:160]}


def _application_frame(p):
    _ok(type(p) is dict and set(p) == {"kind","hypotheses","rules","goal","operator"}
        and p["kind"] == APPLY_KIND, "invalid transfer problem")
    key = digest(p)
    base = {k:p[k] for k in ("rules","goal","hypotheses")}
    base.update(kind=KIND, max_span=12)
    _, _, facts, rules, index, _, _ = _parse(base)
    op = p["operator"]
    return key, facts, rules, index, op, _schema_check(op, 12)


def _verify_application(p, cert):
    try:
        wire(cert)
        key, facts, rules, index, op, arity = _application_frame(p)
        _ok(type(cert) is dict and set(cert) == {"kind","problem","binding"}
            and cert["kind"] == APPLY_TAG and cert["problem"] == key, "wrong macro application")
        b = cert["binding"]
        ids = _expand(op, arity, b, facts, facts, index)
        _ok(b[op["result"]] == p["goal"], "wrong original target")
        _validate_trace(ids, p["goal"], facts, rules)
        return {"accepted":True,"polarity":"proof","scope":SCOPE,"steps":ids,
                "conditional_on":[b[i] for i in op["arguments"]],
                "conclusion":p["goal"], "primitive_cost_replayed":sum(rules[k][2] for k in ids),
                "primitive_steps_replayed":len(ids), "presentation_steps":1}
    except ERR as exc:
        return {"accepted":False,"reason":str(exc)[:160]}


def _apply_search(p, *, budget):
    """Instantiate a learned operator on a new goal; no target proof, hidden
    binding, or caller-supplied candidate intermediary is required. Order of
    premises may change; conjunction is unordered in this ground grammar."""
    work = 0
    def tick():
        nonlocal work
        _ok(work < budget, "application work budget exhausted")
        work += 1
    try:
        _ok(_integer(budget,0,1000000), "invalid application budget")
        key, facts, rules, index, op, arity = _application_frame(p)
        original = op["steps"]; guards = set(op["arguments"]); goal = p["goal"]
        by_head = defaultdict(list)
        for ident, (body,h,_) in rules.items():
            tick()
            if index[(frozenset(body),h)] == ident:
                by_head[(h,len(body))].append(body)
        binding = {op["result"]:goal}; taken = {goal}
        def visit(i):
            tick()
            if i < 0:
                return [binding[x] for x in range(arity)]
            b, head = original[i]
            if head not in binding or binding[head] in facts:
                return None
            for body in by_head.get((binding[head], len(b)), ()):
                tick()
                if not all(binding[s] in body for s in b if s in binding):
                    continue
                # Predetermined slots cost no fictitious permutations.
                pending = [s for s in b if s not in binding]
                available = [a for a in body if a not in taken]
                if len(pending) != len(available):
                    continue
                def match(j):
                    if j == len(pending):
                        return visit(i-1)
                    s = pending[j]
                    for a in available:
                        tick()
                        if a in taken or (s in guards) != (a in facts):
                            continue
                        binding[s] = a; taken.add(a)
                        answer = match(j+1)
                        taken.remove(a); del binding[s]
                        if answer is not None:
                            return answer
                    return None
                answer = match(0)
                if answer is not None:
                    return answer
            return None
        answer = visit(len(original)-1)
        _ok(answer is not None, "no supported instance of this operator found")
        cert = {"kind":APPLY_TAG,"problem":key,"binding":answer}
        v = _verify_application(p,cert)
        _ok(v["accepted"], "new goal failed primitive replay")
        return {"status":"verified","certificate":cert,"work":work,
                "metrics":{k:v[k] for k in ("primitive_cost_replayed","primitive_steps_replayed","presentation_steps")},
                "steps":v["steps"],"insight":{"premises":v["conditional_on"],"conclusion":goal},
                "scope":SCOPE}
    except ERR as exc:
        return {"status":"open","certificate":None,"work":work,"reason":str(exc)[:160]}
