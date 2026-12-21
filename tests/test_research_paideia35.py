import copy
import unittest

from logos.morphe import key
from logos.research_paideia import compare, dispatch, fingerprint, replay, run, train


def graph(stage,n,style):
    # Stage-dependent source geometry kept fixed before fitting or testing.
    end=n-1
    offset={"base":4,"support":5,"held":6}[stage]
    lane=list(range(n-offset,end))
    fan=list(range(1,n-offset))
    if style in ("path_from_fan","path_to_fan"):
        p=[0,*lane,end]; es=list(zip(p,p[1:]))
        es.extend((0,i) for i in fan)
        if stage!="base":
            es.extend((i,j) for i,j in zip(fan[::3],fan[1::3]))
    else:
        p=[*lane,end];es=list(zip(p,p[1:]))
        es.extend((0,i) for i in fan)
        if stage=="held":
            es.extend(zip(fan,fan[1:]))
    if style in ("path_to_fan","cut_to_fan"):
        return dict(n=n,source=end,target=0,edges=[[v,u] for u,v in es])
    return dict(n=n,source=0,target=end,edges=[list(e) for e in es])


def fixtures():
    styles=("path_from_fan","path_to_fan","cut_from_fan","cut_to_fan")
    def batch(stage,sizes):
        return [dict(family=stage+"-"+style,instance=graph(stage,n,style))
                for n in sizes for style in styles]
    return batch("base",(14,18,22)),batch("support",(24,26)),batch("held",(28,34,40))


class ResearchPaideia(unittest.TestCase):
    def test_independent_path_cut_and_truncated_budget(self):
        cases=(graph("held",34,"path_from_fan"),graph("held",34,"cut_from_fan"))
        for expected,d in zip(("path","cut"),cases,strict=True):
            t=run(d,36,"backward")
            self.assertEqual(replay(d,36,t)["status"],expected)
            short=run(d,4,"forward")
            self.assertEqual(replay(d,4,short)["status"],"budget")
            forged=copy.deepcopy(short);forged["status"]="cut";forged["certificate"]={"cut":[0]}
            with self.assertRaisesRegex(ValueError,"failed full grant"):
                replay(d,4,forged)

    def test_trace_forgery_and_causal_provenance(self):
        d=dict(n=5,source=0,target=4,edges=[[0,1],[1,4],[0,2],[2,4]])
        t=run(d,24,"forward")
        self.assertEqual(replay(d,24,t)["status"],"path")
        fake=copy.deepcopy(t);fake["certificate"]={"path":[0,2,4]}
        with self.assertRaisesRegex(ValueError,"unreplayed"):
            replay(d,24,fake)
        wrong=copy.deepcopy(t);wrong["steps"][0]["crossing"]=False
        with self.assertRaisesRegex(ValueError,"boundary"):
            replay(d,24,wrong)

    def test_submitted_receipts_are_rechecked_and_credit_is_bound_to_mode(self):
        d=graph("base",22,"path_from_fan")
        t=run(d,36,"backward")
        k={"family":"manual","instance":d,"trajectories":[{"position":0,"mode":"backward","trace":t}]}
        r=dispatch("RESEARCH LEARN",{"records":[k]})
        self.assertEqual(r["receipt"]["origins"],{"submitted_rechecked":1,"generated_control":0})
        self.assertEqual(r["receipt"]["checked_proofs"],1)
        k["trajectories"][0]["mode"]="forward"
        with self.assertRaisesRegex(ValueError,"unbound"):
            dispatch("RESEARCH LEARN",{"records":[k]})

    def test_equal_budget_frozen_family_separated_ablation(self):
        a,b,c=fixtures()
        r=compare(a,b,c,36)
        self.assertEqual(r["heldout"],12)
        self.assertGreater(r["base"]["counterfactual_prefixes"],0)
        self.assertGreater(r["base"]["checked_budget_exhaustions"],0)
        self.assertNotEqual(key(r["models"][0]),key(r["models"][1]))
        for q in r["results"]:
            for arm in q["arms"].values():
                self.assertLessEqual(arm["work"],36)
                self.assertEqual(replay(q["instance"],36,arm["trace"])["status"],arm["status"])
        with self.assertRaisesRegex(ValueError,"overlap"):
            compare(a,b,a)

    def test_notation_duplicate_cannot_enter_support(self):
        a,b,c=fixtures()
        d=copy.deepcopy(a[0]["instance"])
        n=d["n"]
        d.update(source=n-1-d["source"],target=n-1-d["target"],edges=[[n-1-u,n-1-v] for u,v in d["edges"]])
        self.assertEqual(fingerprint(d),fingerprint(a[0]["instance"]))
        with self.assertRaisesRegex(ValueError,"overlap"):
            compare(a,[{"family":"renamed","instance":d}],c)

    def test_frontier_entrypoint_trace_and_replay(self):
        from frontier.harness import invoke
        d=graph("held",28,"path_from_fan")
        t=invoke("FRONTIER PAIDEIA TRACE",{"instance":d,"mode":"backward","budget":36})
        verified=invoke("FRONTIER PAIDEIA TRACE REPLAY",{"instance":d,"trace":t["trace"],"budget":36})
        self.assertEqual(verified["status"],"path")
        exposed=invoke("FRONTIER RESEARCH LEARN",{"records":[dict(family="frontier-control",instance=d)],"budget":36})
        self.assertGreater(exposed["receipt"]["decisions"],0)
