from copy import deepcopy
from itertools import product, combinations
from unittest import TestCase

from logos.structures import analyze


def powerset(values):
    return [list(xs) for k in range(len(values)+1) for xs in combinations(values,k)]


def binary(sort, values):
    return {"args":[sort,sort],"result":sort,"values":values}


class FiniteStructures(TestCase):
    def replay(self,spec,expected):
        actual=analyze(spec)
        self.assertEqual(actual["status"],expected)
        self.assertEqual(actual["scope"],"submitted finite structure only")
        self.assertEqual(actual,analyze(spec,certificate=actual["certificate"]))
        return actual

    def test_every_two_element_algebra(self):
        n_monoid=0
        n_group=0
        for row in product(["e","g"],repeat=4):
            s=dict(carriers={"G":["e","g"]},operations={"times":binary("G",list(row))},
                   query=dict(kind="monoid",operation="times",identity="e"))
            n_monoid += analyze(s)["status"] == "proved"
            s["query"]["kind"]="commutative_group"
            n_group += analyze(s)["status"] == "proved"
        self.assertEqual((n_monoid,n_group),(2,1))

    def test_ring_exact_and_counterexample(self):
        s=dict(carriers={"R2":["z","u"]},
               operations={"sum2":binary("R2",["z","u","u","z"]),
                           "prod2":binary("R2",["z","z","z","u"])},
               query=dict(kind="ring",addition="sum2",multiplication="prod2",zero="z",one="u"))
        receipt=self.replay(s,"proved")
        self.assertEqual(analyze(s,budget=1)["status"],"open")
        changed=deepcopy(s)
        changed["operations"]["prod2"]=changed["operations"]["sum2"]
        changed["query"]["one"]="z"
        answer=self.replay(changed,"refuted")
        law=answer["evidence"]["failed_law"]
        self.assertIn(law,("left distributivity","right distributivity"))
        x,y,z = (v=="u" for v in answer["evidence"]["witness"])
        if law == "left distributivity":
            self.assertNotEqual(x^(y^z),(x^y)^(x^z))
        else:
            self.assertNotEqual((x^y)^z,(x^z)^(y^z))
        self.assertEqual(analyze(changed,certificate=receipt["certificate"])["status"],"rejected")

    def test_all_orders_and_topologies_on_two_points(self):
        n_orders=n_lattices=n_topologies=0
        for relation in powerset(list(product(["a","b"],repeat=2))):
            s=dict(carriers={"P":["a","b"]},
                   orders={"leq":{"sort":"P","pairs":list(map(list,relation))}},
                   query=dict(kind="partial_order",order="leq"))
            n_orders += analyze(s)["status"] == "proved"
            s["query"]["kind"]="lattice"
            n_lattices += analyze(s)["status"] == "proved"
        for opens in powerset(powerset(["a","b"])):
            s=dict(carriers={"P":["a","b"]},
                   topologies={"tau":{"sort":"P","opens":opens}},
                   query=dict(kind="topology",topology="tau"))
            n_topologies += analyze(s)["status"] == "proved"
        self.assertEqual((n_orders,n_lattices,n_topologies),(3,2,4))

    def test_topological_maps_and_computation(self):
        u=dict(carriers={"S":["a","b"],"T":["x","y"]},
               topologies={"t1":{"sort":"S","opens":[[],["a"],["b"],["a","b"]]},
                           "t2":{"sort":"T","opens":[[],["x","y"]]}},
               operations={"f":{"args":["S"],"result":"T","values":["x","y"]}},
               query=dict(kind="continuous",source="t1",target="t2",function="f"))
        self.replay(u,"proved")
        u["query"]["kind"]="homeomorphism"
        self.assertEqual(self.replay(u,"refuted")["evidence"]["failed_law"],"inverse continuity")
        u["query"]=dict(kind="closure",topology="t2",subset=["x"])
        self.assertEqual(self.replay(u,"computed")["evidence"]["closure"],["x","y"])
        u["topologies"]["t2"]["opens"]=[["x","y"]]
        failed=analyze(u)
        self.assertEqual(failed["status"],"rejected")
        self.assertEqual(failed["reason"],"required structure axiom failed")

    def test_lattice_meet_join_and_monotonicity(self):
        u=dict(carriers={"A":["lo","hi"],"B":["q","r"]},
               orders={"a":{"sort":"A","pairs":[["lo","lo"],["lo","hi"],["hi","hi"]]},
                       "b":{"sort":"B","pairs":[["q","q"],["q","r"],["r","r"]]}},
               operations={"f":{"args":["A"],"result":"B","values":["r","q"]}},
               query=dict(kind="meet_join",order="a",left="lo",right="hi"))
        self.assertEqual(self.replay(u,"computed")["evidence"],{"meet":"lo","join":"hi"})
        u["query"]=dict(kind="monotone",source="a",target="b",function="f")
        self.assertEqual(self.replay(u,"refuted")["evidence"]["witness"],["lo","hi"])
        u["operations"]["f"]["values"].reverse()
        self.replay(u,"proved")

    def test_finite_mir_named_functions_predicates_and_scopes(self):
        q=dict(kind="formula",goal=["forall","x","A",["P",["f","x"]]])
        s=dict(carriers={"A":["left","right"],"B":["u","v"]},
               operations={"f":{"args":["A"],"result":"B","values":["u","v"]},
                           "P":{"args":["B"],"result":"Bool","values":[True,True]}},
               query=q)
        cert=self.replay(s,"proved")["certificate"]
        cert["outcome"]["evidence"]["assignments_checked"]=999
        self.assertEqual(analyze(s,certificate=cert)["status"],"rejected")
        q.update(goal=["P",["f","x"]],objects={"x":"A"})
        s["operations"]["P"]["values"][1]=False
        self.assertEqual(self.replay(s,"refuted")["evidence"]["witness"],{"x":"right"})
        q["goal"]=["eq","x",["f","x"]]
        with self.assertRaises(ValueError):
            analyze(s)
        q["goal"]=["forall","x","Z",["eq","x","x"]]
        with self.assertRaises(ValueError):
            analyze(s)
        q.clear()
        q.update(kind="formula",goal=["forall","x","A",
                 ["exists","x","B",["eq","x","x"]]])
        self.replay(s,"proved")

    def test_shape_mutations_and_budget(self):
        s=dict(carriers={"A":["a","b"]},
               operations={"P":{"args":["A"],"result":"Bool","values":[True,False]}},
               query=dict(kind="formula",goal=["forall","x","A",["P","x"]]))
        checked=self.replay(s,"refuted")
        self.assertEqual(analyze(s,budget=1,certificate=checked["certificate"])["status"],"open")
        for bad in ([False,1],[False],[False,False,False]):
            s["operations"]["P"]["values"]=bad
            with self.assertRaises(ValueError):
                analyze(s)


    def test_adapter_replay_and_request_scope(self):
        from frontier.harness import invoke

        s=dict(carriers={"X":["p"]},query=dict(kind="formula",goal=True))
        first=invoke("FRONTIER STRUCTURE",dict(structure_spec=s))
        self.assertEqual(first["status"],"proved")
        self.assertEqual(first,invoke("FRONTIER STRUCTURE",dict(
            structure_spec=s,certificate=first["certificate"])))
        with self.assertRaises(ValueError):
            invoke("FRONTIER STRUCTURE",dict(structure_spec=s,goal=False))
