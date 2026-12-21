"""External paired trials require fresh real sessions and an independent reviewer."""

from math import comb
from statistics import mean
from tempfile import TemporaryDirectory
from .harness import invoke
from logos.morphe import key


def freeze(cases, training):
    if (
        not cases
        or {x["family"] for x in cases} & set(training)
        or len({key(c) for c in cases}) != len(cases)
    ):
        raise ValueError("overlap")
    return key(cases)


def local(cases, training, variants):
    freeze(cases, training)
    for case in cases:
        for label, options in variants.items():
            with TemporaryDirectory() as path:
                yield label, key(case), invoke(
                    "DISCOVER", dict(case | options, evaluation=True, full=True), path
                )


def compare(cases, training, host, review, limits):
    spec = freeze(cases, training)
    if not host.isolated or not review.independent:
        raise PermissionError("independent contexts required")
    seen = set()
    trials = []
    for case in cases:
        for arm in ("A", "B", "C", "D"):
            item = host.fresh(arm, case, limits)
            if item["session"] in seen or item["limits"] != limits:
                raise ValueError("uncontrolled trial")
            seen.add(item["session"])
            trials.append(
                dict(
                    protocol=spec,
                    case=key(case),
                    arm=arm,
                    raw=item,
                    review=review.blind(case, item["proof"]),
                )
            )
    return trials


def paired(a, b):
    if (
        not a
        or a.keys() != b.keys()
        or any(type(x) != bool for x in [*a.values(), *b.values()])
    ):
        raise ValueError("incomplete pairing")
    diff = [a[k] - b[k] for k in a]
    n = sum(map(abs, diff))
    m = min(diff.count(1), diff.count(-1))
    return dict(
        delta=mean(diff),
        discordant=n,
        exact_p=min(1, 2 * sum(comb(n, i) for i in range(m + 1)) / 2**n),
    )


def aggregate(trials):
    """Count independently reviewed outcomes. Unknown usage stays unknown."""
    result = {}
    for arm in sorted({t["arm"] for t in trials}):
        rows = [t for t in trials if t["arm"] == arm]
        if len({t["case"] for t in rows}) != len(rows):
            raise ValueError("duplicate observation")
        solved = sum(t["review"]["correct"] is True for t in rows)
        metrics = dict(n=len(rows), correct=solved)
        for k in ("seconds", "tokens", "overhead"):
            values = [t["raw"].get(k) for t in rows]
            metrics[k + "_per_solution"] = (
                sum(values) / solved if solved and None not in values else None
            )
        for k in (
            "valid_proof",
            "useful_lemmas",
            "valid_counterexamples",
            "error",
            "transfer",
            "generalization",
            "progress",
            "saved_expansions",
        ):
            values = [t["review"].get(k) for t in rows]
            metrics[k] = sum(values) if None not in values else None
        metrics["solution_rate"] = solved / len(rows)
        claims = [r for r in rows if r["raw"].get("status") == "proved"]
        metrics["false_proof_rate"] = (
            sum(r["review"]["valid_proof"] is False for r in claims) / len(claims)
            if claims
            and all(type(r["review"].get("valid_proof")) == bool for r in claims)
            else None
        )
        result[arm] = metrics
    return result
