from dataclasses import dataclass
from . import dialektike, heuresis, aporia, synthesis, apodeixis
from .morphe import read, term, State, wire, sort, free


def parse(d):
    keys = set(d) & {"goal", "maps", "graph", "examples", "samples"}
    if len(keys) != 1:
        raise ValueError("one target per state")
    if "goal" in d:
        return read(d)
    if d.get("context"):
        raise ValueError("discovery requires unconditional input")
    if "examples" in d and (
        not d["examples"]
        or any(len(p) != 2 or any(type(v) != int for v in p) for p in d["examples"])
    ):
        raise ValueError("integer samples")
    target = next(iter(keys))
    instance = {target: d[target]}
    if target == "maps":
        # Coordinate names and sorts are part of the invariant claim.
        instance["objects"] = d.get("objects", {})
    # Replay binds the mathematical instance, not CPU/work caps, options, or
    # the certificate being checked. The new schema intentionally has a new ID.
    return State(wire(["discovery-v2", instance]), (), (target,))


def polynomial(t):
    return (
        type(t) == int
        or type(t) == str
        or t[0] in ("add", "sub", "mul")
        and all(polynomial(a) for a in t[1:])
    )


def decidable(t, d):
    if not isinstance(t, tuple):
        return True
    if t[0] in ("exists", "forall"):
        return t[2] in {"Bool", *d.get("domains", {})} and decidable(t[3], d)
    return t[0] in aporia.ops and all(decidable(a, d) for a in t[1:])


@dataclass(frozen=True)
class Operator:
    name: str
    target: str
    cost: int
    version: str = "1.0"
    origin: str = "manual"

    def applicable(self, s, d):
        if self.target not in d:
            return False
        if self.name == "scipy_graph":
            return (
                d.get("backend") == "scipy"
                or d.get("backend", "auto") == "auto"
                and d["graph"]["vertices"] > 12
            )
        if self.name == "modular":
            return (
                s.G[0] == ("false",)
                and bool(s.gamma)
                and all(
                    isinstance(h, tuple)
                    and h[0] == "eq"
                    and sort(h[1], d.get("objects", {}), d.get("signature", {})) == "Z"
                    and all(map(polynomial, h[1:]))
                    for h in s.gamma
                )
            )
        if self.name == "factor":
            return registry["ideal"].applicable(s, d) and (
                "factor" in d.get("operators", []) or d.get("factor")
            )
        if self.name == "specialize":
            return any(isinstance(h, tuple) and h[0] == "forall" for h in s.gamma)
        if self.name == "egraph":
            return isinstance(s.G[0], tuple) and s.G[0][0] == "eq"
        if self.name == "search":
            return (
                bool(s.gamma) or "algorithm" in d or "search" in d.get("operators", [])
            )
        if self.name == "sat":

            def boolean(t):
                return (
                    d["objects"][t] == "Bool"
                    if type(t) == str
                    else isinstance(t, tuple)
                    and t[0] in ("true", "false", "and", "or", "not", "implies", "eq")
                    and all(boolean(a) for a in t[1:])
                )

            return all(boolean(t) for t in s.gamma + s.G)
        if self.name == "induction":
            return "induct" in d
        if self.name == "congruence":
            return isinstance(s.G[0], tuple) and s.G[0][0] == "eq" and bool(s.gamma)
        if self.name == "refute":
            return bool(free(s.G[0])) and all(
                decidable(t, d) and all(d["objects"][v] == "Z" for v in free(t))
                for t in s.gamma + s.G
            )
        if self.name == "repairs":
            if not d.get("guards"):
                return False
            ext = read(dict(d, context=d.get("context", []) + d["guards"]))
            return registry["finite"].applicable(ext, d)
        if self.name == "finite":
            return all(
                decidable(t, d)
                and all(
                    d["objects"][v] in {"Bool", *d.get("domains", {})} for v in free(t)
                )
                for t in s.gamma + s.G
            )
        if self.name == "ideal":
            return all(
                isinstance(t, tuple)
                and t[0] == "eq"
                and sort(t[1], d.get("objects", {}), d.get("signature", {})) == "Z"
                and all(map(polynomial, t[1:]))
                for t in s.gamma + s.G
            )
        return True

    def estimate_cost(self, s):
        return self.cost * (1 + len(s.gamma))

    def execute(self, s, d, budget, start=0):
        match self.name:
            case "deduce" | "reverse":
                return dialektike.derive(s, budget, self.name == "reverse")
            case "search":
                from .search import explore

                return explore(s, d, budget, start)
            case "scipy_graph":
                try:
                    return heuresis.independent_hint(d)
                except (ImportError, RuntimeError, OSError):
                    return dict(reason="backend unavailable")
            case "factor":
                return heuresis.factors(s, d)
            case "modular":
                return heuresis.modular(s, d, budget)
            case "specialize":
                return dialektike.specialize(s, d, budget)
            case "egraph":
                from .egraph import saturate

                return saturate(s, d, budget)
            case "sat":
                return aporia.sat_witness(s)
            case "induction":
                return synthesis.induction(s, d)
            case "congruence":
                return dialektike.congruence(s, budget)
            case "graph":
                return heuresis.graph(d, budget)
            case "refute":
                return aporia.refute(s, d, min(budget, 64))
            case "repairs":
                return aporia.repairs(s, d, budget)
            case "finite":
                return aporia.search(s, d, budget, start)
            case "ideal":
                return heuresis.ideal(s, d)
            case "invariant":
                return heuresis.invariant(d, budget)
            case "recurrence":
                return heuresis.recurrence(d["samples"])
            case "synth":
                return synthesis.synth(d, budget)
            case "reuse":
                for p in d.get("_library", []):
                    if all(
                        aporia.evaluate(term(p), {"x": i}, {}) == v
                        for i, v in d["examples"]
                    ):
                        return dict(program=p)
                return synthesis.compose(d["_library"], d["examples"], budget)
        raise ValueError("unknown operator")

    def verify(self, s, d, r, limit):
        return apodeixis.audit(self.name, s, d, r, limit)

    def obligations(self, status, s):
        if status in ("proved", "refuted", "maximum"):
            return []
        if self.target == "goal":
            return list(s.G)
        if self.target == "maps":
            return ["model correspondence", "initial level or lower bound"]
        return ["proof outside observations"]


registry = {
    n: Operator(n, k, c)
    for n, k, c in [
        ("modular", "goal", 1),
        ("factor", "goal", 3),
        ("scipy_graph", "graph", 2),
        ("specialize", "goal", 1),
        ("egraph", "goal", 4),
        ("search", "goal", 6),
        ("sat", "goal", 5),
        ("graph", "graph", 3),
        ("induction", "goal", 3),
        ("congruence", "goal", 3),
        ("refute", "goal", 10),
        ("deduce", "goal", 1),
        ("reverse", "goal", 2),
        ("repairs", "goal", 3),
        ("finite", "goal", 4),
        ("ideal", "goal", 8),
        ("invariant", "maps", 9),
        ("recurrence", "samples", 5),
        ("synth", "examples", 6),
        ("reuse", "examples", 1),
    ]
}
