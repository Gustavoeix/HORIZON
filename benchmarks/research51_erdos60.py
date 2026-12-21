"""Exact finite checks of the local edit bound in docs/RESEARCH51-ERDOS60.md.

Mathematics research fixture, not a solver for the open conjecture.
The closed-edge threshold is not asserted by these calculations.
"""
from itertools import combinations
from math import comb, isqrt
from collections import Counter
from random import Random
import json


def neighborhood(n, edges):
    masks = [0] * n
    for a, b in edges:
        assert 0 <= a < b < n and not masks[a] & (1 << b)
        masks[a] |= 1 << b
        masks[b] |= 1 << a
    return masks


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask -= bit


def three_paths(masks, u, v):
    assert u != v and not masks[u] & (1 << v)
    return sum((masks[x] & masks[v]).bit_count() for x in bits(masks[u]))


def cycles(masks):
    s = sum(comb((a & b).bit_count(), 2) for a, b in combinations(masks, 2))
    assert s % 2 == 0
    return s // 2


def polarity(q):
    assert type(q) is int and 2 <= q <= 31 and all(q % k for k in range(2, isqrt(q)+1))
    pts = [(1,a,b) for a in range(q) for b in range(q)] + [(0,1,a) for a in range(q)] + [(0,0,1)]
    edges = {(i,j) for i,j in combinations(range(len(pts)), 2)
             if sum(x*y for x,y in zip(pts[i],pts[j])) % q == 0}
    return len(pts), edges


def finite_replay():
    rng = Random(51)
    rows = []
    for q in (2, 3, 5, 7, 17):
        n, e = polarity(q)
        m = neighborhood(n, sorted(e))
        assert cycles(m) == 0
        assert len(e) == q * (q+1)**2 // 2
        nonedges = sorted(set(combinations(range(n), 2))-e)
        spectrum = Counter(three_paths(m,*f) for f in nonedges)
        assert min(spectrum) == q-1
        checked = 0
        for s in range(q-1):
            for _ in range(4):
                es = set(rng.sample(sorted(e), s))
                add = set(rng.sample(nonedges, s+1))
                sub = neighborhood(n, sorted(e-es))
                vals = [three_paths(sub,*f) for f in add]
                local = sum(vals)
                assert all(x >= q-1-s for x in vals)
                assert local >= q-1
                assert cycles(neighborhood(n, sorted((e-es)|add))) >= local
                checked += 1
        # Directly verify the novel reduction statement on every nonedge of
        # this small base by counting paths; raw bit masks are exact.
        rows.append({"q":q,"vertices":n,"base_edges":len(e),"path_spectrum":dict(sorted(spectrum.items())),
                     "edit_controls":checked})
    return rows


if __name__ == "__main__":
    print(json.dumps({"scope":"verified finite controls only","rows":finite_replay()},indent=2))
