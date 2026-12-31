from itertools import combinations, permutations
from unittest import TestCase
from unittest.mock import patch

from frontier.forge.canonical import canonical
from frontier.forge.ir import digest
from frontier.forge.logic import Fuel, Limit
from frontier.forge.strategy import semantic_key


def graph(n, edges):
    return dict(kind="graph_density_bound", vertices=n, edges=[list(e) for e in edges])


def cycle(n, offset=0):
    return [(i+offset, (i+1)%n+offset) for i in range(n)]


def key(p):
    return semantic_key(p, {})


class Canonical(TestCase):
    def test_cycles_twins_and_components(self):
        for p in [graph(24, cycle(24)), graph(32, cycle(32)),
                  graph(24, [(u,v) for u in range(12) for v in range(12,24)]),
                  graph(24, cycle(12)+cycle(12,12))]:
            n = p["vertices"]
            q = graph(n, [((5*j+1)%n,(5*i+1)%n) for i,j in reversed(p["edges"])])
            self.assertNotEqual(digest(p), digest(q))
            for kind in ("motif_count_identity", "graph_density_bound"):
                self.assertEqual(key(dict(p,kind=kind)), key(dict(q,kind=kind)))
        # Same local colours, same size and degree. Different connectivity.
        self.assertNotEqual(key(graph(24,cycle(24))), key(graph(24,cycle(12)+cycle(12,12))))
        # Two connected cubic graphs, only one contains triangles.
        cube = [(u,v) for u,v in combinations(range(8),2) if u^v in (1,2,4)]
        other = [(i+k,j+k) for i,j in combinations(range(4),2) if (i,j)!=(0,1)
                 for k in (0,4)] + [(0,4),(1,5)]
        self.assertNotEqual(key(graph(8,cube)), key(graph(8,other)))

    def test_many_variables_across_languages(self):
        names = ["v"+str(i) for i in range(16)]
        clauses = ["P("+a+","+b+")" for a,b in zip(names,names[1:])]
        p = dict(kind="relational_consequence", axioms=[], goal=" & ".join(clauses)+" -> eq(v0,v15)")
        q = dict(kind="first_order_consequence", axioms=[],
                 goal="forall "+",".join(reversed(names))+". "+" & ".join(reversed(clauses))+" -> v15=v0")
        self.assertEqual(key(p), key(q))
        self.assertNotEqual(key(p), key(dict(q,goal=q["goal"].replace("v15=v0", "v15=v1"))))
        self.assertNotEqual(key(p), key(dict(q,goal=q["goal"].replace("P(v0,v1)", "P(v1,v0)"))))

    def test_distributed_conjunction_and_compound_equality(self):
        a = dict(kind="first_order_consequence", axioms=["forall x. P(x) -> (B(x) & C(x))"],
                 goal="forall x,y. f(x,g(y))=g(x) | B(y)")
        b = dict(a, axioms=["forall z. P(z) -> C(z)", "forall t. !P(t) | B(t)"],
                 goal="forall y,x. B(y) | g(x)=f(x,g(y))")
        self.assertEqual(key(a), key(b))
        self.assertNotEqual(key(a), key(dict(b, goal=b["goal"].replace("f(x,g(y))","f(y,g(x))"))))
        self.assertNotEqual(key(a), key(dict(b, goal=b["goal"].replace("g(x)","h(x)"))))

    def test_exhaustive_small_graph_oracle(self):
        edges = list(combinations(range(5),2))
        classes, inverse = {}, {}
        for mask in range(1, 2**len(edges)):
            selected = [e for i,e in enumerate(edges) if mask >> i & 1]
            expected = min(tuple(sorted(tuple(sorted((p[x],p[y]))) for x,y in selected))
                           for p in permutations(range(5)))
            actual = key(graph(5,selected))
            self.assertEqual(classes.setdefault(expected, actual), actual)
            self.assertEqual(inverse.setdefault(actual, expected), expected)

    def test_aborted_minima_never_used(self):
        p = graph(12,cycle(12))
        with self.assertRaises(Limit):
            canonical([("e", True, edge) for edge in p["edges"]], fuel=Fuel(30))
        with patch("frontier.forge.strategy.canonical", side_effect=Limit):
            self.assertEqual(key(p),digest(p))
