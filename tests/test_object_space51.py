"""Independent finite oracles and formal boundary controls for FORGE's extensible IR."""
import copy
import itertools
import unittest

from frontier.forge.objects52 import compile_objects, replay, prove_path_identity, verify_path_identity


def ref(n):return {"ref":n}
def op(n,*args):return {"op":n,"args":list(args)}
def make():
    ty={"planet.nodes":{"kind":"axis","labels":["v","u"]},
        "other.nodes":{"kind":"axis","labels":["s","t"]}}
    a,b=list(ty)
    ty.update({ "R":{"kind":"relation","source":a,"target":a},
                "Q":{"kind":"matrix","source":a,"target":a},
                "Other":{"kind":"matrix","source":b,"target":b},
                "F":{"kind":"relation","source":a,"target":b},
                "subset":{"kind":"set","axis":a},
                "input":{"kind":"record","fields":{"arcs":"R","mass":"Q"}}})
    ob={"r":{"type":"R","value":[["v","u"],["u","v"],["v","u"]]},
        "s":{"type":"R","value":[["u","u"],["u","v"]]},
        "q":{"type":"Q","value":[["3/2","0/7"],[-1,0]]},
        "other":{"type":"Other","value":[[1,0],[0,1]]},
        "f":{"type":"F","value":[["u","t"],["v","s"]]}}
    return {"types":ty,"objects":ob}


class ExtensibleObjects(unittest.TestCase):
    def test_axes_order_and_arithmetic(self):
        p=make(); s=compile_objects(p)
        self.assertEqual(s.labels("planet.nodes"),["u","v"])
        self.assertEqual(s.value("q"),[[0,-1],[0,"3/2"]])
        expr=op("compose",ref("q"),ref("q"));z=s.evaluate(expr)
        self.assertEqual(z["value"],[[0,"-3/2"],[0,"9/4"]])
        self.assertTrue(replay(p,expr,z))
        self.assertFalse(replay(p,expr,z|{"value":[[0,0],[0,0]]}))
        p2=copy.deepcopy(p);p2["types"]["planet.nodes"]["labels"]=["u","v"]
        p2["objects"]["q"]["value"]=[[0,-1],[0,"3/2"]]
        self.assertEqual(s.fingerprint("q"),compile_objects(p2).fingerprint("q"))
        with self.assertRaises(ValueError):s.evaluate(op("compose",ref("q"),ref("other")))

    def test_finite_universe_is_in_fingerprint(self):
        p=make();s=compile_objects(p)
        m={k:copy.deepcopy(p[k]) for k in ("types","objects")};m["objects"]={"r":m["objects"]["r"]}
        m["types"]["planet.nodes"]["labels"].append("w")
        self.assertNotEqual(s.fingerprint("r"),compile_objects(m).fingerprint("r"))

    def test_new_semantic_type_and_objects(self):
        p=make()
        this={"self":True}
        p["types"]["survey.projection"]={"kind":"refine","base":"Q","predicate":op("eq",op("compose",this,this),this)}
        p["objects"]["project"]={"type":"survey.projection","value":[[1,0],[1,0]]}
        p["types"]["survey.configuration"]={"kind":"record","fields":{"projection":"survey.projection","shape":"R"}}
        s=compile_objects(p)
        s.extend("calibration",{"op":"record","type":"survey.configuration",
                              "fields":{"projection":ref("project"),"shape":ref("s")}})
        ext=s.extend("first",{"op":"field","name":"projection","arg":ref("calibration")})
        self.assertEqual(ext['fingerprint'],s.fingerprint("project"))
        self.assertEqual(compile_objects(s.export()).fingerprint("first"),ext['fingerprint'])
        with self.assertRaises(ValueError):
            s.evaluate({"op":"as","arg":ref("q"),"type":"survey.projection"})
        with self.assertRaises(ValueError):s.extend("first",ref("project"))
        p["objects"]["project"]["value"]=[[3,0],[0,0]]
        with self.assertRaises(ValueError):compile_objects(p)

    def test_bijective_transport_and_strict_failures(self):
        p=make();s=compile_objects(p);shift=lambda z:op("reindex",z,ref("f"),ref("f"))
        self.assertEqual(s.evaluate(shift(ref("q")))["value"],[["3/2",0],[-1,0]])
        direct=shift(op("compose",ref("r"),ref("s")))
        split=op("compose",shift(ref("r")),shift(ref("s")))
        self.assertEqual(s.evaluate(op("eq",direct,split))["value"],True)
        p["objects"]["f"]["value"]=[["u","t"],["v","t"]]
        with self.assertRaises(ValueError):compile_objects(p).evaluate(direct)
        with self.assertRaises(ValueError):s.evaluate(direct,budget=1)
        p["types"]["loop"]={"kind":"alias","of":"loop"}
        with self.assertRaises(ValueError):compile_objects(p)
        q=make();q["objects"]["q"]["value"][0][0]=True
        with self.assertRaises(ValueError):compile_objects(q)
        q=make();q["objects"]["cycle"]={"expr":ref("cycle")}
        with self.assertRaises(ValueError):compile_objects(q)

    def test_arbitrary_relations_exhaustive_oracle(self):
        p=make();s=compile_objects(p)
        left=op("support",op("compose",op("indicator",ref("r")),op("indicator",ref("s"))))
        right=op("compose",ref("r"),ref("s"))
        law=prove_path_identity(s,left,right);cert=law["certificate"]
        self.assertTrue(verify_path_identity(s,left,right,cert))
        self.assertFalse(verify_path_identity(s,left,right,cert|{"normal":[]}))
        # Actual labels, cardinalities and input edges change, but the
        # theorem still holds for arbitrary finite interpretations.
        smaller=copy.deepcopy(p)
        smaller["types"]={k:v for k,v in p["types"].items() if k in ("planet.nodes","R")}
        smaller["types"]["planet.nodes"]={"kind":"axis","labels":["other"]}
        smaller["objects"]={"r":{"type":"R","value":[]},
                            "s":{"type":"R","value":[["other","other"]]}}
        self.assertTrue(verify_path_identity(compile_objects(smaller),left,right,cert))
        E=[(i,j) for i in "uv" for j in "uv"]
        for r,sr in itertools.product(range(16),repeat=2):
            rset={e for i,e in enumerate(E) if r>>i&1};sset={e for i,e in enumerate(E) if sr>>i&1}
            p["objects"]["r"]["value"]=[list(e) for e in rset];p["objects"]["s"]["value"]=[list(e) for e in sset]
            ctx=compile_objects(p)
            expected=sorted([u,w] for u,w in E if any((u,v) in rset and (v,w) in sset for v in "uv"))
            self.assertEqual(ctx.evaluate(left)["value"],expected)
            self.assertEqual(ctx.evaluate(right)["value"],expected)

    def test_counting_not_boolean_and_opens(self):
        p=make();E=[list(e) for e in itertools.product("uv",repeat=2)]
        p["objects"]["r"]["value"]=E;p["objects"]["s"]["value"]=E;s=compile_objects(p)
        left=op("compose",op("indicator",ref("r")),op("indicator",ref("s")))
        right=op("indicator",op("compose",ref("r"),ref("s")))
        self.assertEqual(prove_path_identity(s,left,right)["status"],"open")
        self.assertNotEqual(s.evaluate(left)["value"],s.evaluate(right)["value"])
        self.assertEqual(prove_path_identity(s,op("support",ref("q")),ref("r"))["status"],"open")
        self.assertEqual(prove_path_identity(s,op("transpose",left),
                           op("compose",op("transpose",op("indicator",ref("s"))),
                                        op("transpose",op("indicator",ref("r")))))["status"],"verified")
        self.assertEqual(prove_path_identity(s,ref("r"),ref("r"),budget=0)["status"],"open")


