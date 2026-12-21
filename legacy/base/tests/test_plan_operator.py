import unittest
from copy import deepcopy
from unittest.mock import patch
from harness.math_operators import plan_operator as po


def example():
    prop={"claim":"Cover every edge by a path","quantifiers":"For the given graph",
          "scope":{"universe":"finite undirected graph","coverage":"finite","bounds":"four vertices"},
          "hypotheses":["The graph is a path"]}
    key=po.focus_key(prop)
    plan={"action":"switch_or_hold","lemma_digest":"a"*64,"portfolio":"p","next_action_only":True,
          "launches":False,"closes_mission":False,"candidates":[{"focus_key":key,"can_stage_same_scope":False,
          "bridge_obligations":["Check scope and prove lift."],"proposition":prop}]}
    req={"operator":"glue","mapping":"Use the displayed path fragments as the entire finite edge set.",
         "inputs":{"pieces":[["a","b"],["b","c"],["c","d"]],"max_paths":1},"binding":po.binding(plan,key)}
    return plan,req


class PlanOperatorTest(unittest.TestCase):
    @patch.object(po,"_dispatch",return_value={"status":"witness"})
    def test_preserves_gate(self, dispatch):
        p,r=example();o=po.apply(p,r)
        self.assertFalse(o["proof_credit"]);self.assertFalse(o["original_can_stage_same_scope"])
        self.assertFalse(o["launches"]);self.assertFalse(o["mission_write"])
        dispatch.assert_called_once_with("glue",r["inputs"])
    def test_stale_export(self):
        p,r=example();p["action"]="propose_focus"
        with self.assertRaises(ValueError): po.apply(p,r)
    def test_replaced_statement_even_rebound(self):
        p,r=example();p["candidates"][0]["proposition"]["hypotheses"]=[]
        r["binding"]=po.binding(p,r["binding"]["focus_key"])
        with self.assertRaises(ValueError): po.apply(p,r)
    def test_quarantine_and_ambiguous(self):
        for action in ("quarantine","hold","request_precise_blocker","review_existing_result","unknown"):
            p,r=example();p["action"]=action;r["binding"]=po.binding(p,r["binding"]["focus_key"])
            with self.assertRaises(ValueError): po.apply(p,r)
        p,r=example();p["candidates"].append(deepcopy(p["candidates"][0]));r["binding"]=po.binding(p,r["binding"]["focus_key"])
        with self.assertRaises(ValueError): po.apply(p,r)

if __name__=="__main__":unittest.main()
