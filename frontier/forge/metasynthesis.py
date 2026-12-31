"""Compile schematic inferences into reusable witness constructors.

All vocabulary, including the syntax of objects, is local to the problem.
The only logical interface is application of positive universal implications.
Question marks in the goal request existential witnesses. No code is loaded.
"""
from collections import defaultdict
from dataclasses import dataclass
from .logic import Fuel, Limit, need


KIND = "metasynthesis"
SCOPE = "Existential consequence conditional on the supplied ground facts and universal rules."
ERRORS = (ValueError, TypeError, KeyError, IndexError, RecursionError)


def _var(x):
    return type(x) is str and x.startswith("?")


def _vars(x):
    if type(x) is tuple:
        return set().union(*(_vars(y) for y in x[1:]))
    return {x} if _var(x) else set()


def _map(x, env):
    if type(x) is tuple:
        return (x[0], *(_map(y, env) for y in x[1:]))
    return env.get(x, x)


def _size(x):
    return 1 + sum(map(_size, x[1:])) if type(x) is tuple else 1


def _bounded(x):
    todo, n = [(x, 0)], 0
    while todo:
        t, d = todo.pop()
        n += 1
        if n > 128 or d > 16:
            raise Limit("object size")
        if type(t) is tuple:
            todo.extend((v, d+1) for v in t[1:])
    return x


def _name(x):
    return type(x) is str and 0 < len(x) <= 80 and x != "?"


@dataclass(frozen=True)
class Rule:
    body: tuple
    head: tuple

    def variables(self):
        return set().union(*map(_vars, self.body))

    def apply(self, env):
        return Rule(tuple(_bounded(_map(x, env)) for x in self.body), _bounded(_map(self.head, env)))

    def packet(self):
        return dict(premises=list(self.body), conclusion=self.head)


class Language:
    def __init__(self, p):
        need(set(p) == {"kind", "facts", "rules", "goal"} and p["kind"] == KIND,
             "expected facts, rules and goal")
        self.signature = {}
        self.constants = set()
        need(type(p["facts"]) is list and len(p["facts"]) <= 256 and
             type(p["rules"]) is dict and len(p["rules"]) <= 64, "theory size")
        self.facts = tuple(dict.fromkeys(self.term(x, True) for x in p["facts"]))
        need(not any(map(_vars, self.facts)), "facts must be ground")
        self.rules = {}
        for name, rule in sorted(p["rules"].items()):
            need(_name(name) and not name.startswith("@"), "reserved rule name")
            self.rules[name] = self.rule(rule)
        self.goal = self.term(p["goal"], True)

    def term(self, x, atom=False):
        if not atom and _name(x):
            self.constants.add(x)
            return x
        need(type(x) in (list, tuple) and 1 <= len(x) <= 13 and _name(x[0]) and not _var(x[0]),
             "expected an application with a literal symbol")
        need(self.signature.setdefault((atom, x[0]), len(x)) == len(x), "inconsistent arity")
        return _bounded((x[0], *(self.term(t) for t in x[1:])))

    def rule(self, r):
        need(set(r) == {"premises", "conclusion"} and type(r["premises"]) is list
             and 1 <= len(r["premises"]) <= 12, "invalid rule")
        rule = Rule(tuple(self.term(x, True) for x in r["premises"]), self.term(r["conclusion"], True))
        need(_vars(rule.head) <= rule.variables() and len(rule.variables()) <= 32,
             "each output variable must be bound by an input")
        return rule


def _match(pattern, target, env):
    # One-way instance check. Even a symbolic target is rigid during replay.
    if _var(pattern):
        return env.setdefault(pattern, target) == target
    if type(pattern) is str:
        return pattern == target
    return (type(target) is tuple and len(pattern) == len(target) and pattern[0] == target[0]
            and all(_match(a, b, env) for a, b in zip(pattern[1:], target[1:])))


def _unify(a, b):
    pending, env = [(a, b)], {}
    while pending:
        x, y = pending.pop()
        x, y = _bounded(_map(x, env)), _bounded(_map(y, env))
        if x == y:
            continue
        if _var(y):
            x, y = y, x
        if _var(x):
            if x in _vars(y):
                return None
            env = {v: _bounded(_map(t, {x:y})) for v,t in env.items()}
            env[x] = y
        elif type(x) is tuple and type(y) is tuple and x[0] == y[0] and len(x) == len(y):
            pending.extend(zip(x[1:], y[1:]))
        else:
            return None
    return env


def _fresh(rule, prefix):
    return {x: "?" + prefix + str(i) for i, x in enumerate(sorted(rule.variables()))}


