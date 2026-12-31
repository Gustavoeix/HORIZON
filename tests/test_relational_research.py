import json
import unittest
from copy import deepcopy
from itertools import product, combinations
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
from urllib.parse import unquote

from benchmarks.folding import cube, cycle, pattern
from benchmarks.relational import ramsey
from frontier.forge import engine
from horizon.harness import invoke
from horizon.prism.theory import investigate


def example(name):
    return json.loads((Path(__file__).parents[1]/"examples"/name).read_text())


class Relational(unittest.TestCase):
    def test_erdos_local_and_generalization(self):
        problem = example("prism-erdos60.json")["prism"]
        report = invoke("HORIZON PRISM THEORY",dict(target=problem,limit=10))
        general = report["generalization"]
        self.assertEqual(report["explanation"][-1]["concludes"],"contradiction")
        self.assertEqual(len(report["explanation"]),9)
        self.assertTrue(all(all(j<i for j in step["uses"]) for i,step in enumerate(report["explanation"])))
        self.assertEqual(general["problem"]["axioms"],problem["axioms"][2:])
        self.assertEqual(len(general["barriers"]),8)
        for item in general["barriers"]:
            verdict = engine.verify(item["problem"],item["certificate"])
            self.assertEqual(verdict["polarity"],"refutation")
        for item in report["generated"]+[general]:
            self.assertEqual(engine.verify(item["problem"],item["certificate"])["polarity"],"proof")

    def test_ramsey_both_directions(self):
        for n in (8,9):
            p = ramsey(3,4,n)
            out = engine.research(p,budget=1000000)
            c = out["certificate"]
            self.assertTrue(engine.verify(p,c)["accepted"])
            if n==8:
                self.assertEqual(out["status"],"refuted")
                m = c["receipt"]["model"]
                self.assertEqual(len(set(m["values"])),8)
                edges = {(i,j) for f,i,j in m["true"] if f=="E"}
                self.assertEqual(edges,{(y,x) for x,y in edges})
                self.assertFalse(any(all(e in edges for e in combinations(v,2)) for v in combinations(range(n),3)))
                self.assertFalse(any(all(e not in edges for e in combinations(v,2)) for v in combinations(range(n),4)))
                m["true"] = []
            else:
                self.assertEqual(out["status"],"verified")
                trace = c["receipt"]["trace"]
                mutated = deepcopy(c)
                mutated["receipt"]["trace"].pop()
                self.assertFalse(engine.verify(p,mutated)["accepted"])
                split = next(i for i in trace if type(i) is list)
                split[-1] = split[1]
            self.assertFalse(engine.verify(p,c)["accepted"])

    def test_no_unique_names_assumption(self):
        p = dict(kind="relational_consequence",axioms=[],goal="-> !eq(x,y)")
        out = engine.research(p,budget=1000)
        self.assertEqual(out["replay"]["order"],1)
        self.assertEqual(out["status"],"refuted")
        p["goal"] = "eq(x,y) & Red(x) -> Red(y)"
        self.assertEqual(engine.research(p,budget=1000)["status"],"verified")

    def test_small_structures_oracle(self):
        # All 16 binary relations on two elements, with all assignments to x,y.
        atoms = [("R(x,y)",lambda x,y:(x,y)),("R(y,x)",lambda x,y:(y,x)),
                 ("R(x,x)",lambda x,y:(x,x)),("R(y,y)",lambda x,y:(y,y))]
        assignments = list(product(range(2),repeat=2))
        for a,b in product(atoms,repeat=2):
            for symmetric in (False,True):
                p = dict(kind="relational_consequence",axioms=["R(x,y) -> R(y,x)"] if symmetric else [],
                         goal=a[0]+" -> "+b[0])
                ok = True
                for bits in product((False,True),repeat=4):
                    r = dict(zip(assignments,bits))
                    if symmetric and r[0,1]!=r[1,0]:
                        continue
                    ok &= all(not r[a[1](x,y)] or r[b[1](x,y)] for x,y in assignments)
                self.assertEqual(engine.research(p,budget=5000)["status"],"verified" if ok else "refuted")

    def test_consistency_and_limits(self):
        p = dict(kind="relational_consequence",axioms=["-> T(x)","T(x) ->"],goal="-> A(x)")
        self.assertEqual(engine.research(p,budget=10000)["status"],"open")
        for cap in (0,1,100):
            r = engine.research(ramsey(3,4,9),budget=cap)
            self.assertIsNone(r["certificate"])
            self.assertLessEqual(r["work"],cap)
        p["axioms"] = ["T(x) -> T(x,y)"]
        self.assertEqual(engine.research(p,budget=10000)["status"],"open")

    def test_transport_and_broken_argument(self):
        q = example("atlas-transfer.json")
        report = invoke("HORIZON ATLAS ACTIVATE",q)["literature"]["theory"]
        self.assertEqual(len(report["transfers"]),1)
        source = report["audits"][0]
        self.assertTrue(engine.verify(source["problem"],source["certificate"])["accepted"])
        c = report["composition"]["certificate"]
        self.assertTrue(engine.verify(q["target"],c)["accepted"])
        c["receipt"]["chain"][0][0] = "-> R(x,y)"
        self.assertFalse(engine.verify(q["target"],c)["accepted"])
        q["articles"][0]["steps"] = ["-> Div(x,y)"]
        other = investigate(q["target"],articles=q["articles"])
        self.assertEqual(other["audits"][0]["status"],"refuted_step")
        self.assertFalse(other["transfers"])
        self.assertIsNotNone(other["certificate"])

    def test_wrong_target_cannot_borrow(self):
        q = example("atlas-transfer.json")
        q["target"]["axioms"] = []
        r = investigate(q["target"],articles=q["articles"])
        self.assertFalse(r["transfers"])
        self.assertIn("model",r["certificate"]["receipt"])


