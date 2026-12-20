"""Backward obligations. Each rule is sufficient only within its declared domain."""

from .core import digest
from math import gcd
from functools import reduce

# schema, target, sufficient premises, domain. Metavariables are local to a schema.
rules = {}


def rule(name, domain, target, *requirements):
    rules[name] = dict(
        target=target,
        premises=requirements,
        domain=domain,
        direction="premises imply target",
        origin="manual",
        status="experimental",
    )


for op, guard in [("image", "injective"), ("preimage", "surjective")]:
    forward = ["subset", [op, "?f", "?A"], [op, "?f", "?B"]]
    inclusion = ["subset", "?A", "?B"]
    rule(op, "typed function and compatible subsets", forward, inclusion)
    rule(
        "reflect_" + op,
        "typed function and compatible subsets",
        inclusion,
        forward,
        [guard, "?f"],
    )
rule(
    "fiber_condition",
    "function X to Y, A and B subsets of X",
    ["subset", "?A", "?B"],
    ["subset", ["image", "?f", "?A"], ["image", "?f", "?B"]],
    ["subset", ["intersection", "?A", ["preimage", "?f", ["image", "?f", "?B"]]], "?B"],
)
rule(
    "range_condition",
    "function X to Y, A and B subsets of Y",
    ["subset", "?A", "?B"],
    ["subset", ["preimage", "?f", "?A"], ["preimage", "?f", "?B"]],
    ["subset", ["difference", "?A", ["range", "?f"]], "?B"],
)
rule(
    "adjunction",
    "function X to Y",
    ["subset", ["image", "?f", "?A"], "?B"],
    ["subset", "?A", ["preimage", "?f", "?B"]],
)
rule(
    "adjunction_reverse",
    "function X to Y",
    ["subset", "?A", ["preimage", "?f", "?B"]],
    ["subset", ["image", "?f", "?A"], "?B"],
)
rule(
    "cancel",
    "function X to Y",
    ["eq", "?x", "?y"],
    ["eq", ["app", "?f", "?x"], ["app", "?f", "?y"]],
    ["injective", "?f"],
)
rule(
    "compact_image",
    "topological spaces",
    ["compact", ["image", "?f", "?K"]],
    ["compact", "?K"],
    ["continuous_on", "?f", "?K"],
)
rule(
    "extremum",
    "real valued function on a topological space",
    ["attains_max", "?f", "?K"],
    ["nonempty", "?K"],
    ["compact", "?K"],
    ["continuous_on", "?f", "?K"],
)
rule(
    "glue",
    "open cover of X",
    ["continuous", "?f"],
    ["open_cover", "?U", "?X"],
    ["domain", "?f", "?X"],
    ["continuous_on_each", "?f", "?U"],
)
rule(
    "duality",
    "finite dimensional vector space over a field",
    ["eq", "?x", "?y"],
    ["forall_linear_forms_equal", "?x", "?y"],
)
rule(
    "quotient_lift",
    "set quotient",
    ["exists_unique_factor", "?f", "?R"],
    ["equivalence", "?R"],
    ["constant_on_classes", "?f", "?R"],
)
rule(
    "descent",
    "relation R on X",
    ["forall_on", "?X", "?P"],
    ["well_founded", "?R", "?X"],
    ["progressive", "?P", "?R", "?X"],
)
rule(
    "preserve",
    "transition system",
    ["always", "?P"],
    ["initial_implies", "?I", "?P"],
    ["initial_set", "?I"],
    ["step_closed", "?P"],
)
rule(
    "product_integrable",
    "real functions with common measure",
    ["integrable", ["mul", "?f", "?g"], "?mu"],
    ["integrable", "?f", "?mu"],
    ["measurable", "?g"],
    ["bounded", "?g"],
)
rule(
    "convex_pullback",
    "real vector spaces",
    ["convex", ["preimage", "?f", "?C"]],
    ["convex", "?C"],
    ["affine", "?f"],
)
rule(
    "banach",
    "nonempty complete metric space",
    ["unique_fixed_point", "?f"],
    ["selfmap", "?f", "?X"],
    ["complete", "?X"],
    ["nonempty", "?X"],
    ["contraction", "?f", "?X"],
)
rule(
    "limit",
    "real normed spaces",
    ["continuous_at", "?f", "?x"],
    ["differentiable_at", "?f", "?x"],
)
rule(
    "factor",
    "probability space, measurable real random variables",
    ["expectation_product_factors", "?X", "?Y"],
    ["independent", "?X", "?Y"],
    ["integrable", "?X"],
    ["integrable", "?Y"],
)
rule(
    "monotone",
    "preorders",
    ["le", ["app", "?f", "?x"], ["app", "?f", "?y"]],
    ["monotone", "?f"],
    ["le", "?x", "?y"],
)
rule(
    "opposite",
    "preorder with its opposite",
    ["dual_le", "?x", "?y"],
    ["le", "?y", "?x"],
)


