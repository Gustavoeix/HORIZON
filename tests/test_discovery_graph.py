"""Cross-check graph search against independent truth/neighbor semantics, no FORGE search in the oracle."""
from copy import deepcopy
from itertools import combinations, product
import json
import random
import unittest

from frontier.forge.discovery_graph import bootstrap_problem, run, verify, verify_repair


def diamond():
    return bootstrap_problem(list("ABCDE"), list(map(list,["AC","BC","BD","CD","CE","DE"])), ["A","B"], "E")


def rule(body, head, relation="implies"):
    return {"relation":relation,"premises":list(body),"conclusion":head}


def theory(facts, edges, goal="D", atoms="ABCD"):
    return {"kind":"research_hypergraph","facts":list(facts),"edges":edges,"goal":goal,"atoms":list(atoms)}


def entails(packet):
    atoms = packet["atoms"]
    for row in product((False,True), repeat=len(atoms)):
        d = dict(zip(atoms,row))
        if d[packet["goal"]] or not all(d[x] for x in packet["facts"]): continue
        passed = True
        for edge in packet["edges"]:
            a = all(d[x] for x in edge["premises"]); k = edge["relation"]
            if k == "incompatible": ok = not a
            else:
                h = d[edge["conclusion"]]; ok = a == h if k == "equivalent" else not a or h
            if not ok: passed = False;break
        if passed: return False
    return True


