import copy
import tempfile
import unittest
from logos.core import parse
from logos import structural_policy as sp
from logos.paideia import replay
from frontier.harness import invoke
from frontier.memory import connect

class StructuralPolicyChecks(unittest.TestCase):
    def test_representation(self):
        def feats(a,b,diag):
            d={"objects":{a:"Z",b:"Z"},"goal":["eq",a,a if diag else b]}
            return sp.describe(parse(d),d)
        self.assertEqual(feats("x","y",True),feats("u","v",True))
        self.assertNotEqual(feats("x","y",True),feats("x","y",False))
        def scoped(i,j,exp):
            d={"goal":["forall",i,"Z",["exists",j,"Z",["eq",i,j if exp else i]]]}
            return sp.describe(parse(d),d)
        self.assertEqual(scoped("x","y",True),scoped("r","s",True))
        self.assertNotEqual(scoped("x","y",True),scoped("x","y",False))

    def test_no_labels_for_nonproof_or_censored_attempts(self):
        for status,level,reward,complete in [("sample_fit","E1",1,True),("open","E0",0,False),
                                              ("suspended","E0",0,True),("proved","E0",1,True)]:
            m={}
            sp.observe(m,dict(structural_version=1,reward=reward,bounded_miss=complete,
                              status=status,validity=level))
            self.assertEqual(m,{})

    def test_train_and_freeze_with_real_verified_attempts(self):
        with tempfile.TemporaryDirectory() as root:
            d={"objects":{"p":"Bool"},"context":["p"],"goal":"p","operators":["deduce"]}
            before=invoke("STATUS",{},root)["policy"]
            out=invoke("LEARN",dict(d,full=True),root)
            self.assertEqual(out["status"],"proved")
            self.assertEqual(invoke("VERIFY",dict(d,certificate=out["attempts"][0]),root)["status"],"proved")
            after=invoke("STATUS",{},root)["policy"]
            self.assertNotEqual(before,after)
            with connect(root) as db:
                m=db.load(after)
            self.assertEqual(m[sp.KEY]["heads"]["deduce"]["n"],1)
            self.assertEqual(replay(out["events"])[sp.KEY],m[sp.KEY])
            self.assertTrue(invoke("REPLAY",{},root)["consistent"])
            e=out["events"][0]
            legacy=dict(e)
            for k in ("structural_version","bounded_miss","structural_encoding"):
                legacy.pop(k)
            self.assertNotIn(sp.KEY,replay([legacy]))
            weights=copy.deepcopy(m)
            self.assertEqual(sp.prior(m,"new-action",e["structural_encoding"],.42),.42)
            self.assertGreater(sp.prior(m,"deduce",e["structural_encoding"],.1),.1)
            self.assertEqual(weights,m)
            for opts in ({},{"ablate":["structural_policy"]},{"unlearned":True}):
                held=dict(goal=["implies","q","q"],objects={"q":"Bool"},operators=["deduce"],evaluation=True,**opts)
                invoke("DISCOVER",held,root)
                self.assertEqual(invoke("STATUS",{},root)["policy"],after)
            with self.assertRaises(PermissionError):
                invoke("LEARN",dict(d,evaluation=True),root)

    def test_controlled_routing_discriminates_two_shapes(self):
        # Mechanism test, NOT a blinded generalization benchmark. Exposure to both
        # actions is balanced by construction; each action receives only its own result.
        from logos.zetesis import run
        from logos.kubernesis import rank
        from logos.core import registry
        weights=dict(risk=0.,compute=0.,explore=0.,time=0.,tokens=0.)
        def case(kind,diagonal,ops):
            x=[kind,"a","b"]
            y=x if diagonal else [kind,"a","a"]
            return dict(objects={"a":"Z","b":"Z"}, goal=["eq",x,y],
                        operators=ops, weights=weights)
        m={}
        ops=["deduce","refute"]
        for _ in range(32):
            for diag in (True,False):
                for op in ops:
                    run(case("add",diag,[op]),m,"LEARNING",200,None)
        self.assertEqual(m[sp.KEY]["n"],128)
        saved=copy.deepcopy(m)
        scores=[]
        for ablate in (["structural_policy"],[]):
            closed=0
            for kind in ("sub","mul"):
                for diag in (True,False):
                    d=dict(case(kind,diag,ops),ablate=ablate)
                    name=rank(parse(d),d,[registry[k] for k in ops],m)[0].name
                    only=dict(d,operators=[name])
                    out=run(only,m,"ADAPTIVE",200,None)
                    if out["status"] in ("proved","refuted"):
                        audit=run(dict(only,certificate=out["attempts"][0]),m,"CERTIFICATION",200,None)
                        self.assertEqual(audit["status"],out["status"])
                        closed+=1
            scores.append(closed)
        self.assertEqual(scores,[2,4])
        self.assertEqual(m,saved)