class PathContainment(unittest.TestCase):
    def test_homomorphism_vs_real_counterinterpretation(self):
        from frontier.forge.objects52 import path_inclusion,check_path_inclusion
        s=compile_objects(make());r=ref("r")
        zig=op("compose",r,op("compose",op("transpose",r),r))
        yes=path_inclusion(s,r,zig); no=path_inclusion(s,zig,r)
        self.assertEqual(yes["certificate"]["map"],[0,1,0,1])
        self.assertEqual(check_path_inclusion(s,r,zig,yes["certificate"]),{"accepted":True,"polarity":"proof"})
        self.assertEqual(no["status"],"refuted")
        self.assertEqual(check_path_inclusion(s,zig,r,no["certificate"]),{"accepted":True,"polarity":"refutation"})
        self.assertFalse(check_path_inclusion(s,r,zig,yes["certificate"]|{"map":[0,0,1,1]})["accepted"])
        self.assertFalse(check_path_inclusion(s,r,zig,no["certificate"])["accepted"])
        self.assertFalse(check_path_inclusion(s,zig,r,no["certificate"]|
                         {"counterinterpretation":{"canonical_left":True,"path":[],"endpoints":[0,0]}})["accepted"])
        self.assertEqual(path_inclusion(s,r,zig,budget=2)["status"],"open")
        # A four-vertex concrete graph independently disproves the converse.
        E={("a","b"),("c","b"),("c","d")}
        triple={(a,d) for a,b in E for c,b1 in E if b==b1 for c1,d in E if c==c1}
        self.assertIn(("a","d"),triple-E)
