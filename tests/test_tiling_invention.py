import copy
import unittest

from logos.tiling_invention import invent_tiling, verify_tiling


DOMINO=[[[0,0],[1,0]]]
S_TILE=[[[0,0],[1,0],[1,1],[2,1]]]


def branch_and_color():
    return dict(board=[[x,y] for x in range(5) for y in range(5) if (x,y)!=(4,0)],
                tiles=S_TILE,motion="dihedral")


class TilingInvention(unittest.TestCase):
    def test_construction_exact_cover(self):
        s=dict(board=[[x,y] for x in range(4) for y in range(4)],
               tiles=DOMINO,motion="rotations")
        r=invent_tiling(s); c=r["certificate"]
        self.assertEqual(r["status"],"tileable")
        self.assertEqual(verify_tiling(s,c)["conclusion"],"tileable")
        self.assertEqual(sum(map(len,r["construction"])),16)
        self.assertFalse(verify_tiling(s,c|{"pieces":c["pieces"][:-1]})["valid"])
        self.assertFalse(verify_tiling(s,c|{"pieces":[c["pieces"][0]]*8})["valid"])

    def test_hall_cut_not_global_checkerboard_imbalance(self):
        cells=[(0,0),(1,0),(-1,0),(0,1),(0,-1)]
        board=[[a+x,b+y] for a,b in [(0,0),(5,0)] for x,y in cells]
        self.assertEqual(sum(1 if sum(v)%2 else -1 for v in board),0)
        s=dict(board=board,tiles=DOMINO,motion="rotations")
        r=invent_tiling(s); c=r["certificate"]
        self.assertEqual(r["status"],"untileable")
        self.assertEqual(r["lemmas"]["signed_cut"],1)
        bad=copy.deepcopy(c)
        bad["nodes"][0]["weights"]=[[0,-1]]
        self.assertFalse(verify_tiling(s,bad)["valid"])

    def test_balanced_area_and_nontrivial_coloring(self):
        s=dict(board=[[x,y] for y,length in ((0,4),(4,5)) for x in range(length)],
               tiles=[[[0,0],[1,0],[2,0]]],motion="translations")
        self.assertEqual(len(s["board"])%3,0)
        r=invent_tiling(s)
        self.assertEqual(r["status"],"untileable")
        self.assertEqual(r["lemmas"]["coloring"],1)
        c=copy.deepcopy(r["certificate"])
        c["nodes"][0]["weights"]=[[0,1]]
        self.assertFalse(verify_tiling(s,c)["valid"])

    def test_exhaustive_branch_with_separate_mod_three_children(self):
        s=branch_and_color();r=invent_tiling(s)
        self.assertEqual(r["status"],"untileable")
        c=r["certificate"]
        self.assertEqual(r["lemmas"],{"pivot":1,"coloring":2,"signed_cut":0})
        n=max(c["nodes"],key=lambda z:z["region"])
        self.assertEqual(n["lemma"],"pivot")
        self.assertEqual(len(n["children"]),2)
        self.assertTrue(all(x["modulus"]==3 for x in c["nodes"] if x["lemma"]=="coloring"))
        bad=copy.deepcopy(c); del bad["nodes"][-1]["children"][-1]
        self.assertFalse(verify_tiling(s,bad)["valid"])
        bad=copy.deepcopy(c); bad["nodes"][-1]["children"][0][1]^=1
        self.assertFalse(verify_tiling(s,bad)["valid"])

    def test_reflection_is_not_rotation(self):
        s=dict(board=[[0,1],[1,1],[1,0],[2,0]],tiles=S_TILE,motion="dihedral")
        c=invent_tiling(s)["certificate"]
        self.assertEqual(verify_tiling(s,c)["conclusion"],"tileable")
        self.assertFalse(verify_tiling(s|{"motion":"rotations"},c)["valid"])
        self.assertEqual(invent_tiling(s|{"motion":"rotations"})["status"],"untileable")

    def test_exact_gate_and_budget(self):
        s=branch_and_color()
        x=invent_tiling(s,budget=1)
        self.assertEqual(x["status"],"open")
        self.assertNotIn("certificate",x)
        self.assertFalse(verify_tiling(s,invent_tiling(s)["certificate"],budget=1)["valid"])
        with self.assertRaises(ValueError):
            invent_tiling(s|{"tiles":[[[0,0],[2,2]]]})
        with self.assertRaises(ValueError):
            invent_tiling(s|{"board":[[0,0],[0,0]]})

class TilingLemmaTransport(unittest.TestCase):
    def test_translation_and_sealed_extension(self):
        from logos.tiling_invention import reuse_tiling_obstruction
        s=branch_and_color()
        result=invent_tiling(s)
        target=s|{"board":[[x+10,y+8] for x,y in s["board"]]+
                          [[30+x,30+y] for x,y in s["tiles"][0]]}
        r=reuse_tiling_obstruction(target,s,result["certificate"],[10,8])
        self.assertEqual(r["status"],"untileable")
        self.assertEqual(r["transported_lemmas"],3)
        self.assertTrue(verify_tiling(target,r["certificate"])["valid"])

    def test_crossing_destroys_reusable_lemma(self):
        from logos.tiling_invention import reuse_tiling_obstruction
        s=dict(board=[[0,0],[1,0],[2,0]],tiles=DOMINO,motion="rotations")
        c=invent_tiling(s)["certificate"]
        t=s|{"board":s["board"]+[[3,0]]}
        self.assertEqual(reuse_tiling_obstruction(t,s,c,[0,0])["status"],"open")
        self.assertEqual(invent_tiling(t)["status"],"tileable")