class Density(unittest.TestCase):
    def test_folds(self):
        for p in (cube(4),cycle(10)):
            r = engine.research(p,budget=100000)
            self.assertEqual(r["replay"]["sizes"][-1],1)
            c = r["certificate"]
            bad = deepcopy(c)
            bad["receipt"]["folds"].pop()
            self.assertFalse(engine.verify(p,bad)["accepted"])
            c["receipt"]["folds"][0][1] = []
            self.assertFalse(engine.verify(p,c)["accepted"])

    def test_mixed_and_isolated(self):
        p = pattern(9,[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(5,7)])
        r = engine.research(p,budget=10000)
        self.assertTrue(r["replay"]["accepted"])
        c = r["certificate"]
        c["receipt"]["parts"].pop()
        self.assertFalse(engine.verify(p,c)["accepted"])

    def test_odd_cycle_and_new_pendant_proof(self):
        self.assertEqual(engine.research(cycle(5),budget=10000)["status"],"open")
        p = pattern(5,[(0,1),(1,2),(2,3),(3,0),(0,4)])
        r = engine.research(p,budget=10000)
        self.assertEqual(r["status"], "verified")
        self.assertEqual(r["replay"]["theory"]["extensions"][0]["add_edges"], 2)


class Bibliography(unittest.TestCase):
    def test_cycle_and_cap(self):
        refs = {"10.1234/a":["10.1234/b","10.1234/b","https://invalid"],
                "10.1234/b":["10.1234/a","10.1234/c"],"10.1234/c":[]}
        def get(url,timeout):
            self.assertTrue(url.startswith("https://api.crossref.org/works/"))
            key = unquote(url.split("/")[-1])
            record = dict(DOI=key,title=["graph theory"],reference=[dict(DOI=i) for i in refs[key]])
            return BytesIO(json.dumps(dict(message=record)).encode())
        q = dict(seeds=["10.1234/A"],depth=3,max_lookups=2,focus="private conjecture")
        with patch("horizon.lens.urlopen",side_effect=get) as fetch:
            r = invoke("ATLAS ACTIVATE LITERATURE",q)
            self.assertEqual((r["lookups"],r["pending"]),(2,1))
            self.assertEqual(fetch.call_count,2)
            self.assertNotIn("private",str(fetch.call_args_list))
            with self.assertRaises(PermissionError):
                invoke("ATLAS LITERATURE",q)
