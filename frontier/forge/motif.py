"""Discover exact subgraph counts by deleting interchangeable vertices.

The counts are non-induced copies in arbitrary finite simple graphs. A text
match proposes only a separate auxiliary problem, never an interpretation
of the full conjecture.
"""
from itertools import combinations, permutations
from math import factorial, comb
import re

from .logic import Fuel, Limit, need

KIND = "motif_count_identity"


def related(statement):
    """Recognize a literal cycle or complete bipartite graph in ex(n,H)."""
    m = re.search(r"\bex\s*\(\s*n\s*,\s*(?:C_?(\d{1,2})|K_?\{(\d),(\d)\})\s*\)", statement)
    if not m:
        return None
    if m[1]:
        n = int(m[1])
        if not 3 <= n <= 7:
            return None
        edges = [[i, (i+1) % n] for i in range(n)]
    else:
        a, b = int(m[2]), int(m[3])
        n = a+b
        if min(a,b) < 1 or n > 7:
            return None
        edges = [[i,j] for i in range(a) for j in range(a,n)]
    return dict(kind=KIND, vertices=n, edges=edges)


def _parse(p):
    need(set(p) == {"kind", "vertices", "edges"} and p["kind"] == KIND)
    n = p["vertices"]
    need(type(n) is int and 2 <= n <= 7 and type(p["edges"]) is list and 1 <= len(p["edges"]) <= 21)
    adj = [set() for _ in range(n)]
    for e in p["edges"]:
        need(type(e) is list and len(e) == 2 and all(type(x) is int and 0 <= x < n for x in e))
        a,b = e
        need(a != b and b not in adj[a])
        adj[a].add(b)
        adj[b].add(a)
    need(all(adj))
    return adj


def _profile(n, edges, a, r):
    adj = [set() for _ in range(n)]
    for x,y in edges:
        adj[x].add(y)
        adj[y].add(x)
    sums = [len(set.intersection(*(adj[x] for x in block))) for block in combinations(range(n), a)]
    count = sum(comb(c, r) for c in sums) // (1 + int(a == r))
    return sorted(map(len, adj)), count


def _experiment(a, r, budget):
    """Attack degree sufficiency exactly one edge above a finite extremum."""
    n = min(6, a+r+2)
    edges = list(combinations(range(n), 2))
    fuel = Fuel(budget)
    if a+r > n:
        return None, 0
    try:
        # In an avoiding graph every a-set has at most r-1 neighbours.
        # Balance the degree sequence to minimize the binomial moment.
        for m in range(len(edges), -1, -1):
            fuel.take()
            q, rem = divmod(2*m, n)
            if n*comb(q,a)+rem*comb(q,a-1) <= (r-1)*comb(n,a):
                break
        pair = None
        for size in range(m, -1, -1):
            seen, clash = {}, None
            for sub in combinations(edges, size):
                fuel.take()
                degrees, count = _profile(n, sub, a, r)
                if not count:
                    if pair:
                        return dict(n=n, avoiding=list(map(list,sub)), examples=[
                            list(map(list,g)) for g in pair]), fuel.used
                    break
                seq = tuple(degrees)
                if seq in seen and seen[seq][0] != count:
                    clash = seen[seq][1], sub
                seen[seq] = count, sub
            pair = clash
    except Limit:
        pass
    return None, fuel.used


def _check_experiment(a, r, packet):
    need(type(packet) is dict and set(packet) == {"n","avoiding","examples"})
    n = packet["n"]
    need(type(n) is int and a+r <= n <= 6)
    all_edges = list(combinations(range(n),2))
    # Independent oracle. Enumerate complete cross-edge sets, removing
    # duplicates from exchange of two equal-sized shores.
    copies = {frozenset(tuple(sorted((u,v))) for u in left for v in right)
              for left in combinations(range(n),a)
              for right in combinations(sorted(set(range(n))-set(left)),r)}

    def read(rows):
        need(type(rows) is list and all(type(e) is list and len(e) == 2
             and all(type(x) is int for x in e) and tuple(e) in all_edges for e in rows))
        edges = set(map(tuple,rows))
        need(len(edges) == len(rows))
        return edges

    lower = read(packet["avoiding"])
    size = len(lower)+1
    need(not any(h <= lower for h in copies))
    need(type(packet["examples"]) is list and len(packet["examples"]) == 2)
    x, y = map(read, packet["examples"])
    need(len(x) == len(y) == size)
    def degrees(g):
        return sorted(sum(i in e for e in g) for i in range(n))
    counts = [sum(h <= g for h in copies) for g in (x,y)]
    need(degrees(x) == degrees(y) and counts[0] != counts[1])
    for sub in combinations(all_edges, size):
        edges = set(sub)
        need(any(h <= edges for h in copies), "claimed extremum too small")
    return dict(n=n, extremal_edges=len(lower), edges=size, degrees=degrees(x), copy_counts=counts,
                scope="degree sequence does not determine the exact count at this order")