def _cut(outer, inner, pos):
    # Rename apart, identify an intermediate object, then eliminate it.
    left, right = _fresh(outer, "a"), _fresh(inner, "b")
    env = _unify(_map(outer.body[pos], left), _map(inner.head, right))
    if env is None:
        return
    first, second = ({k: env.get(v, v) for k,v in m.items()} for m in (right, left))
    a, b = inner.apply(first), outer.apply(second)
    body = tuple(dict.fromkeys(b.body[:pos] + a.body + b.body[pos+1:]))
    rule = Rule(body, b.head)
    if len(body) > 12 or len(rule.variables()) > 32 or b.head in body or a.head in body or a.head == b.head:
        return
    # Give repeated cuts bounded, local parameter names.
    ren = _fresh(rule, "p")
    return rule.apply(ren), [{k:_map(t, ren) for k,t in m.items()} for m in (first, second)]


def _operators(rule, primitives):
    """Extract maximal nonconstant constructed outputs absent from the inputs."""
    def trees(t):
        if type(t) is tuple:
            yield t
            for x in t[1:]:
                yield from trees(x)
    inputs = {t for x in rule.body for t in trees(x)}
    def shape(t):
        if type(t) is tuple:
            return (t[0], *map(shape, t[1:]))
        return None if _var(t) else t

    known = {shape(t) for r in primitives for x in (*r.body, r.head) for t in trees(x)}
    return [dict(parameters=sorted(_vars(t)), expression=t) for t in dict.fromkeys(rule.head[1:])
            if type(t) is tuple and _vars(t) and t not in inputs and shape(t) not in known]


def _derive(lang, fuel):
    # Backward slice from the actual goal. Compose before seeing a proof.
    relevant = {lang.goal[0]}
    origins = defaultdict(list)
    for name, r in lang.rules.items():
        origins[r.head[0]].append(name)
    agenda = [lang.goal[0]]
    for symbol in agenda:
        for name in origins[symbol]:
            for t in lang.rules[name].body:
                if t[0] not in relevant:
                    relevant.add(t[0])
                    agenda.append(t[0])
    rules = {k:r for k,r in lang.rules.items() if r.head[0] in relevant}
    known = set(rules.values())
    bridges = {}
    # Visit shallow cuts fairly. A derived rule can itself be specialized.
    layer = list(rules)
    try:
        for depth in range(4):
            following = []
            for parent in layer:
                outer = rules[parent]
                # Leave structural recursion to the planner. Unrolling a
                # recursive rule creates many copies of the same tactic.
                if any(t[0] == outer.head[0] for t in outer.body):
                    continue
                for i, term in enumerate(outer.body):
                    for child in origins[term[0]]:
                        fuel.take()
                        if any(t[0] == term[0] for t in rules[child].body):
                            continue
                        try:
                            pair = _cut(outer, rules[child], i)
                        except Limit:
                            continue
                        if not pair or pair[0] in known:
                            continue
                        r, inst = pair
                        known.add(r)
                        key = "@" + str(len(bridges))
                        rules[key] = r
                        bridges[key] = dict(rule=r.packet(), proof=[[child, inst[0]], [parent, inst[1]]])
                        following.append(key)
                        if len(bridges) >= 64:
                            return rules, bridges
            layer = following
    except Limit:
        pass
    return rules, bridges


