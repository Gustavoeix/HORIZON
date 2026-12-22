"""Finite operator transfer: source-certified expression plus an inferred isomorphism."""
import copy
import itertools
import unittest

from frontier.forge import operator56 as operator, transfer56 as transport
from frontier.forge.ir import digest


def op(inputs, output, table):
    return {"inputs":inputs, "output":output, "table":table}


def level_problem(n=7, goal=5):
    values = [str(i) for i in range(n)]
    return {"kind":operator.KIND, "sorts":{"Level":values}, "inputs":["Level"], "output":"Level",
            "operations":{"rise":op(["Level"],"Level",[str(min(n-1,i+1)) for i in range(n)]),
                          "low":op(["Level","Level"],"Level",[str(min(i,j)) for i,j in itertools.product(range(n), repeat=2)]),
                          "level_zero":op([],"Level",["0"])},
            "target":[str(min(n-1,i+goal)) for i in range(n)]}


def renamed(p, sn, on, bij, order):
    # Separate fixture transpose; interprets raw tables using source carrier order.
    def transform(sig, out, table):
        old_tuples = itertools.product(*(p["sorts"][k] for k in sig))
        d = {tuple(bij[s][v] for s,v in zip(sig,row)):bij[out][val] for row,val in zip(old_tuples,table)}
        return [d[row] for row in itertools.product(*(order[sn[s]] for s in sig))]
    return {"kind":operator.KIND, "sorts":order,"inputs":[sn[s] for s in p["inputs"]],"output":sn[p["output"]],
            "operations":{on[k]:op([sn[s] for s in v["inputs"]],sn[v["output"]],
                                   transform(v["inputs"], v["output"],v["table"])) for k,v in p["operations"].items()},
            "target":transform(p["inputs"],p["output"],p["target"])}


def paired():
    p=level_problem()
    mapping={str(i):v for i,v in enumerate(("m","tau","ash","z","pear","dot","eel"))}
    q=renamed(p,{"Level":"Other"},{"rise":"go","level_zero":"floor","low":"lower"},
              {"Level":mapping},{"Other":["dot","ash","m","eel","z","tau","pear"]})
    src=operator.discover(p,budget=100000)
    assert src["status"]=="verified",src
    return {"kind":transport.KIND,"source":p,"source_certificate":src["certificate"],"target":q}


