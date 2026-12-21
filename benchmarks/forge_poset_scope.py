"""Standalone bounded acceptance audit, not an unaided-host comparison.
Run at repository root: python -m benchmarks.forge_poset_scope
"""
import json
from fractions import Fraction
from itertools import combinations, product
from frontier.forge.engine import research, verify


def audit():
    pairs = list(combinations(range(5), 2))
    unique = set()
    yes = no = checked = 0
    for mask in range(1 << len(pairs)):
        edges = {edge for j, edge in enumerate(pairs) if mask >> j & 1}
        for t in range(5):
            edges.update((a,b) for a,b in pairs if (a,t) in edges and (t,b) in edges)
        key = tuple(sorted(edges))
        if key in unique:
            continue
        unique.add(key)
        perm = [4,1,3,0,2]
        rel = [[perm[a],perm[b]] for a,b in key]
        goal = {"kind":"poset_order_count","order":5,"relations":rel}
        receipt = research(goal,budget=10000,evaluation=True)
        if receipt["status"] != "verified":
            if receipt["status"] != "open":
                raise AssertionError(receipt["status"])
            no += 1
            continue
        if not verify(goal,receipt["certificate"])["accepted"]:
            raise AssertionError("accepted without replay")
        yes += 1
        for n in range(4):
            value = sum(Fraction(c)*n**j for c,(j,) in receipt["result"]["terms"])
            direct = sum(all(row[a]<=row[b] for a,b in rel)
                         for row in product(range(n),repeat=5))
            if value != direct:
                raise AssertionError((rel,n,value,direct))
            checked += 1
    return {"natural_label_compatible_orders_on_five_vertices":len(unique),
            "all_n_polynomial_verified":yes, "open":no, "finite_enumeration_checks":checked}


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True))