def _chain(lang, rules, fuel, missing=None, extra=()):
    """Backward chaining, with fresh local variables for each application.

    A subgoal yields only ground instances. Matching those instances back
    into its caller makes bindings local to a branch, including failed ones.
    """
    heads, facts = defaultdict(list), defaultdict(list)
    for k, r in rules.items():
        heads[r.head[0]].append((k, r))
    for fact in lang.facts + extra:
        facts[fact[0]].append(fact)

    def solve(goal, parents):
        fuel.take()
        ren = {v:"?g"+str(i) for i,v in enumerate(sorted(_vars(goal)))}
        goal = _map(goal, ren)
        if goal in parents or len(parents) >= 40:
            return
        matched = False
        for t in facts[goal[0]]:
            fuel.take()
            if _match(goal, t, {}):
                matched = True
                yield t, []
        if missing is not None and parents and not matched and not heads[goal[0]] and len(missing) < 32:
            missing.setdefault(goal, None)

        # A constructor at a known position gives a more specific match.
        def specificity(item):
            r = item[1]
            matches = sum(type(t) is tuple and type(u) is tuple and t[0] == u[0]
                          for t,u in zip(r.head[1:], goal[1:]))
            return -matches, -int(matches > 0 and any(t[0] == goal[0] for t in r.body))
        for name, rule in sorted(heads[goal[0]], key=specificity):
            fuel.take()
            local = _fresh(rule, "r")
            try:
                env = _unify(_map(rule.head, local), goal)
                if env is None:
                    continue
                partial = rule.apply({k:env.get(v,v) for k,v in local.items()})
            except Limit:
                continue
            for bindings, steps in premises(partial.body, {}, parents | {goal}):
                subst = {k:_bounded(_map(env.get(v,v), bindings)) for k,v in local.items()}
                out = _bounded(_map(rule.head, subst))
                if not _vars(out) and _match(goal, out, {}):
                    yield out, steps + [[name, subst]]

    def premises(body, env, parents):
        if not body:
            yield env, []
            return
        query = _bounded(_map(body[0], env))
        for fact, proof in solve(query, parents):
            bound = env.copy()
            if _match(body[0], fact, bound):
                for result, tail in premises(body[1:], bound, parents):
                    if len(proof)+len(tail) >= 256:
                        raise Limit("proof length")
                    yield result, proof + tail

    try:
        for _, path in solve(lang.goal, set()):
            # Merge common subproofs, then discard any now-disconnected steps.
            known, selected = set(lang.facts + extra), []
            for name, env in path:
                inst = rules[name].apply(env)
                if inst.head not in known:
                    known.add(inst.head)
                    selected.append((inst, [name, env]))
            if not selected:
                return []
            needed, steps = {selected[-1][0].head}, []
            for inst, step in reversed(selected):
                if inst.head in needed:
                    needed.update(inst.body)
                    steps.append(step)
            return steps[::-1]
    except Limit:
        pass


def _used(bridges, steps):
    keep = {name for name, _ in steps if name.startswith("@")}
    for name in sorted(bridges, key=lambda k:int(k[1:]), reverse=True):
        if name in keep:
            keep.update(k for k, _ in bridges[name]["proof"] if k.startswith("@"))
    return {name: b for name,b in bridges.items() if name in keep}


def _replay(lang, rules, inputs, goal, steps):
    # Variables in a bridge statement act as arbitrary constants. Applications
    # must work for those constants without imposing a further substitution.
    known, path = set(inputs), []
    need(type(steps) is list and len(steps) <= 256, "proof size")
    for step in steps:
        need(type(step) is list and len(step) == 2, "malformed inference")
        name, raw = step
        r = rules[name]
        need(type(raw) is dict and set(raw) == r.variables(), "incomplete substitution")
        inst = r.apply({k:lang.term(t) for k,t in raw.items()})
        need(known.issuperset(inst.body) and inst.head not in known, "missing input or redundant conclusion")
        known.add(inst.head)
        path.append(inst)
    if not path:
        need(any(_match(goal, x, {}) for x in inputs), "missing goal")
        return next(x for x in inputs if _match(goal, x, {}))
    needed = {path[-1].head}
    for r in reversed(path):
        need(r.head in needed, "unused inference")
        needed.remove(r.head)
        needed.update(r.body)
    return path[-1].head


def _basis(lang, bridges):
    need(type(bridges) is dict and bridges.keys() <= {"@" + str(i) for i in range(64)}, "bridge limit")
    rules = dict(lang.rules)
    # JSON object order is immaterial. No forward references or recursive trust.
    for name in sorted(bridges, key=lambda k: int(k[1:])):
        item = bridges[name]
        need(set(item) == {"rule", "proof"}
             and len(item["proof"]) == 2, "invalid bridge")
        r = lang.rule(item["rule"])
        need(_replay(lang, rules, r.body, r.head, item["proof"]) == r.head,
             "bridge proves only a specialization")
        rules[name] = r
    return rules


def _typed_steps(lang, steps):
    return [[k, {v:lang.term(t) for v,t in m.items()}] for k,m in steps]


def _expand(lang, rules, bridges, steps):
    # Inline with sharing. A repeated subproof is charged once even without
    # invention. Every derived inference has exactly two earlier dependencies.
    seen, primitive = set(lang.facts), []
    source = {k:_typed_steps(lang, b["proof"]) for k,b in bridges.items()}
    pending = steps[::-1]
    while pending:
        name, env = pending.pop()
        inst = rules[name].apply(env)
        if inst.head in seen:
            continue
        if name in bridges:
            for k, sub in reversed(source[name]):
                pending.append([k, {v:_bounded(_map(t, env)) for v,t in sub.items()}])
        else:
            need(seen.issuperset(inst.body) and len(primitive) < 1024, "expansion limit")
            primitive.append([name, env])
            seen.add(inst.head)
    return primitive


