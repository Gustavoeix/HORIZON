"""Independent oracle: enumerate partitions of fragments, not endpoint merges."""
from collections import Counter
from itertools import permutations
import unittest
from harness.math_operators import glue


def edges(p):
    return [frozenset((u, v)) for u, v in zip(p, p[1:])]


def is_path_union(parts):
    e = [x for p in parts for x in edges(p)]
    adj = {}
    for edge in e:
        a, b = tuple(edge)
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    if not adj or len(set(e)) != len(e) or len(e) != len(adj) - 1:
        return False
    if max(map(len, adj.values())) > 2:
        return False
    seen = set()
    stack = [next(iter(adj))]
    while stack:
        v = stack.pop()
        if v not in seen:
            seen.add(v)
            stack.extend(adj[v] - seen)
    return len(seen) == len(adj)


def partitions(parts):
    if not parts:
        yield []
        return
    p, *tail = parts
    for blocks in partitions(tail):
        yield [[p]] + blocks
        for i in range(len(blocks)):
            yield blocks[:i] + [[p] + blocks[i]] + blocks[i+1:]


def optimum(parts):
    return min(len(blocks) for blocks in partitions(parts)
               if all(is_path_union(group) for group in blocks))


def independent_witness(parts, paths, bound):
    if not paths or len(paths) > bound:
        return False
    if any(len(p) < 2 or len(p) != len(set(p)) for p in paths):
        return False
    edge_mult = lambda ps: Counter(e for p in ps for e in edges(p))
    if edge_mult(parts) != edge_mult(paths):
        return False
    # A valid cover may still illegally split an original fragment.
    return all(any(tuple(path[i:i+len(fragment)]) in
                   (tuple(fragment), tuple(reversed(fragment)))
                   for path in paths for i in range(len(path) - len(fragment) + 1))
               for fragment in parts)


def instances4():
    candidates = [p for n in (2, 3, 4) for p in permutations(range(4), n)
                  if p[0] < p[-1]]
    def gen(start, stack, used):
        if stack:
            yield stack
        for i in range(start, len(candidates)):
            p = candidates[i]
            new = set(edges(p))
            if not (new & used):
                yield from gen(i+1, stack+[p], used|new)
    yield from gen(0, [], set())


class Exhaustive(unittest.TestCase):
    def test_every_disjoint_path_family_on_four_labeled_vertices(self):
        for parts in instances4():
            expected = optimum(parts)
            for bound in range(1, len(parts)+1):
                data = {"pieces": [list(p) for p in parts], "max_paths": bound,
                        "search_limit": 10000}
                r = glue.solve(data)
                self.assertEqual(r["status"], "witness" if expected <= bound else "exhausted", data)
                if r["status"] == "witness":
                    self.assertTrue(independent_witness(parts, r["paths"], bound), (data, r))

    def test_illegal_cut_has_right_edges_but_is_not_a_gluing(self):
        parts = [[0,1,2], [1,3]]
        self.assertFalse(independent_witness(parts, [[0,1,3], [1,2]], 2))

    def test_touching_interior_cannot_be_a_single_path(self):
        parts = [[0,1,2], [1,3,4]]
        self.assertEqual(optimum(parts), 2)
        self.assertEqual(glue.solve({"pieces": parts, "max_paths": 1})["status"], "exhausted")


if __name__ == "__main__":
    unittest.main()
