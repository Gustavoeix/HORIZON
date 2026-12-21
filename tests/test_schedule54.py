import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier.forge import engine
from frontier.forge.schedule54 import run


def packet(s):
    return json.loads((Path(__file__).resolve().parents[1]/"examples"/("forge51_"+s+".json")).read_text())["forge"]


def job(i,p,**kw):
    return dict(id=i,problem=p,**kw)


class EvidenceAgenda(unittest.TestCase):
    def test_real_heterogeneous_work_and_scoped_cache(self):
        p=packet("evolved_context"); q=packet("nested_termination"); bad={"kind":"bogus"}
        cert=engine.research(p,budget=64)["certificate"]
        jobs=[job("search",p),job("witness",p,certificate=cert),job("corrupt",p,certificate=bad),
              job("duplicate",p,certificate=bad),job("new_goal",q,certificate=cert),
              job("new_search",q,requires=["witness"]),job("blocked",q,requires=["corrupt"])]
        reports=[]
        for policy in ("adaptive","declared"):
            with patch.object(engine,"verify",wraps=engine.verify) as v, patch.object(engine,"research",wraps=engine.research) as s:
                r=run(dict(jobs=jobs,budget=700,policy=policy))
                # Cross-check search entries against actual dispatches: internal
                # verifier calls may additionally arise inside native searches.
                self.assertEqual(s.call_count,r["metrics"]["search_calls"])
                self.assertGreaterEqual(v.call_count,r["metrics"]["replay_calls"])
            statuses=[d["status"] for d in r["results"].values()]
            self.assertEqual(statuses,["proved","proved","rejected","rejected","rejected","proved","blocked"])
            reports.append(r["metrics"])
        a,b=reports
        self.assertLess(a["provider_work"],b["provider_work"])
        self.assertLess(a["replay_calls"],b["replay_calls"])
        self.assertEqual((a["target_cache_hits"],a["witness_cache_hits"],a["envelope_rejections"]),(1,1,1))

    def test_positive_gates_do_not_admit_negative_partial_or_inconsistent_evidence(self):
        negative=packet("erdos60_polynomial"); negative["target"]["value"]="1"
        good=packet("nested_termination")
        partial={"kind":"restricted_linear_image","domains":[[0,2,5]],"weights":[1],"avoid":[]}
        pc=engine.research(partial,budget=3)["certificate"]
        inconsistent={"kind":"research_hypergraph","atoms":["A","B","D"],"facts":["A"],"goal":"D",
            "edges":[{"relation":"implies","premises":["A"],"conclusion":"B"},{"relation":"incompatible","premises":["A","B"]}]}
        clauses=[job("neg",negative),job("rerun",negative),job("bound",partial,certificate=pc),
                 job("explosion",inconsistent),job("n",good,requires=["neg"]),job("p",good,requires=["bound"]),
                 job("e",good,requires=["explosion"])]
        r=run({"jobs":clauses,"budget":600})
        self.assertEqual([d["status"] for d in r["results"].values()],
             ["refuted","refuted","partial","inconsistent_premises","blocked","blocked","blocked"])

    def test_search_fuel_and_fresh_proposal_survive_prior_failure(self):
        p=packet("incidence_walk")
        c=engine.research(p,budget=60)["certificate"]
        jobs=[job("small",p,budget=1),job("same",p,budget=1),job("more",p,budget=60)]
        r=run({"jobs":jobs,"budget":100})
        self.assertEqual([d["status"] for d in r["results"].values()],["open","open","proved"])
        self.assertEqual(r["metrics"]["repeated_open_searches_skipped"],1)
        r=run({"jobs":[job("ok",p,certificate=c),job("lie",p,certificate={"kind":"wrong"})],"budget":10})
        self.assertEqual(r["results"]["lie"]["status"],"rejected")

    def test_reports_not_trusted_between_calls_and_budget_not_violated(self):
        p=packet("incidence_walk"); c=engine.research(p,budget=60)["certificate"]
        jobs=[job("a",p,certificate=c),job("b",p),job("c",p,certificate=copy.deepcopy(c))]
        for n in range(12):
            for policy in ("adaptive","declared"):
                r=run(dict(jobs=jobs,budget=n,policy=policy))
                m=r["metrics"]
                self.assertLessEqual(m["logical_charged"],n)
                self.assertEqual(m["logical_charged"],m["dispatches"]+m["provider_work"]+m["replay_calls"]+m["unmetered_grant_forfeited"])
        r=run(dict(jobs=jobs,budget=60));r["results"]["a"]["certificate"].clear()
        self.assertTrue(c)
        with self.assertRaises(ValueError):run(dict(jobs=jobs,budget=60,cache={"proved":True}))
        with self.assertRaises(ValueError):run(dict(jobs=[job("a",p,requires=["absent"])],budget=60))
        for n in (True,-1,"100"):
            with self.assertRaises(ValueError):run(dict(jobs=jobs,budget=n))

    def test_periodic_family_fairness_and_cheap_but_untrusted_witnesses(self):
        p=packet("evolved_context"); q=packet("incidence_walk"); c=engine.research(p,budget=50)["certificate"]
        rows=[job("f"+str(i),p,certificate=dict(c,problem=str(i))) for i in range(12)]+[job("other",q,budget=1)]
        out=run({"jobs":rows,"budget":7})
        self.assertIn("other",[s["job"] for s in out["trace"][:4]])
        self.assertEqual(out["results"]["other"]["status"],"open")
        r=run({"jobs":[job("malformed",p,certificate=None),job("fallback",p,budget=80)],"budget":100})
        self.assertEqual([s["status"] for s in r["results"].values()],["rejected","proved"])

    def test_changed_premises_and_different_witness_never_inherit_an_answer(self):
        p=packet("erdos60_polynomial"); q=copy.deepcopy(p); q["target"]["value"]="1"
        r=run({"jobs":[job("real",p),job("changed",q)],"budget":150})
        self.assertEqual([s["status"] for s in r["results"].values()],["proved","refuted"])
        self.assertEqual(r["metrics"]["target_cache_hits"],0)
        # Unsupported obligations must not convert into a proof.
        r=run({"jobs":[job("unknown",{"kind":"non_native_extension"},budget=2)],"budget":5})
        self.assertEqual(r["results"]["unknown"]["status"],"open")