def _generalize(terms):
    """Least general common pattern. Equal disagreement columns share a hole."""
    holes = {}

    def visit(column):
        first = column[0]
        if type(first) is tuple and all(type(t) is tuple and t[0] == first[0] for t in column):
            return (first[0], *(visit(c) for c in list(zip(*column))[1:]))
        if not _var(first) and all(x == first for x in column):
            return first
        return holes.setdefault(column, "?i" + str(len(holes)))
    return visit(tuple(terms))


def _induction(goal, rules, path):
    """Infer a class of finite construction trees and verify closure symbolically."""
    symbol = goal[0]
    cases = {k:rules[k] for k,_ in path if rules[k].head[0] == symbol}
    bases = {k:r for k,r in cases.items() if all(t[0] != symbol for t in r.body)}
    if not bases or len(bases) == len(cases):
        return
    samples = [r.head for r in bases.values()]
    samples += [rules[k].apply(env).head for k,env in path if k in cases]
    invariant = _generalize(samples)
    # Discard a mere copy of the predicate signature.
    if len(_vars(invariant)) == len(invariant)-1 and all(map(_var, invariant[1:])):
        return
    branches = {}
    for k,rule in cases.items():
        local = rule.apply(_fresh(rule, "v"))
        if k not in bases:
            # Independent hypotheses for each child. Unification may impose
            # shared indices. Never use the desired output to force closure.
            for i, t in enumerate(local.body):
                if t[0] != symbol:
                    continue
                fresh = {x:"?c%d_%s" % (i, x[1:]) for x in _vars(invariant)}
                env = _unify(local.body[i], _map(invariant, fresh))
                if env is None:
                    return
                local = local.apply(env)
        if not _match(invariant, local.head, {}):
            return
        branches[k] = local.packet()
    return dict(invariant=invariant, cases=branches,
                domain="Finite trees of these cases with matching child conclusions and supplied leaf premises.")


def verify(problem, certificate):
    try:
        lang = Language(problem)
        need(set(certificate) == {"bridges", "steps"}, "invalid synthesis receipt")
        bridges, steps = certificate["bridges"], certificate["steps"]
        rules = _basis(lang, bridges)
        end = _replay(lang, rules, lang.facts, lang.goal, steps)
        witness = {}
        need(_match(lang.goal, end, witness) and not _vars(end), "original goal not reached")
        ordered = {k:bridges[k] for k in rules if k in bridges}
        need(_used(ordered, steps) == bridges, "unused bridge")
        size = len(steps) + 2*len(bridges)
        # Reparse environments for expansion following JSON transport.
        path = _typed_steps(lang, steps)
        expanded = len(_expand(lang, rules, bridges, path))
        need(not bridges or size < expanded, "no net proof reduction")
        verdict = dict(accepted=True, polarity="proof", scope=SCOPE, witness=witness,
                       checked_steps=size, expanded_steps=expanded)
        if bridges:
            verdict["theory"] = dict(lemmas={k:rules[k].packet() for k in ordered},
                operators=[op for k in ordered for op in _operators(rules[k], lang.rules.values())],
                saved_inferences=expanded-size, scope=SCOPE)
            try:
                method = _induction(lang.goal, rules, path)
                if method:
                    verdict["theory"]["induction"] = method
            except Limit:
                pass
        return verdict
    except ERRORS as exc:
        return dict(accepted=False, reason=str(exc)[:160])


def _receipt(lang, rules, bridges, path):
    if path is None:
        return
    used = _used(bridges, path)
    if used:
        plain = _expand(lang, rules, used, path)
        if len(plain) <= len(path) + 2*len(used):
            return dict(bridges={}, steps=plain)
    return dict(bridges=used, steps=path)


def _priority(lang, rules):
    # Prefer rules whose inputs already have representatives. Keep the
    # primitive alternatives available for recursive or mixed constructions.
    seeds = {t[0] for t in lang.facts}
    def rank(k):
        r = rules[k]
        return (sum(t[0] not in seeds for t in r.body), len(r.body), not k.startswith("@"))
    return {k:rules[k] for k in sorted(rules, key=rank)}