for op, condition in [("image", "injective"), ("preimage", "surjective")]:
    rule(
        op + "_universal_necessity",
        "all subsets of the appropriate carrier",
        [condition, "?f"],
        ["reflects_all_inclusions", op, "?f"],
    )
    rule(
        op + "_universal_sufficiency",
        "all subsets of the appropriate carrier",
        ["reflects_all_inclusions", op, "?f"],
        [condition, "?f"],
    )
rule(
    "reassociate",
    "binary operation on a common carrier",
    [
        "eq",
        ["op", "?m", ["op", "?m", "?a", "?b"], "?c"],
        ["op", "?m", "?a", ["op", "?m", "?b", "?c"]],
    ],
    ["associative", "?m"],
)
rule(
    "commute",
    "binary operation on a common carrier",
    ["eq", ["op", "?m", "?a", "?b"], ["op", "?m", "?b", "?a"]],
    ["commutative", "?m"],
)
rule(
    "compact_subcover",
    "topological space",
    ["finite_subcover", "?K", "?U"],
    ["compact", "?K"],
    ["open_cover", "?U", "?K"],
)
rule(
    "strengthen",
    "predicate P on naturals and a fixed parameter type A",
    ["forall_nat", "?P", "?a"],
    ["parameter_of", "?a", "?A"],
    ["forall_parameter_base", "?A", "?P"],
    ["forall_parameter_step", "?A", "?P"],
)
rule(
    "factor_kernel",
    "sets and maps",
    ["exists_unique_factor", "?f", ["kernel", "?g"]],
    ["constant_on_fibers", "?f", "?g"],
)
rule(
    "regular_separation",
    "regular topological space X",
    ["disjoint_neighborhoods", "?x", "?F"],
    ["regular", "?X"],
    ["closed_in", "?F", "?X"],
    ["member", "?x", "?X"],
    ["outside", "?x", "?F"],
)
rule(
    "differential_chain",
    "real normed spaces",
    ["differentiable_at", ["compose", "?g", "?f"], "?x"],
    ["differentiable_at", "?f", "?x"],
    ["differentiable_at", "?g", ["app", "?f", "?x"]],
)
rule(
    "duality_bound",
    "real finite dimensional inner product space",
    ["le", ["norm", "?x"], "?r"],
    ["all_unit_ball_pairings_bounded", "?x", "?r"],
)
rule(
    "functional_extension",
    "common dependent function type",
    ["eq", "?f", "?g"],
    ["pointwise_eq", "?f", "?g"],
)
rule(
    "orbit_invariance",
    "endomorphism of a set",
    ["constant_on_forward_orbits", "?F", "?T"],
    ["eq", ["compose", "?F", "?T"], "?F"],
)
rule(
    "finite_max",
    "linearly ordered score range",
    ["attains_max", "?f", "?K"],
    ["finite", "?K"],
    ["nonempty", "?K"],
)
rule(
    "symmetry_transport",
    "action on a space X",
    ["invariant_on_generated_monoid", "?F", "?S"],
    ["invariant_under_each", "?F", "?S"],
)
rule("compact_complete", "metric space", ["complete", "?X"], ["compact", "?X"])
rule(
    "compact_criterion",
    "metric space",
    ["compact", "?X"],
    ["complete", "?X"],
    ["totally_bounded", "?X"],
)
rule(
    "measurable_compose",
    "compatible measurable spaces",
    ["measurable", ["compose", "?g", "?f"]],
    ["measurable", "?f"],
    ["measurable", "?g"],
)
rule(
    "existence_uniqueness",
    "predicate over a fixed carrier",
    ["unique_exists", "?P"],
    ["exists", "?P"],
    ["at_most_one", "?P"],
)


