"""Public math contract controls. The exact independent oracle here uses no solver."""
from copy import deepcopy
from itertools import product
import unittest
from frontier.forge import evolution52 as evo


def system(power=1):
    outer={"lower":[1,0],"matrix":[[1,0],[0,1]],"offset":[-1,0],
           "extra":[{"axis":"y","coefficient":1,"powers":[power,0]}]}
    inner={"lower":[0,1],"matrix":[[1,0],[0,1]],"offset":[0,-1]}
    return {"kind":evo.KIND,"variables":["x","y"],"transitions":[outer,inner]}


def ast_value(a,state):
    if a["op"]=="axis":return state[a["name"]]
    if a["op"]=="const":return a["value"]
    u,v=map(lambda t:ast_value(t,state),a["args"])
    return u+v if a["op"]=="add" else u*v


class TestPolynomialEvolution(unittest.TestCase):
    def test_quadratic_cubic_replay_against_original_operators(self):
        for power in (1,2):
            p=system(power)
            result=evo.discover(p,128); self.assertEqual(result["status"],"verified")
            c=result["certificate"];self.assertTrue(evo.verify(p,c))
            for x,y in product(range(9),range(9)):
                n=ast_value(result["program"],dict(x=x,y=y))
                # Exact longest length independent of schedule in this system.
                self.assertGreaterEqual(n,x+y+sum(t**power for t in range(1,x+1)))
                if x:self.assertGreater(n,ast_value(result["program"],dict(x=x-1,y=y+x**power)))
                if y:self.assertGreater(n,ast_value(result["program"],dict(x=x,y=y-1)))
            self.assertEqual(evo.evaluate_bound(p,c,[7,2]),ast_value(result["program"],dict(x=7,y=2)))
            self.assertGreater(result["counterexample_guided_choices"],0)
            self.assertGreater(result["recombinations"],0)
            self.assertGreater(len(result["observations"]),0)
            for w in result["observations"]:
                st=lambda v:dict(zip(p["variables"],v))
                a=w["failed_program"]
                self.assertEqual(w["drop"],ast_value(a,st(w["state"]))-ast_value(a,st(w["next_state"])))
                self.assertLessEqual(w["drop"],0)
    def test_ablations_and_budget(self):
        p=system(2)
        for flag in ("nonlinear","recombination"):
            self.assertEqual(evo.discover(p,128,ablate=[flag])["status"],"open")
        if evo.discover(p,128,ablate=["cegis"])["status"]!="verified":self.fail("unsound dependency on witnesses")
        for limit in (0,1,2,4,8,24):
            now=evo.discover(p,limit)
            self.assertLessEqual(now["work"],limit)
            if now["status"]=="open":self.assertIsNone(now["certificate"])
    def test_wrong_recurrence_scope_rejected(self):
        p=system(1); good=evo.discover(p,128)["certificate"]
        self.assertFalse(evo.verify(system(2),good))
        # Even a freshly rebound source digest does not validate the old rank.
        self.assertEqual(evo.check_program(system(2),good["program"])["status"],"open")
        bad=deepcopy(good);bad["program"]={"op":"axis","name":"x"}
        self.assertFalse(evo.verify(p,bad))
        for bad_program in ({"op":"exec","args":["unsupported"]},{"op":"const","value":True},
                            {"op":"axis","name":"undeclared"}):
            self.assertEqual(evo.check_program(p,bad_program)["status"],"open")
    def test_exact_clock_for_all_schedules(self):
        from functools import lru_cache
        for power in (1,2):
            p=system(power)|{"kind":evo.CLOCK}
            r=evo.discover(p,128);self.assertEqual(r["status"],"verified")
            self.assertTrue(evo.verify(p,r["certificate"]))
            @lru_cache(None)
            def lengths(x,y):
                if x==y==0:return {0}
                nxt=[]
                if x:nxt.append((x-1,y+x**power))
                if y:nxt.append((x,y-1))
                return {1+k for a in nxt for k in lengths(*a)}
            for x,y in product(range(6),range(4)):
                duration=evo.clock_value(p,r["certificate"],[x,y])
                self.assertEqual({duration},lengths(x,y))
            self.assertEqual(evo.discover(p,0)["status"],"open")
            self.assertEqual(evo.discover(p,128,ablate=["nonlinear"])["status"],"open")
            # Verification does not depend on discovery or its symbolic columns.
            from unittest.mock import patch
            with patch.object(evo,"_columns",side_effect=AssertionError("search called")):
                self.assertTrue(evo.verify(p,r["certificate"]))
            bad=deepcopy(r["certificate"]);bad["program"]["terms"][0]["coefficient"]=[2,1]
            self.assertFalse(evo.verify(p,bad))

    def test_nonuniform_length_and_nonunique_terminal_left_open(self):
        p=system(1)|{"kind":evo.CLOCK}
        p["transitions"].append({"lower":[0,2],"matrix":[[1,0],[0,1]],"offset":[0,-2]})
        # From (0,2) either one or two steps: the requested universal exact law is false.
        self.assertEqual(evo.discover(p,512)["status"],"open")
        p={"kind":evo.CLOCK,"variables":["x","y"],"transitions":[p["transitions"][0]]}
        self.assertEqual(evo.discover(p,512)["status"],"open")

    def test_invalid_dynamics_do_not_prove(self):
        for edit in (lambda r:r.update(offset=[-2,0]),lambda r:r.update(matrix=[[False,0],[0,1]]),
                     lambda r:r.update(lower=[-1,0]),lambda r:r.update(extra=[{"axis":"z","coefficient":1,"powers":[1,0]}])):
            p=system(2); edit(p['transitions'][0]);self.assertEqual(evo.discover(p)["status"],"open")
        p=system();p["transitions"]=[{"lower":[0,0],"matrix":[[1,0],[0,1]],"offset":[0,0]}]
        self.assertEqual(evo.discover(p,40)["status"],"open")
    def test_checker_complete_within_certificate_not_all_true_ranks(self):
        p=system(1);p["transitions"][0]["extra"][0]["coefficient"]=9
        x={"op":"axis","name":"x"};y={"op":"axis","name":"y"}
        def op(k,a,b):return {"op":k,"args":[a,b]}
        # For x>=1 the outer drop is 3(x-2)^2+2; inner drop is 1.
        # The first Newton coefficient on x>=1 is negative, so OPEN is correct
        # despite this being a valid ranking. The checker is sufficient only.
        ast=op("add",y,op("add",op("mul",op("mul",x,x),x),op("mul",{"op":"const","value":13},x)))
        self.assertEqual(evo.check_program(p,ast)["status"],"open")
        for t in range(1,30):
            self.assertEqual(ast_value(ast,dict(x=t,y=0))-ast_value(ast,dict(x=t-1,y=9*t)),3*(t-2)**2+2)


if __name__=="__main__":unittest.main()
