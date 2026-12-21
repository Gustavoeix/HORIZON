"""EXELIXIS: offline consolidation from immutable NOUS checkpoints."""

import json, gzip, math
from collections import Counter
from pathlib import Path
from .core import digest, update
from .deep_graph import load
from .semantic_evolution import read

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release"


def save(name, obj):
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()
    path = OUT / name
    tmp = path.with_suffix(".part")
    tmp.write_bytes(gzip.compress(raw, mtime=0) if name.endswith(".gz") else raw)
    tmp.replace(path)


# Explicit correspondence between observed actions and strategy families.
FAMILY = {
    "construction": "introduce construct let use obtain have specialize choose",
    "logical": "split contradiction by_contra by_cases intro rintro constructor cases rcases by_contradiction",
    "inductive": "induct induction descent",
    "structure": "estimate normalize transfer symmetry rw simp simpa change unfold ext funext ring congr calc linarith nlinarith norm_num",
    "reverse": "reduce suffices apply refine show",
    "composition": "invoke compose conclude exact rfl",
}
LOOKUP = {token: key for key, words in FAMILY.items() for token in words.split()}


def coarse(state, previous):
    return ["prior=" + previous] + [
        s
        for s in state
        if s.startswith(
            (
                "root=",
                "type=",
                "quantified=",
                "hypotheses=",
                "blocked=",
                "objects=",
                "dependencies=",
            )
        )
    ]


def transition(seq):
    last = "start"
    for token in seq:
        family = LOOKUP.get(token)
        if family and family != last:
            yield last, family
            last = family


def fit():
    from .deep_fit import features

    rows = json.loads(gzip.decompress((ROOT / "checkpoints/756.json.gz").read_bytes()))[
        "structural_traces"
    ]
    group = read("groups.json.gz")
    assert digest(rows) == group["source"] and len(rows) == 24749
    prior = load("model.json.gz")
    experiences = load("states.json.gz")
    assert len(rows) == len(experiences)
    paths = {a: v["path"] for a, v in prior["catalog"].items()}
    cursor = OUT / "training.json.gz"
    if cursor.exists():
        ck = json.loads(gzip.decompress(cursor.read_bytes()))
        assert ck["source"] == group["source"]
    else:
        ck = dict(
            source=group["source"],
            cursor=0,
            coarse={},
            fine=prior["weights"].copy(),
            transitions=0,
            expert=0,
            episodes=0,
        )
    # Every trajectory supplies structure. Only mapped decisions supply labels.
    for file in sorted(Path("deep").glob("graph-*.json.gz")):
        start = int(file.name[6:11])
        if start < ck["cursor"]:
            continue
        compressed = []
        for g in load(file.name):
            idx = g["index"]
            assert idx == ck["cursor"]
            state = features(g, [])
            pairs = Counter(transition(rows[idx][3]))
            compressed.append(
                [idx, state, [[a, b, n] for (a, b), n in sorted(pairs.items())]]
            )
            for (prev, choice), n in sorted(pairs.items()):
                update(
                    ck["coarse"],
                    coarse(state, prev),
                    sorted(FAMILY),
                    choice,
                    math.log1p(n),
                    0.015,
                )
                ck["transitions"] += n
            ck["episodes"] += bool(pairs)
            prev = "start"
            for s, actions, chosen, node, cost in experiences[idx]:
                # Conditional expert replay adds previous mechanism and graph context.
                if len(set(cost.values())) > 1:
                    assert cost[chosen] == min(cost.values())
                    for depth, item in enumerate(paths[chosen]):
                        parent = paths[chosen][:depth]
                        siblings = sorted(
                            {
                                paths[a][depth]
                                for a in actions
                                if paths[a][:depth] == parent
                            }
                        )
                        if len(siblings) > 1:
                            update(
                                ck["fine"],
                                s + ["previous=" + prev, "parent=" + str(parent)],
                                siblings,
                                item,
                                1,
                                0.015,
                            )
                    ck["expert"] += 1
                prev = chosen
            ck["cursor"] += 1
        assert all(
            math.isfinite(x) for key in ("coarse", "fine") for x in ck[key].values()
        )
        save("experience-%05d.json.gz" % start, compressed)
        save("training.json.gz", ck)
    assert ck["cursor"] == len(rows)
    save("learning.json", {k: v for k, v in ck.items() if k not in ("coarse", "fine")})
    print((OUT / "learning.json").read_text())


if __name__ == "__main__":
    fit()
