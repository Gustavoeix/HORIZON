"""Preflight for research discriminators. Never a proof or a certificate key."""
from .ir import digest
from .logic import Reader, structure


def _finite(problem):
    # Second-order bindings and selector synthesis ask different questions.
    if set(problem) != {"kind", "structure", "sentence"}:
        return None
    reader = Reader()
    form = reader.read(problem["sentence"])
    model = problem["structure"]
    order = structure(model, reader.signature, extra=True)
    symbols = model["symbols"]
    # Bound variables are already numbered by Reader. Interpret symbols by
    # their actual tables, ignoring unused vocabulary and presentation names.
    tables = {k: digest(symbols[k]) for k in reader.signature}

    def term(t):
        return t if type(t) is int else (tables[t[0]], tuple(map(term, t[1])))

    def interpret(f):
        op = f[0]
        if op == "atom":
            return op, tables.get(f[1], "="), tuple(map(term, f[2]))
        if op in ("forall", "exists"):
            return op, f[1], interpret(f[2])
        return (op, *map(interpret, f[1:]))

    def constant(f):
        if f[0] != "atom":
            return None
        if f[1] == "=":
            if order == 1 or term(f[2][0]) == term(f[2][1]):
                return 1
            return None
        values = set(symbols[f[1]]["table"])
        return next(iter(values)) if len(values) == 1 else None

    body = form
    while body[0] == "forall":
        body = body[2]
    result = dict(scope="one_finite_structure", order=order,
                  effective_key=digest([order, interpret(form)]))
    if body[0] == "->":
        a, b = body[1:]
        left, right = constant(a), constant(b)
        if left is not None and right is not None:
            result["effective_implication"] = [left, right]
        if left == 0:
            result["control"] = "empty_antecedent"
        elif right == 1:
            result["control"] = "constant_true_consequent"
        elif interpret(a) == interpret(b):
            result["control"] = "identical_interpretations"
    return result


def assess(problem):
    """Conservative warnings. No attempted equivalence of arbitrary theories."""
    try:
        kind = problem.get("kind")
        if kind == "metasynthesis":
            from .metasynthesis import Language, _match
            lang = Language(problem)
            if any(_match(lang.goal, fact, {}) for fact in lang.facts):
                return dict(scope="conditional_rules", control="conclusion_assumed")
        if kind == "structure_sentence":
            return _finite(problem)
        if kind == "first_order_consequence":
            goal = Reader().read(problem["goal"])
            axioms = [Reader().read(x) for x in problem["axioms"]]
            body = goal
            while body[0] == "forall":
                body = body[2]
            result = dict(scope="stated_axioms", effective_key=digest([axioms, goal]))
            if goal in axioms:
                result["control"] = "conclusion_assumed"
            elif body[0] == "->" and body[1] == body[2]:
                result["control"] = "identical_implication"
            return result
        if kind == "all_of":
            parts = [assess(p) for p in problem["goals"]]
            if parts and all(p and "control" in p for p in parts):
                return dict(scope="conjunction", control="only_controls",
                            effective_key=digest(sorted({p["effective_key"] for p in parts})))
    except (KeyError, TypeError, ValueError, RecursionError, AttributeError, IndexError):
        # Malformed inputs are still the responsibility of the typed checker.
        pass
    return None