def discover(problem, *, budget):
    fuel = Fuel(budget)
    try:
        adj = _parse(problem)
        n = len(adj)
        # Generate competing representations, including asymmetric orientations.
        # Prefer nonlinear moments with a smaller unlabelled core.
        blocks = {}
        for i, row in enumerate(adj):
            fuel.take()
            blocks.setdefault(tuple(sorted(row)), []).append(i)
        candidates = sorted(blocks.values(), key=lambda t: (-len(t), t))
        twins = candidates[0]
        count = 0
        for order in permutations(range(n)):
            fuel.take()
            if all({order[j] for j in adj[i]} == adj[order[i]] for i in range(n)):
                count += 1
        cert = dict(remove=twins, symmetries=count)
        other = set(range(n)) - set(twins)
        if set(adj[twins[0]]) == other and all(adj[i] == set(twins) for i in other):
            experiment, used = _experiment(len(other), len(twins), budget-fuel.used)
            fuel.take(used)
            if experiment:
                cert["experiment"] = experiment
        if budget > fuel.used:
            from .correspondence import dual
            analogy, spent = dual(problem, budget-fuel.used)
            fuel.take(spent)
            if analogy:
                cert["dual"] = analogy
        if len(twins) == len(other) == 2 and set(adj[twins[0]]) == other and all(
                adj[i] == set(twins) for i in other):
            from .envelopes import frontier
            envelope, spent = frontier(budget-fuel.used)
            fuel.take(spent)
            if envelope:
                cert["envelope"] = envelope
        return dict(work=fuel.used, certificate=cert)
    except (Limit, ValueError, TypeError, KeyError):
        return dict(work=fuel.used, certificate=None, reason="invalid pattern or exhausted symmetry search")


def verify(p, c):
    adj = _parse(p)
    n = len(adj)
    need(type(c) is dict and set(c) - {"experiment","dual","envelope"} == {"remove", "symmetries"})
    removed = c["remove"]
    need(type(removed) is list and 1 <= len(removed) < n and
         all(type(i) is int and 0 <= i < n for i in removed) and len(set(removed)) == len(removed))
    boundary = adj[removed[0]]
    need(not boundary.intersection(removed) and all(adj[i] == boundary for i in removed))
    pairs = list(combinations(range(n), 2))
    aut = sum(all((j in adj[i]) == (f[j] in adj[f[i]]) for i,j in pairs)
              for f in permutations(range(n)))
    need(type(c["symmetries"]) is int and c["symmetries"] == aut)
    r = len(removed)
    core = sorted(set(range(n))-set(removed))
    a = len(core)
    factor = aut // factorial(r)
    theory = dict(core=core, boundary=sorted(boundary), moment=r,
                  index="injective edge-preserving maps f of the induced core",
                  observable="c(f) counts unused common neighbours of f(boundary)",
                  copies_multiplier=factor,
                  identity=f"{factor} * copies = sum_f binom(c(f),{r})")
    if set(core) == boundary and all(adj[i] == set(removed) for i in core):
        # The index reduces to unordered a-subsets. Count (A, common
        # neighbour) pairs in reverse, then subtract the discrete supporting
        # line through r-1 and r. Keep the full nonnegative defect.
        factor //= factorial(a)
        theory.update(index=f"all unordered {a}-subsets A of host vertices",
                      observable="c(A) is the common-neighbour count of A",
                      copies_multiplier=factor,
                      identity=f"{factor} * copies = sum_A binom(c(A),{r})",
                      defect=f"D = sum_A [binom(c(A),{r}) - c(A) + {r-1}] >= 0",
                      consequence=f"{factor} * copies = sum_v binom(deg(v),{a}) - {r-1} * binom(n,{a}) + D")
        if a == r == 2:
            theory.update(decomposition="2 * copies = 2*m^2/n - m - n*(n-1)/2 + V/2 + D",
                          variance="V = sum_v (deg(v) - 2*m/n)^2",
                          residual="D counts zero-codegree pairs plus sum of (c-1)*(c-2)/2 for c >= 3")
        if "experiment" in c:
            theory["separation"] = _check_experiment(a, r, c["experiment"])
    else:
        need("experiment" not in c)
    if "envelope" in c:
        from .envelopes import replay as check_envelope
        need("decomposition" in theory, "requires the four-cycle identity")
        theory["supersaturation"] = check_envelope(c["envelope"])
    if "dual" in c:
        from .correspondence import verify as replay
        dual = c["dual"]
        need(set(dual) == {"problem", "receipt"})
        need(dual["receipt"]["edges"] == [sorted(e) for e in p["edges"]])
        check = replay(dual["problem"], dual["receipt"])
        need(check["accepted"])
        theory["analogue"] = dict(equations=dual["problem"]["equations"], theory=check["theory"],
                                  gap="Edge sums permit coincidences. Injective counts require a collision correction.")
    return dict(accepted=True, polarity="proof", scope="non-induced unlabelled copies in every nonempty finite simple graph",
                theory=theory)
