"""Controls for content-aware LOGOS proof-search scheduling."""
from collections import deque
from types import SimpleNamespace
import json
import unittest

from logos.goal_distance import _estimate, _UNKNOWN
from logos.search import check, explore, moves


def goal(context, target):
    return SimpleNamespace(gamma=tuple(context), G=(target,))


def bfs(start, cap=512):
    q = deque([(start, 0)])
    seen = {start}
    while q and len(seen) <= cap:
        state, d = q.popleft()
        if not state:
            return d
        for _, nxt in moves(state):
            if nxt not in seen:
                q.append((nxt, d + 1))
                seen.add(nxt)
    return None


class StructuralSearch(unittest.TestCase):
    def test_relaxed_hyperedges(self):
        rule = ("implies", ("and", "a", "b"), "c")
        self.assertEqual(_estimate(("a", "b", rule), "c"), 2)
        self.assertEqual(_estimate(("a", rule), "c"), _UNKNOWN)

    def test_guided_and_legacy_equal_budget(self):
        # Forward distractors precede a short relevant Horn chain.
        ctx = ("p", *(("implies", "p", "d%d" % i) for i in range(8)),
               ("implies", "p", "q"), ("implies", "q", "r"))
        s = goal(ctx, "r")
        d = {"algorithm": "beam", "width": 1}
        a = explore(s, dict(d, search_heuristic="legacy"), 4)
        b = explore(s, d, 4)
        self.assertNotIn("path", a)
        self.assertTrue(check(s, b))
        self.assertFalse(check(s, dict(b, path=b["path"][:-1])))

    def test_astar_certified_shortest_and_unit_lower_bound(self):
        for s in [goal(("p", "q"), ("and", "p", "q")),
                  goal(("p", ("implies", "p", "r")), "r"),
                  goal((("or", "p", "q"), ("implies", "p", "r"),
                        ("implies", "q", "r")), "r")]:
            start = ((s.gamma, s.G[0]),)
            for _, t in moves(start):
                self.assertGreaterEqual(len(t)+1, len(start))
            r = explore(s, {"algorithm": "astar"}, 500)
            self.assertTrue(check(s, r))
            self.assertEqual(len(r["path"]), bfs(start))

    def test_unknown_is_not_refutation_and_resume_after_serialization(self):
        s = goal(("a",), "b")
        self.assertNotIn("path", explore(s, {"algorithm": "best"}, 10))
        s = goal(("p", ("implies", "p", "q"), ("implies", "q", "r")), "r")
        d = {"algorithm": "astar"}
        first = explore(s, d, 1)
        cur = json.loads(json.dumps(first["cursor"]))
        resumed = explore(s, d, 40, cur)
        self.assertTrue(check(s, resumed))
        self.assertEqual(json.dumps(resumed["path"]), json.dumps(explore(s, d, 41)["path"]))
