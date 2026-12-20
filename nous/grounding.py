"""Native opt-in adapter. Every result is a suggestion or an open obligation."""

import json, gzip
from pathlib import Path
from .core import probabilities
from .ground_rules import infer, synthesize
from .ground_context import features
from .ground_fit import bridges, concepts
from .deep import goals

folder = Path(__file__).resolve().parents[1] / "grounding"


def artifact(file):
    return json.loads(gzip.decompress((folder / file).read_bytes()))


def types(expressions):
    # Each symbol is assigned its required sort, never silently coerced.
    inferred = {}
    conflicts = []

    def require(term, expected):
        if isinstance(term, str):
            previous = inferred.setdefault(term, expected)
            if previous != expected:
                conflicts.append([term, previous, expected])
        elif isinstance(term, list) and term:
            tag, *args = term
            signature = {
                "subset": ["Set", "Set"],
                "member": ["Element", "Set"],
                "image": ["Function", "Set"],
                "preimage": ["Function", "Set"],
                "app": ["Function", "Element"],
                "intersection": ["Set", "Set"],
                "union": ["Set", "Set"],
                "injective": ["Function"],
                "surjective": ["Function"],
                "continuous": ["Function"],
                "compact": ["Set"],
                "convex": ["Set"],
            }
            if tag in signature:
                if len(args) != len(signature[tag]):
                    raise ValueError("arity")
                result = {
                    "image": "Set",
                    "preimage": "Set",
                    "union": "Set",
                    "intersection": "Set",
                    "app": "Element",
                }.get(tag, "Prop")
                if expected != result:
                    conflicts.append([term, expected, result])
                for x, t in zip(args, signature[tag]):
                    require(x, t)
            else:
                for x in args:
                    if isinstance(x, list) and x and x[0] in signature:
                        require(
                            x,
                            {
                                "image": "Set",
                                "preimage": "Set",
                                "union": "Set",
                                "intersection": "Set",
                                "app": "Element",
                            }.get(x[0], "Prop"),
                        )

    for e in expressions:
        require(e, "Prop")
    return dict(
        required=inferred,
        conflicts=conflicts,
        open=["resolve carrier identities, map domains and binder scopes"],
    )


def propose(data):
    context = data.get("context", [])
    goal = data["goal"]
    sorts = types(context + [goal])
    if sorts["conflicts"]:
        return dict(status="sort_conflict", types=sorts)
    proposals = []
    for item in infer(goal, context, data.get("params", {})):
        if item["unbound"]:
            continue
        item["types"] = types(context + [goal] + item["open"])
        if item["types"]["conflicts"]:
            continue
        proposals.append(item)
    facts = [
        x
        for x in context
        if isinstance(x, list) and len(x) == 3 and x[0] in ("eq", "lt", "le", "subset")
    ]
    lemmas = list(bridges(facts))
    for lemma in lemmas:
        lemma["dependencies"] = [context.index(x) for x in lemma["assume"]]
    # Abduce missing premises as candidate cuts, retaining their parent implication.
    for item in proposals:
        for premise in item["open"]:
            if premise == goal:
                continue
            lemmas.append(
                dict(
                    kind="abduction",
                    assume=item["explicit"],
                    conclusion=premise,
                    reason=item["operator"],
                    dependencies=[context.index(x) for x in item["explicit"]],
                    open=item["open"],
                    parent=goal,
                )
            )
    for item in lemmas:
        item["status"] = "candidate"
        item["cut"] = goals("lemma", goal, dict(middle=item["conclusion"]))
    model = artifact("binder-model.json.gz")
    s = features(
        data.get("sorts", list(sorts["required"].values())),
        data.get("roles", []),
        data.get("quantifiers", []),
        data.get("obstacles", []),
    )
    pi = probabilities(model["weights"], s, model["vocabulary"])
    suggestions = sorted(pi.items(), key=lambda x: -x[1])[:5]
    result = dict(
        types=sorts,
        explicit=context,
        conditional=proposals,
        lemmas=lemmas,
        conjectural_binder_scores=suggestions,
    )
    from .ground_rules import bind, fill

    associated = []
    for pattern in artifact("associations.json.gz"):
        left, right = pattern["pair"]
        for source, candidate in [(left, right), (right, left)]:
            for fact in context:
                env = {}
                if bind(source, fact, env):
                    associated.append(
                        dict(
                            given=fact,
                            conjectural=fill(candidate, env),
                            sources=pattern["origins"],
                            status="association only",
                        )
                    )
    result["associations"] = associated
    if "action" in data:
        result["invariants"] = synthesize(data["action"])
    if "map" in data:
        f, x, y = data["map"]
        result["concepts"] = dict(
            definitions=concepts(f, x, y),
            open=[
                "common domain",
                "well-defined equivalence and factorization",
                "additive codomain for defect",
            ],
        )
    return result


def dispatch(data):
    mode = data.get("mode", "propose")
    if mode == "propose":
        return propose(data)
    if mode == "catalog":
        return artifact("catalog.json.gz")
    if mode == "status":
        return json.loads((folder / "report.json").read_bytes())
    if mode == "invariants":
        return synthesize(data)
    if mode == "source":
        j = str(data["index"])
        model = artifact("policy.json.gz")
        for file in sorted(folder.glob("constraints-*.json.gz")):
            record = artifact(file.name).get(j)
            if record is None:
                continue
            ideas = artifact(file.name.replace("constraints", "ideas"))[j]
            poly = folder / file.name.replace("constraints", "polynomials")
            actions = sorted({x["kind"] for x in ideas["items"]})
            return dict(
                context=record,
                proposals=ideas,
                polynomial=artifact(poly.name).get(j, []) if poly.exists() else [],
                burden_policy=probabilities(
                    model["weights"], ideas["features"], actions
                )
                if actions
                else {},
            )
        raise ValueError("index outside pending batch")
    raise ValueError("unknown grounding mode")