def _residual(lang, rules, bridges, missing, fuel):
    """Test adding one missing input in isolation. Never persist that input."""
    for query in sorted(missing, key=_size):
        if fuel.used >= fuel.limit:
            break
        fresh = ("#"+str(i) for i in range(len(lang.constants)+128)
                 if "#"+str(i) not in lang.constants)
        env = {x:next(fresh) for x in sorted(_vars(query))}
        hypothesis = _map(query, env)
        path = _chain(lang, rules, fuel, extra=(hypothesis,))
        if path:
            basis = _basis(lang, _used(bridges, path))
            end = _replay(lang, basis, (*lang.facts, hypothesis), lang.goal, path)
            if _match(lang.goal, end, {}):
                return dict(sufficient_if=[query], would_yield=_map(end, {v:k for k,v in env.items()}),
                            status="unproved", conditional_steps=len(path))


def discover(problem, *, budget=10000, synthesize=True):
    direct = Fuel(budget // 2 if synthesize else budget)
    synthesis = Fuel(budget // 10 if synthesize else 0)
    trial = Fuel(budget - direct.limit - synthesis.limit)
    report = {}
    cert = None
    try:
        lang = Language(problem)
        rules, bridges = _derive(lang, synthesis)
        missing = {}
        baseline = _chain(lang, _priority(lang, lang.rules), direct, missing)
        report.update(primitive_steps=None if baseline is None else len(baseline),
                      generated=len(bridges))
        if baseline is not None:
            cert = dict(bridges={}, steps=baseline)
        if bridges and (baseline is None or len(baseline) > 3):
            path = _chain(lang, _priority(lang, rules), trial, missing)
            candidate = _receipt(lang, rules, bridges, path)
            if candidate is not None:
                size = len(candidate["steps"]) + 2*len(candidate["bridges"])
                report.update(candidate_steps=size)
                if cert is None or size < len(baseline):
                    cert = candidate
        if cert is None:
            if synthesize:
                from .analogy import propose
                suggestion = propose(lang, trial)
                if suggestion:
                    report["analogy"] = suggestion
            report["residual"] = _residual(lang, _priority(lang, rules), bridges, missing, synthesis)
    except ERRORS as exc:
        report["reason"] = str(exc)[:160]
    return dict(certificate=cert, work=direct.used+synthesis.used+trial.used,
                primitive_work=direct.used, construction_work=synthesis.used, trial_work=trial.used, **report)


def transfer(problem, receipt, *, budget=10000):
    """Recheck an exported basis under new premises before attempting reuse."""
    lang = Language(problem)
    bridges = receipt["bridges"]
    rules = _basis(lang, bridges)
    bridges = {k:bridges[k] for k in rules if k in bridges}
    need(type(budget) is int and 0 <= budget <= 1_000_000, "invalid transfer budget")
    fuel = Fuel(budget)
    path = _chain(lang, _priority(lang, rules), fuel)
    candidate = _receipt(lang, rules, bridges, path)
    if candidate and verify(problem, candidate)["accepted"]:
        return candidate


def fold(source, receipt, problem, tree):
    """Run an inferred recursive method on a fresh tree, without proof search.

    A leaf is a fact index. Each list is an ordered group of children.
    The method must select a unique case from their conclusions.
    """
    checked = verify(source, receipt)
    method = checked.get("theory", {}).get("induction")
    need(method and source["rules"] == problem["rules"], "no checked method for this basis")
    lang = Language(problem)
    bridges = receipt["bridges"]
    rules = _basis(lang, bridges)
    cases = {k:lang.rule(r) for k,r in method["cases"].items()}
    fuel = Fuel(512)
    path, seen = [], set(lang.facts)

    def visit(node, depth):
        fuel.take()
        need(depth <= 40, "tree depth")
        if type(node) is int:
            need(0 <= node < len(problem["facts"]), "invalid fact index")
            return lang.term(problem["facts"][node], True)
        need(type(node) is list and 1 <= len(node) <= 12, "invalid branch")
        inputs = tuple(visit(child, depth+1) for child in node)
        matches = []
        for k,r in cases.items():
            env = {}
            if len(r.body) == len(inputs) and all(_match(t, x, env) for t,x in zip(r.body, inputs)):
                matches.append((k, r.apply(env).head))
        need(len(matches) == 1, "missing or ambiguous inductive case")
        name, head = matches[0]
        subst = {}
        need(all(_match(t, x, subst) for t,x in zip(rules[name].body, inputs))
             and rules[name].apply(subst).head == head, "specialization mismatch")
        if head not in seen:
            path.append([name, subst])
            seen.add(head)
        return head

    need(_match(lang.goal, visit(tree, 0), {}), "tree does not solve the new goal")
    candidate = _receipt(lang, rules, bridges, path)
    need(verify(problem, candidate)["accepted"], "fold replay failed")
    return candidate
