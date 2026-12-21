import copy
from itertools import product
import unittest

from logos.guarded_recursion import compile_recursive, synthesize_recursive, verify_recursive


def triangle():
    # State [outer n, pending j, result r]. Transfer n units to j once,
    # then consume the pending units one at a time.
    return {"dimension":3,"output":2,"branches":[
        {"guard":["any","pos","any"],"matrix":[[0,1,0,0],[-1,0,1,0],[1,0,0,1]]},
        {"guard":["pos","zero","any"],"matrix":[[-1,1,0,0],[0,1,0,0],[0,0,0,1]]},
    ]}


class GuardedRecursiveSynthesis(unittest.TestCase):
    def test_nested_resets_and_invented_quadratic_law(self):
        s=triangle(); x=synthesize_recursive(s)
        self.assertEqual(x["status"],"proved")
        self.assertEqual(x["audit"]["correctness"],"proved")
        self.assertTrue(any(r.get("result")=="constraint contradiction" and r["degree"]==1
                            for r in x["refinements"]))
        for failure in x["refinements"]:
            if "witness" not in failure:
                continue
            ev=failure["witness"]
            b=s["branches"][failure["branch"]]
            self.assertNotEqual(*ev["values"])
            self.assertTrue(all(g=="any" or (z>0)==(g=="pos")
                                for g,z in zip(b["guard"],ev["before"])))
            self.assertEqual(ev["after"],
                [row[0]+sum(a*y for a,y in zip(row[1:],ev["before"])) for row in b["matrix"]])
        c=x["certificate"]
        self.assertEqual(len(c["lex_ranking"]),2)
        self.assertTrue(any(len(m)==2 for m,_ in c["output_law"]))
        run,predict=compile_recursive(s,c)
        for n,j,r in product(range(16),range(5),range(3)):
            y=r+j+n*(n+1)//2
            self.assertEqual(predict([n,j,r]),y)
            self.assertEqual(run([n,j,r])["value"],y)
        self.assertEqual(predict([10**18,17,2]),10**18*(10**18+1)//2+19)

    def test_distinct_affine_updates_and_signs(self):
        s={"dimension":2,"output":1,"branches":[
            {"guard":["pos","any"],"matrix":[[-1,1,0],[-1,2,1]]},
        ]}
        r=synthesize_recursive(s)
        self.assertEqual(r["audit"]["correctness"],"proved")
        run,predict=compile_recursive(s,r["certificate"])
        for n in range(31):
            self.assertEqual(run([n,3])["value"],n*n+3)
            self.assertEqual(predict([n,3]),n*n+3)

    def test_scope_tampering_and_illegal_natural_updates(self):
        d=triangle()
        c=synthesize_recursive(d)["certificate"]
        false=copy.deepcopy(c)
        false["lex_ranking"].reverse()
        self.assertFalse(verify_recursive(d,false)["valid"])
        false=copy.deepcopy(c)
        false["output_law"]=[[[2],1]]
        self.assertFalse(verify_recursive(d,false)["valid"])
        false=copy.deepcopy(c)
        false["output_law"].append([[2,2],1])
        self.assertFalse(verify_recursive(d,false)["valid"])
        self.assertFalse(verify_recursive(d|{"output":1},c)["valid"])
        illegal=copy.deepcopy(d)
        illegal["branches"][0]["matrix"][1][0]=-2
        with self.assertRaises(ValueError):
            synthesize_recursive(illegal)
        illegal=copy.deepcopy(d)
        illegal["branches"][1]["guard"][1]="any"
        with self.assertRaises(ValueError):
            synthesize_recursive(illegal)

    def test_termination_is_not_correctness(self):
        s={"dimension":2,"output":1,"branches":[
            {"guard":["pos","any"],"matrix":[[-1,1,0],[0,0,2]]},
        ]}
        r=synthesize_recursive(s)
        self.assertEqual(r["audit"]["termination"],"proved")
        self.assertEqual(r["audit"]["correctness"],"open")
        run,predict=compile_recursive(s,r["certificate"])
        self.assertEqual(run([15,7])["value"], 7*(2**15))
        with self.assertRaises(ValueError):
            predict([15,7])

    def test_no_rank_is_open_and_execution_fuel_is_not_proof(self):
        identity={"dimension":1,"output":0,"branches":[
            {"guard":["pos"],"matrix":[[0,1]]},
        ]}
        self.assertEqual(synthesize_recursive(identity)["status"],"open")
        d=triangle(); c=synthesize_recursive(d)["certificate"]
        run,_=compile_recursive(d,c)
        partial=run([8,0,0],max_steps=1)
        self.assertEqual(partial["status"],"suspended")
        self.assertEqual(run(partial["state"])["value"],36)
        self.assertEqual(synthesize_recursive(d,budget=1)["status"],"open")
        self.assertFalse(verify_recursive(d,c,budget=1)["valid"])
