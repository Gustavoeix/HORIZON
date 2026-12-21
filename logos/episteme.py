"""EPISTEME 1.0. Typed shift-word induction on bipartite translation graphs."""

from itertools import combinations, permutations
from math import gcd
from .morphe import key

SHIFTS = ((0, 0), (1, 0), (0, 1))


def difference(p, q):
    x, y = p[0] - q[0], p[1] - q[1]
    return (x, y) if (x, y) > (0, 0) else (-x, -y)


def det(a, b):
    return a[0] * b[1] - a[1] * b[0]


def subgroup(rows):
    # Index from maximal minors, or content on a primitive line.
    if not rows:
        return lambda v: v == (0, 0)
    index = gcd(*(det(a, b) for a, b in combinations(rows, 2)))
    if index:
        return lambda v: all(det(v, r) % index == 0 for r in rows)
    unit = gcd(*(x for row in rows for x in row))
    return lambda v: det(rows[0], v) == 0 and gcd(*v) % unit == 0


def walk(word):
    p = (0, 0)
    sides = [[], []]
    for i, o in enumerate(word):
        sides[i % 2].append(p)
        x, y = SHIFTS[o]
        s = (-1) ** i
        p = p[0] + s * x, p[1] + s * y
    return p, {difference(a, b) for side in sides for a, b in combinations(side, 2)}


def contract(word, contains):
    delta, guards = walk(word)
    if contains(delta) and not any(map(contains, guards)):
        return sorted(guards)


def generalize(a, b):
    """Least general generalization of like-sorted ASTs with shared holes."""
    holes = {}

    def visit(x, y):
        if x == y:
            return x
        if x[0] != y[0]:
            raise ValueError("sort mismatch")
        if len(x) == len(y) and x[1] == y[1]:
            return x[:2] + [visit(i, j) for i, j in zip(x[2:], y[2:])]
        return holes.setdefault(key([x, y]), [x[0], "$" + str(len(holes))])

    return visit(a, b)


def tree(w):
    return ["walk", "compose", *[["shift", i] for i in w]]


def search(n, contains, stats, cap):
    pos = [[(0, 0)], []]

    def dfs(w, p):
        for a, (x, y) in enumerate(SHIFTS):
            if stats["expanded"] >= cap:
                return
            if w and w[-1] == a:
                continue
            stats["expanded"] += 1
            i = len(w) % 2
            q = p[0] + (-1) ** i * x, p[1] + (-1) ** i * y
            if len(w) + 1 == n:
                if contains(q):
                    yield w + (a,)
            elif not any(contains(difference(q, r)) for r in pos[1 - i]):
                pos[1 - i].append(q)
                yield from dfs(w + (a,), q)
                pos[1 - i].pop()

    yield from dfs((), (0, 0))


def evolve(words, n):
    # Relabel, cross at a common parity, mutate. All offspring need fresh guards.
    pool = [w for w in words if len(w) == n][:12]
    yield from pool
    for w in pool:
        for p in permutations(range(3)):
            yield tuple(p[a] for a in w)
        for i in range(2, n, 2):
            for v in pool:
                yield w[:i] + v[i:]
            for a in range(3):
                yield w[:i] + (a,) + w[i + 1 :]


def features(w):
    d, g = walk(w)
    return [1, len(w) / 16, len(g) / 24, int(d == (0, 0)), len(set(w)) / 3]


from .paideia import network


def predict(theta, w):
    return network(theta, "translation", features(w))


def train(samples, theta):
    for w, y in samples:
        network(theta, "translation", features(w), int(y))
    return theta


def plan(rows, lengths, library, theta, cap):
    from itertools import islice

    contains = subgroup(rows)
    stats = dict(expanded=0, rejected=0)
    if any(contains(difference(a, b)) for a, b in combinations(SHIFTS, 2)):
        return [], [], stats, []
    samples = []
    for n in lengths:
        options = {}
        for w in dict.fromkeys(evolve(library, n)):
            guards = contract(w, contains)
            samples.append((w, guards is not None))
            if guards is None:
                stats["rejected"] += 1
            else:
                options[w] = guards
        if not options:
            for w in islice(search(n, contains, stats, cap), 8):
                options[w] = contract(w, contains)
        if options:

            def cost(w):
                risks = [v for v in options[w] if v not in {(0, 1), (1, 0), (1, -1)}]
                return (len(risks), -predict(theta, w), w)

            w = min(options, key=cost)
            stats.update(
                reused=w in library, alternatives=len(options), guards=len(options[w])
            )
            return list(w), options[w], stats, samples
    return None, [], stats, samples


def instantiate(schemas):
    """Bound instantiations of a shared-hole schema, preserving identity."""
    from itertools import product

    for s in schemas.values():
        args = [a[1] for a in s["pattern"][2:]]
        holes = sorted({v for v in args if isinstance(v, str)})
        if len(holes) > 4:
            continue
        for values in product(range(3), repeat=len(holes)):
            env = dict(zip(holes, values))
            w = tuple(env.get(i, i) for i in args)
            if all(a != b for a, b in zip(w, w[1:] + w[:1])):
                yield w


def induce(w, events):
    """Learn a short conjunctive guard from observed quotient collisions."""
    delta, g = walk(w)
    negatives = set()
    positives = 0
    for event in events:
        member = subgroup([tuple(x) for x in event["context"]])
        if not member(delta):
            continue
        violated = frozenset(x for x in g if member(x))
        if violated:
            negatives.add(violated)
        else:
            positives += 1
    count = len(negatives)
    clause = []
    while negatives:
        v = max(sorted(g), key=lambda v: sum(v in s for s in negatives))
        clause.append(v)
        negatives = {s for s in negatives if v not in s}
    return dict(
        nonzero=clause,
        positives=positives,
        negative_patterns=count,
        status="sample_only",
    )


def prioritize(lib, rows):
    member = subgroup([tuple(x) for x in rows])

    def priority(p):
        rule = p["induced"]
        return (
            not member(p["requires_zero"]),
            any(member(x) for x in rule["nonzero"]),
            len(rule["nonzero"]),
            -rule["positives"],
            p["word"],
        )

    return [tuple(p["word"]) for p in sorted(lib["programs"].values(), key=priority)]