class OperatorTransport(unittest.TestCase):
    def test_new_carriers_sorts_and_primitive_symbols_inferred(self):
        p=paired(); r=transport.discover(p); self.assertEqual(r["status"],"verified",r)
        c=r["certificate"]
        self.assertEqual(c["elements"]["Level"],[2,5,1,4,6,0,3])
        self.assertEqual(c["operations"],{"rise":"go","low":"lower","level_zero":"floor"})
        self.assertTrue(transport.verify(p,c)["accepted"])
        self.assertTrue(operator.verify(p["target"],c["target_certificate"])["accepted"])
        self.assertEqual(r["search_work"]+r["replay_work"],r["work"])
        self.assertGreater(r["replay_work"],0)

    def test_native_accelerator_replays_source_and_destination(self):
        from frontier.forge import accelerate55, engine
        p=paired(); packet=accelerate55.compute(p)
        self.assertEqual(packet["insight"]["decision"],"reuse_operator_after_checked_reinterpretation")
        self.assertTrue(engine.verify(p,packet["certificate"])["accepted"])
        self.assertTrue(operator.verify(p["target"],packet["insight"]["target_certificate"])["accepted"])
        self.assertFalse(engine.verify(dict(p,target=p["source"]),packet["certificate"])["accepted"])

    def test_tampering_maps_and_replacing_program_rejected(self):
        p=paired(); c=transport.discover(p)["certificate"]
        for mut in (lambda c:c["elements"]["Level"].__setitem__(0,5),
                    lambda c:c["elements"]["Level"].__setitem__(5,False),
                    lambda c:c.update(operations={"rise":"go"}),
                    lambda c:c["target_certificate"]["program"]["nodes"][-1].update(op="floor")):
            x=copy.deepcopy(c); mut(x)
            self.assertFalse(transport.verify(p,x)["accepted"])
        # Reverse the two arguments of a commutative primitive in a NEW target
        # receipt. It may verify extensionally, but is not the transported DAG.
        p1=level_problem(3,0); p1["inputs"]=["Level","Level"]
        p1["target"]=p1["operations"]["low"]["table"][:]
        audit=operator.discover(p1)["certificate"]
        z={"kind":transport.KIND,"source":p1,"source_certificate":audit,"target":copy.deepcopy(p1)}
        alternate=transport.discover(z)["certificate"]
        alt=alternate["target_certificate"]
        alt["program"]["nodes"][-1]["args"].reverse()
        self.assertTrue(operator.verify(z["target"],alt)["accepted"])
        self.assertFalse(transport.verify(z,alternate)["accepted"])

    def test_even_unused_primitive_must_commute(self):
        p=paired(); p["target"]["operations"]["lower"]["table"] = [p["target"]["sorts"]["Other"][0]]*49
        # Same dimensions and same target term, but no isomorphism of the whole signature.
        self.assertEqual(transport.discover(p)["status"],"open")

    def test_different_goal_or_invalid_source_or_budget(self):
        p=paired(); c=transport.discover(p)["certificate"]
        p["target"]["target"][0]="dot"
        self.assertEqual(transport.discover(p)["status"],"open")
        c.update(source=digest(p))
        self.assertFalse(transport.verify(p,c)["accepted"])
        p=paired(); p["source_certificate"]["program"]["nodes"]=[{"var":0}]
        p["source_certificate"]["program"]["root"]=0
        self.assertFalse(transport.verify(p,c)["accepted"])
        self.assertEqual(transport.discover(p)["status"],"open")
        p=paired()
        for cap in (0,1,7,100):
            r=transport.discover(p,budget=cap)
            self.assertEqual(r["status"],"open")
            self.assertLessEqual(r["work"],cap)

    def test_all_256_pairs_of_boolean_binary_algebras_against_permutations(self):
        # The source term is a free projection, so the extra operation is tested
        # even though synthesis would never need it. Brute permutations provide
        # an oracle independent of propagation and replay.
        vals=["zero","one"]
        def build(bits):
            return {"kind":operator.KIND,"inputs":["A"],"output":"A","sorts":{"A":vals},
                    "operations":{"op":op(["A","A"],"A",[vals[i] for i in bits])}, "target":vals}
        tbs=list(itertools.product(range(2),repeat=4))
        for src_bits, dst_bits in itertools.product(tbs, repeat=2):
            src,dst=build(src_bits),build(dst_bits)
            m={"kind":transport.KIND,"source":src,"source_certificate":operator.discover(src)["certificate"],"target":dst}
            expected=any(all(r[src_bits[2*i+j]]==dst_bits[2*r[i]+r[j]] for i,j in itertools.product(range(2),repeat=2))
                         for r in itertools.permutations(range(2)))
            r=transport.discover(m)
            self.assertEqual(r["status"]=="verified",expected,(src_bits,dst_bits,r))

    def test_argument_order_and_multisort_constraints(self):
        p={"kind":operator.KIND,"sorts":{"Door":["open","shut"],"Sign":["up","down"]},"inputs":["Door"],
           "output":"Sign","operations":{"label":op(["Door"],"Sign",["up","down"]),
                                        "back":op(["Sign"],"Door",["shut","open"])}, "target":["up","down"]}
        q=renamed(p,{"Door":"Gate","Sign":"Tag"},{"label":"as","back":"from"},
                  {"Door":{"open":"b","shut":"a"},"Sign":{"up":"green","down":"gray"}},
                  {"Gate":["a","b"],"Tag":["green","gray"]})
        t={"kind":transport.KIND,"source":p,"source_certificate":operator.discover(p)["certificate"],"target":q}
        r=transport.discover(t)
        self.assertEqual(r["status"],"verified",r)
        self.assertEqual(r["certificate"]["sorts"],{"Door":"Gate","Sign":"Tag"})
        q["operations"]["from"]["inputs"]=["Gate"]
        self.assertEqual(transport.discover(t)["status"],"open")


if __name__ == "__main__":
    unittest.main()