def bind(pattern, value, env):
    if isinstance(pattern, str) and pattern.startswith("?"):
        return env.setdefault(pattern, value) == value
    if isinstance(pattern, list):
        return (
            isinstance(value, list)
            and len(pattern) == len(value)
            and all(bind(x, y, env) for x, y in zip(pattern, value))
        )
    return pattern == value


def fill(x, env):
    if isinstance(x, list):
        return [fill(y, env) for y in x]
    return env.get(x, x)


def unknown(x):
    if isinstance(x, list):
        return any(unknown(y) for y in x)
    return isinstance(x, str) and x.startswith("?")


def infer(goal, context, params):
    for name, spec in rules.items():
        env = {}
        if not bind(spec["target"], goal, env):
            continue
        if any(not bind("?" + x, y, env) for x, y in params.items()):
            continue
        envs = [env]
        for requirement in spec["premises"]:
            extensions = {}
            for base in envs:
                if not unknown(fill(requirement, base)):
                    continue
                for fact in context:
                    trial = base.copy()
                    if bind(requirement, fact, trial):
                        extensions[digest(trial)] = trial
            envs.extend(extensions.values())
        seen = set()
        for substitution in envs:
            premises = [fill(x, substitution) for x in spec["premises"]]
            if digest(premises) in seen:
                continue
            seen.add(digest(premises))
            missing = [x for x in premises if x not in context]
            yield dict(
                operator=name,
                domain=spec["domain"],
                explicit=[x for x in premises if x in context],
                sufficient=premises,
                open=missing,
                target=goal,
                unbound=unknown(premises),
                status="conditional",
            )


def synthesize(d):
    # T(x)=Ax+b. A conserved linear form c satisfies (A-I)^t c=0, b^t c=0.
    from sympy import Matrix, eye, ilcm

    variables = d["variables"]
    n = len(variables)
    if not n or len(set(variables)) != n or not d["actions"]:
        raise ValueError("coordinates")
    blocks = []
    deltas = []
    for t in d["actions"]:
        A = Matrix(t["matrix"])
        b = Matrix(t["offset"])
        if (
            A.shape != (n, n)
            or b.shape != (n, 1)
            or any(v.is_Integer is not True for v in list(A) + list(b))
        ):
            raise ValueError("integer affine action")
        blocks.extend([(A - eye(n)).T, b.T])
        deltas.append(A - eye(n))
        deltas.append(b)

    def emit(kind, c, params):
        return dict(
            kind=kind,
            coefficients=c,
            parameters=params,
            variables=variables,
            structure="integer affine transitions",
            actions=d["actions"],
            initial=d.get("initial"),
            source=d["source"],
            open=[
                "establish initial value or bound",
                "justify transition model and preservation on reachable states",
            ],
            status="candidate",
        )

    result = []
    for c in Matrix.vstack(*blocks).nullspace():
        den = reduce(lambda a, b: ilcm(a, b), [int(x.q) for x in c], 1)
        result.append(emit("conservation", [int(den * x) for x in c], {}))
    for i in range(n):
        basis = [int(i == j) for j in range(n)]
        m = reduce(gcd, [abs(int(x)) for delta in deltas for x in delta.row(i)], 0)
        if m > 1:
            result.append(emit("congruence", basis, dict(modulus=m)))
        if all(all(x == 0 for x in a.row(i)) for a in deltas[::2]):
            offsets = [int(b[i]) for b in deltas[1::2]]
            if max(offsets) < 0 or min(offsets) > 0:
                sign = 1 if max(offsets) < 0 else -1
                item = emit("descent", [sign * x for x in basis], {})
                item["open"].append("prove lower bound on signed coordinate")
                result.append(item)
    return result