class TestDiscoveryGraph(unittest.TestCase):
    def test_independent_truth_oracle(self):
        rng = random.Random(371)
        for _ in range(160):
            edges = []
            for i in range(rng.randrange(1,12)):
                x = rng.sample(list("ABCD"),rng.randrange(0,4))
                if i % 5 == 0: edges.append({"relation":"incompatible","premises":x})
                else: edges.append(rule(x,rng.choice("ABCD"),rng.choice(("equivalent","sufficient","implies"))))
            p=theory(rng.sample(list("ABCD"),rng.randrange(4)),edges,rng.choice("ABCD"))
            r=run(p)
            self.assertEqual(r["status"]=="verified",entails(p))
            self.assertTrue(verify(p,r["certificate"])["accepted"])

    def test_bootstrap_dynamics_direct(self):
        vs=list("ABCD"); all_edges = list(combinations(vs,2))
        # All 64 labeled graphs and all sixteen sets of initial vertices.
        for edge_mask in range(1<<len(all_edges)):
            edges = [e for j,e in enumerate(all_edges) if edge_mask >> j & 1]
            adj = {v:set() for v in vs}
            for a,b in edges: adj[a].add(b);adj[b].add(a)
            for bits in range(16):
                init = {a for j,a in enumerate(vs) if bits>>j&1}
                state = init.copy()
                while True:
                    nxt = state | {v for v in vs if len(adj[v]&state)>=2}
                    if nxt == state: break
                    state = nxt
                p=bootstrap_problem(vs,edges,sorted(init),"D")
                r = run(p); self.assertEqual("D" in state,r["status"]=="verified")
                self.assertTrue(verify(p,r["certificate"])["accepted"])

    def test_resume_and_selective_retraction(self):
        p=diamond(); cold=run(p); r=run(p,budget=2)
        self.assertEqual(r["status"],"open")
        r2=run(p,budget=3,checkpoint=json.loads(json.dumps(r["graph_checkpoint"])))
        self.assertEqual(r2["status"],"verified")
        self.assertEqual(r["work"]+r2["work"],cold["work"])
        bad=deepcopy(p);bad["facts"].remove("B")
        r3=run(bad,budget=0,checkpoint=r2["graph_checkpoint"])
        self.assertEqual(r3["status"],"refuted")
        self.assertEqual(r3["counts"]["reused_supports"],1)
        self.assertEqual(r3["counts"]["invalidated_supports"],4)
        self.assertTrue(r3["obstructions"])
        r4=run(bad,budget=0,checkpoint=r3["graph_checkpoint"])
        self.assertTrue(r4["falsifier_reused"])
        # Reuse same witness for a different false target.
        r5=run({**bad,"goal":"C"},budget=0,checkpoint=r3["graph_checkpoint"])
        self.assertTrue(r5["falsifier_reused"])
        r6=run(p,budget=10,checkpoint=r3["graph_checkpoint"])
        self.assertFalse(r6["falsifier_reused"]); self.assertEqual(r6["status"],"verified")

    def test_alternative_support_and_direction(self):
        p=theory("AB",[rule("A","C"),rule("B","C"),rule("C","D")])
        r=run(p); used=r["certificate"]["steps"][0][0]
        q=deepcopy(p);q["facts"].remove(used)
        rr=run(q,checkpoint=r["graph_checkpoint"])
        self.assertEqual(rr["status"],"verified");self.assertTrue(verify(q,rr["certificate"])["accepted"])
        q=theory("D",[rule("AB","D")],"A");self.assertEqual(run(q)["status"],"refuted")
        q["edges"][0]["relation"]="equivalent";self.assertEqual(run(q)["status"],"verified")

    def test_unfounded_cycle_and_tampering(self):
        p=theory("",[rule("A","B"),rule("B","A"),rule("AB","D")])
        r=run(p); c=r["certificate"];self.assertEqual(r["status"],"refuted")
        self.assertFalse(verify(p,{**c,"false_atoms":["D"]})["accepted"])
        d=diamond(); s=run(d)["certificate"];self.assertFalse(verify(d,{**s,"steps":s["steps"][::-1]})["accepted"])
        tamper=run(d)["graph_checkpoint"]; tamper["supports"]=[["D","assumed"]]
        self.assertEqual(run(d,budget=0,checkpoint=tamper)["status"],"open")
        # Unfounded cycle in purported checkpoint cannot bootstrap true facts.
        q=theory("A",[rule("A","B"),rule("B","A")],"B")
        cp=run(q)["graph_checkpoint"]
        self.assertEqual(run({**q,"facts":[]},checkpoint=cp)["status"],"refuted")

    def test_full_theory_refutation_and_inconsistent_scope(self):
        p=theory("A",[rule("A","B"),{"relation":"incompatible","premises":["A","B"]}])
        r=run(p);self.assertEqual(r["certificate"]["finish"],"inconsistent_premises")
        q=theory("A",[rule("A","B"),rule("C","D")])
        out=run(q); self.assertEqual(out["status"],"refuted")
        c=out["certificate"];self.assertFalse(verify(q,{**c,"false_atoms":["B","C","D"]})["accepted"])

    def test_semantic_evidence_binding(self):
        from frontier.forge.engine import research
        source={"objects":{"P":{"type":"polynomial","variables":["x"],"terms":[{"powers":[2],"coefficient":1}]}},
                "relations":[{"type":"rational_box","on":"P","bounds":[[-1,1]]}],
                "target":{"type":"lower_bound","on":"P","value":0}}
        receipt=research(source)["certificate"]
        p=theory("B",[rule("AB","D")])
        p["evidence"]={"A":{"problem":source,"certificate":receipt}}
        r=run(p);self.assertEqual(r["status"],"verified")
        neg=deepcopy(source);neg["target"]["value"]=1
        p["evidence"]={"A":{"problem":neg,"certificate":research(neg)["certificate"]}}
        self.assertFalse(verify(p,r["certificate"])["accepted"])
        with self.assertRaises(ValueError):run(p)
        p["evidence"]={"A":{"problem":theory("A",[]),"certificate":{}}}
        with self.assertRaises(ValueError):run(p)

    def test_repair_discovery_does_not_prove_the_original(self):
        p=theory("",[rule("AC","D"),rule("BC","D")])
        p["repair_choices"]=list("ABC")
        r=run(p);self.assertEqual(r["status"],"refuted")
        c=r["repair"]["certificate"];self.assertEqual(len(c["added"]),2)
        self.assertTrue(verify_repair(p,c)["accepted"])
        self.assertFalse(verify(p,c)["accepted"])
        self.assertFalse(verify_repair(p,{**c,"false_sets":[]})["accepted"])
        # A forged stronger ledger or stale positive proof cannot certify an optimum.
        self.assertFalse(verify_repair(p,{**c,"false_sets":[["D"]]})["accepted"])
        self.assertFalse(verify_repair(p,{**c,"added":["A"]})["accepted"])
        for n in range(14):
            self.assertLessEqual(run(p,budget=n)["work"],n)

    def test_repair_independent_oracle_and_ineligible_target(self):
        rng=random.Random(1448)
        for _ in range(50):
            edges=[rule(rng.sample(list("ABCD"),rng.randrange(1,4)),rng.choice("ABCD")) for j in range(5)]
            p=theory("",edges);p["repair_choices"]=list("ABC")
            r=run(p)
            minimum=next((k for k in range(4) for x in combinations("ABC",k)
                          if entails({**p,"facts":list(x)})),None)
            if minimum is None: self.assertEqual(r["repair"]["status"],"no_sufficient_change")
            else: self.assertEqual(len(r["repair"]["added"]),minimum)
        q=theory("",[rule("A","D")]);q["repair_choices"]=["D"]
        with self.assertRaises(ValueError): run(q)
        q["repair_choices"]=["A"];q["edges"].append({"relation":"incompatible","premises":["A"]})
        self.assertEqual(run(q)["repair"]["status"],"unsupported")

    def test_zero_work_is_not_a_negative_proof(self):
        p=theory("A",[rule("A","D")]); self.assertEqual(run(p,budget=0)["status"],"open")
        # No route (and no possible contradiction): the explicit total model
        # justifies rejection, not the resource boundary.
        p=theory("A",[]);r=run(p,budget=0)
        self.assertEqual(r["status"],"refuted");self.assertTrue(verify(p,r["certificate"])["accepted"])


if __name__=="__main__":
    unittest.main()
