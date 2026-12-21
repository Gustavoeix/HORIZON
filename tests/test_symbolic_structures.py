import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

from frontier.harness import invoke
from logos.structures import analyze


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "symbolic-diagram.json"


def spec(objects,maps,hypotheses,goal):
    return dict(kind="symbolic_diagram",objects=objects,
                maps={k:dict(source=a,target=b) for k,(a,b) in maps.items()},
                hypotheses=hypotheses,goal=goal)


class SymbolicStructures(TestCase):
    def test_composed_example_through_public_command(self):
        req=json.loads(EXAMPLE.read_text())
        proof=invoke("FRONTIER STRUCTURE",req)
        self.assertEqual(proof["status"],"proved")
        self.assertIn("explicit hypotheses",proof["scope"])
        nodes=proof["certificate"]["proof"]["nodes"]
        rules={n["rule"] for n in nodes.values()}
        self.assertTrue({"compose","product_map","transport","hypothesis"} <= rules)
        rechecked=invoke("FRONTIER STRUCTURE",dict(req,certificate=proof["certificate"]))
        self.assertEqual(rechecked["status"],"proved")
        changed=deepcopy(req)
        changed["structure_spec"]["hypotheses"].pop()
        self.assertEqual(invoke("STRUCTURE",changed)["status"],"open")
        self.assertEqual(invoke("STRUCTURE",dict(changed,certificate=proof["certificate"]))["status"],"rejected")

    def test_certificate_rejects_missing_cycles_and_forged_rules(self):
        s=json.loads(EXAMPLE.read_text())["structure_spec"]
        good=analyze(s)["certificate"]
        for change in ("rule","missing","cycle","distractor"):
            cert=deepcopy(good)
            p=cert["proof"]
            if change=="rule":
                p["nodes"][p["root"]]["rule"]="hypothesis"
            elif change=="missing":
                del p["nodes"][p["root"]]
            elif change=="cycle":
                p["nodes"][p["root"]]["premises"]=[p["root"]]
            else:
                p["nodes"]["extra"]={"claim":["continuous","h"],"rule":"identity","premises":[]}
            self.assertEqual(analyze(s,certificate=cert)["status"],"rejected")
        self.assertEqual(analyze(s,budget=1,certificate=good)["status"],"open")

    def test_typed_product_beta_and_associativity(self):
        c={"Q":["poset"],"R":["poset"],"S":["poset"],"T":["poset"]}
        f={"f":("Q","R"),"g":("R","S"),"h":("S","T"),"t":("Q","T")}
        a=["compose","h",["compose","g","f"]]
        b=["compose",["compose","h","g"],"f",["id","Q"]]
        case=spec(c,f,[],["equal",a,b])
        self.assertEqual(analyze(case)["status"],"proved")
        prod=["product","R","T"]
        beta=spec(c,f,[],["equal",["compose",["fst",prod],["pair","f","t"]],"f"])
        self.assertEqual(analyze(beta)["status"],"proved")
        with self.assertRaises(ValueError):
            analyze(spec(c,f,[],["monotone",["compose","f","g"]]))
        with self.assertRaises(ValueError):
            analyze(spec(c,f,[],["equal","f","t"]))
        with self.assertRaises(ValueError):
            analyze(spec(c,f,[],["continuous","f"]))

    def test_lattice_homomorphisms_and_order_structure(self):
        c={k:["lattice"] for k in ("P","Q","R")}
        f={"f":("P","Q"),"g":("Q","R")}
        d=spec(c,f,[["lattice_hom","f"],["lattice_hom","g"]],
               ["monotone",["compose","g","f"]])
        self.assertEqual(analyze(d)["status"],"proved")
        d["goal"]=["order_isomorphism",["compose","g","f"]]
        self.assertEqual(analyze(d)["status"],"open")
        d["hypotheses"]=[["order_isomorphism","f"],["order_isomorphism","g"]]
        self.assertEqual(analyze(d)["status"],"proved")

    def test_algebra_preconditions(self):
        c={k:["group"] for k in ("A","B","C")}
        d=spec(c,{"f":("A","B"),"g":("B","C")},
               [["group_hom","f"],["group_hom","g"]],["monoid_hom",["compose","g","f"]])
        self.assertEqual(analyze(d)["status"],"proved")
        d["goal"]=["ring_hom","f"]
        with self.assertRaises(ValueError):
            analyze(d)

    def test_one_sided_inverse_and_totality(self):
        c={"S":["set"],"T":["set"]}
        h=[["equal",["compose","g","f"],["id","S"]]]
        d=spec(c,{"f":("S","T"),"g":("T","S")},h,["injective","f"])
        self.assertEqual(analyze(d)["status"],"proved")
        d["goal"]=["surjective","g"]
        self.assertEqual(analyze(d)["status"],"proved")
        d["goal"]=["surjective","f"]
        self.assertEqual(analyze(d)["status"],"open")

    def test_independent_finite_countermodel_of_invalid_converse(self):
        # A continuous bijection from the discrete topology to the indiscrete
        # topology need not be a homeomorphism. They are truly different.
        d=spec({"S":["topology"],"T":["topology"]},{"f":("S","T")},
               [["continuous","f"],["bijective","f"]],["homeomorphism","f"])
        self.assertEqual(analyze(d)["status"],"open")
        finite=dict(
            carriers={"S":["a","b"],"T":["x","y"]},
            operations={"f":{"args":["S"],"result":"T","values":["x","y"]}},
            topologies={"discrete":{"sort":"S","opens":[[],["a"],["b"],["a","b"]]},
                        "indiscrete":{"sort":"T","opens":[[],["x","y"]]}},
            query={"kind":"homeomorphism","source":"discrete","target":"indiscrete","function":"f"})
        verdict=analyze(finite)
        self.assertEqual(verdict["status"],"refuted")
        self.assertEqual(verdict["evidence"]["failed_law"],"inverse continuity")
        self.assertEqual(analyze(d,certificate=verdict["certificate"])["status"],"rejected")
        self.assertEqual(finite["query"]["kind"],"homeomorphism")
        finite["query"]["kind"]="continuous"
        self.assertEqual(analyze(finite)["status"],"proved")
