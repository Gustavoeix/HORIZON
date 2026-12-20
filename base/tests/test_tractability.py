import tempfile
import unittest
from pathlib import Path

from harness.runtime import execute
from harness.store import sha
from harness.discovery import handoff

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=str(Path(self.tmp.name)/"main.sqlite")
        self.scope={"coverage":"general","universe":"real x,y","bounds":"any real values"}
        self.root={"claim":"If x squared <=4 and y squared <=9 then |xy|<=6",
                   "quantifiers":"For all real x,y", "hypotheses":["x squared <=4","y squared <=9"],
                   "scope":self.scope}
        self.focus={**self.root,"claim":"|x|<=2"}
        self.options=dict(cost_each=1,domain="algebra",
            approval={"agents":6,"model":"gpt-6.2-astra","effort":"ultra","host_can_pin":True})
        self.runop("init",target=self.root,agents=6,host_slots=6,native_tool="fixture",depth_one=True,tools=[],budget=36)
        g=self.mutate("disc-goal",id="root",statement=self.root)
        portfolio=self.mutate("attack-open",id="first",lemma="root",**self.options)
        for i,(role,key) in enumerate(portfolio["jobs"].items()):
            native=f"fixture-{i}"
            self.runop("move",id=key,to="RUNNING",native=native,
                       receipt={"model":"gpt-6.2-astra","effort":"ultra","host_receipt":"synthetic only"})
            self.mutate("attack-submit",id=f"result-{i}",portfolio="first",role=role,native=native,
                        receipt="synthetic only",lemma_digest=g["digest"],outcome="blocked",units=1,
                        mechanism={"invariant":"abs","first_inference":"bound","support":[]},steps=[],
                        blocker={"first_missing":self.focus["claim"],"reason":"monotone square",
                                 "established":[],"next_check":"derive bound on |x|","obligation":self.focus})
        plan=self.runop("handoff-plan",portfolio="first")
        staged=self.mutate("handoff-stage",id="stage",portfolio="first",focus_key=plan["candidates"][0]["focus_key"])
        d=dict(child="child",route="bridge",siblings=[],applicability="same signed real domain",
               lift="multiply two already justified nonnegative bounds",falsifier="a real pair violates bridge")
        binding=handoff.binding(d,staged)
        self.runop("record",id="scope-review",kind="handoff-review",status="audited",claim=binding,
                   scope={"handoff":staged["digest"],"binding":sha(binding)},proof="fixture",review="fixture")
        self.commit=self.mutate("handoff-commit",id="next",handoff="stage",review="scope-review",**d)

    def runop(self,op,**d):
        return execute(self.db,"main",op,d)

    def mutate(self,op,**d):
        return self.runop(op,expected_head=self.runop("status")["head"]["id"],**d)

    def card(self,id_="card",kind="bounded_reduction",**more):
        items=dict(id=id_,handoff="next",kind=kind,
                   reverse={"classification":"no_known_inverse","reason":"one factor bound is only one premise"},
                   measure={"fixed_universe":"two possible signs of x on fixed domain",
                            "unit":"cases","before":2,"after":1,
                            "covers_obligation":"absolute value combines both signs",
                            "bound_argument":"monotonicity on nonnegative reals"},
                   evidence=["scope-review"],residual="bound of the other factor",hazard="do not mix real and integer domains",
                   units=6)
        return self.mutate("tractability-draft",**(items|more))

    def review(self,card):
        self.runop("record",id="approved",kind="tractability-review",status="audited",
                   scope={"tractability":card["digest"],"handoff":self.commit["digest"],"child":card["child_digest"]},
                   claim={"decision":"approve_trial","reviewer":"fixture-auditor","independent_of":"fixture-author",
                          "basis_checked":True,"reverse_checked":True,"scope_checked":True,"limitations":"no mathematical closure"},
                   proof="fixture decision",review="fixture only")

    def attack(self,**more):
        return self.mutate("attack-open",id="second",lemma="child",**(self.options|more))

    def test_requires_approved_review_no_bypass(self):
        card=self.card()
        with self.assertRaisesRegex(ValueError,"requires its tractability"):
            self.attack()
        with self.assertRaisesRegex(ValueError,"no current"):
            self.attack(handoff="next",tractability={"card":"card","review":"approved"})
        self.review(card)
        d=self.attack(handoff="next",tractability={"card":"card","review":"approved"})
        self.assertEqual(len(d["jobs"]),6)
        self.assertEqual(d["admission_receipt"]["card"],card["digest"])
        self.assertFalse(self.runop("disc-frontier",goal="root")["closes_mission"])

    def test_no_relief_no_budget_no_draft_pass(self):
        card=self.card(kind="equivalent_only",evidence=[],units=0,measure={"explanation":"only reworded"},
                       reverse={"classification":"checked_equivalent","reason":"same domain in both directions"})
        self.assertEqual(card["state"],"not_admitted")
        with self.assertRaisesRegex(ValueError,"beat"):
            self.card(id_="zero",measure={"fixed_universe":"same","unit":"cases","before":2,"after":2,
                   "covers_obligation":"same","bound_argument":"none"})
        with self.assertRaisesRegex(ValueError,"strictly"):
            self.card(id_="bad-rank",kind="strict_descent",measure={"measure":"nodes","well_founded_order":"natural",
                                    "decrease_argument":"fixture","preserved_scope":"same","example":{"before":2,"after":3}})

    def test_stale_or_bigger_budget_rejected(self):
        card=self.card();self.review(card)
        with self.assertRaisesRegex(ValueError,"exceeds"):
            self.attack(handoff="next",tractability={"card":"card","review":"approved"},cost_each=2)
        self.runop("invalidate",id="approved",reason="withdrawn review")
        self.assertEqual(self.runop("tractability-status",card="card",review="approved")["decision"],"awaiting_review")
        with self.assertRaisesRegex(ValueError,"no current"):
            self.attack(handoff="next",tractability={"card":"card","review":"approved"})
        self.assertEqual(self.runop("status")["slots"],0)
