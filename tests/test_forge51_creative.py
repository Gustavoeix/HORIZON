"""Independent finite controls, adversarial contracts, and an infinite-state proof."""
import copy
import itertools
import unittest

from frontier.forge.creative import (capabilities, discover, make_lex_prefix,
                                      run_program, specialize_program, verify_candidate)


def translation(ds,goal="termination",src=None,dst=None):
    names=["u","v","w","z","t"][:len(ds[0])]
    t={"type":goal,"on":"S"}
    if goal=="unreachable":
        t.update({"from":src,"to":dst})
    return {"objects":{"S":{"type":"nonnegative_lattice","axes":names}},
            "relations":[{"type":"translation_steps","on":"S","deltas":ds}],"target":t}


def nested():
    p=translation([[1,1]])
    p["relations"]=[{"type":"affine_steps","on":"S","rules":[
        {"matrix":[[1,0],[1,1]],"offset":[-1,0],"guard":[1,0]},
        {"matrix":[[1,0],[0,1]],"offset":[0,-1],"guard":[0,1]}]}]
    return p


class TestAffineSynthesis(unittest.TestCase):
    def test_unbounded_lex(self):
        p=nested()
        out=discover(p,budget=100)
        self.assertTrue(out["verified"])
        self.assertEqual(out["certificate"]["rows"],[[1,0],[0,1]])
        self.assertEqual(run_program(p,out["program"])["certificate"],out["certificate"])
        # No positive multiple of v can rank both rules: first rule adds u to v
        # for unbounded u, while the second rule demands its coefficient > 0.
        self.assertFalse(discover(p,budget=500,ablate=("composition",))["verified"])
        self.assertFalse(discover(p,budget=500,ablate=("theory",))["verified"])
        self.assertTrue(discover(translation([[-1,0]]),ablate=("theory",))["verified"])
        self.assertFalse(verify_candidate(p,{"kind":"lexicographic_ranking","rows":[[1000000,1]]}))

    def test_typed_hole_and_replay(self):
        p=nested()
        a={"op":"coord","name":"u"}
        b={"op":"coord","name":"v"}
        r=run_program(p,make_lex_prefix([a]))
        self.assertFalse(r['verified'])
        self.assertEqual(r['pending'],[1])
        self.assertFalse(run_program(p,make_lex_prefix([a],{"op":"closed"}))['verified'])
        self.assertTrue(run_program(p,make_lex_prefix([a],make_lex_prefix([b],{"op":"closed"})))['verified'])
        self.assertFalse(run_program(p,make_lex_prefix([b,a],{"op":"closed"}))['verified'])

    def test_transfer_rechecking(self):
        src=nested()
        r=discover(src)
        p=copy.deepcopy(src)
        p['objects']['S']['axes']=['fuel','queue']
        rename={'u':'fuel','v':'queue'}
        self.assertTrue(specialize_program(r['program'],rename,p)['verified'])
        p['relations'][0]['rules'][1]['offset']=[0,1]
        self.assertFalse(specialize_program(r['program'],rename,p)['verified'])

    def test_exact_invariant_and_negative(self):
        p=translation([[-1,11]],"unreachable",[1,0],[0,10])
        r=discover(p)
        self.assertTrue(r['verified'])
        self.assertEqual(r['certificate']['row'],[11,1])
        p['target']['to']=[0,11]
        self.assertFalse(verify_candidate(p,r['certificate']))
        self.assertFalse(discover(p)['verified'])

    def test_monotone_barrier(self):
        p=translation([[-1,0],[0,-1]],"unreachable",[1,1],[3,4])
        r=discover(p)
        self.assertEqual(r['certificate']['kind'],'monotone_separator')
        self.assertFalse(verify_candidate(p,{'kind':'conservation_separator','row':r['certificate']['row']}))
        self.assertFalse(verify_candidate(p,{'kind':'monotone_separator','row':[-1,0]}))

    def test_composed_coordinate(self):
        # Neither single counter ranks both steps; u+v does.
        p=translation([[-2,1],[1,-2]])
        r=discover(p)
        self.assertTrue(r['verified'])
        self.assertEqual(r['certificate']['rows'],[[1,1]])
        self.assertFalse(discover(p,ablate=['coordinates_only'])['verified'])

    def test_exhaustion_and_nonsensical_inputs(self):
        p=nested()
        for b in range(7):
            r=discover(p,budget=b)
            self.assertFalse(r['verified'])
            self.assertLessEqual(r['work_used'],b)
        bad=copy.deepcopy(p)
        bad['relations'][0]['rules'][0]['guard']=[0,0]
        self.assertEqual(capabilities(bad),[])
        self.assertFalse(discover(bad)['verified'])
        bad=copy.deepcopy(p);bad["relations"].append({"type":"unknown","on":"S"})
        self.assertFalse(verify_candidate(bad,discover(p)['certificate']))
        self.assertFalse(verify_candidate(p,{"kind":"lexicographic_ranking","rows":[[True,0],[0,1]]}))
        self.assertFalse(verify_candidate(p,{"kind":"lexicographic_ranking","rows":[[1,0],[0,0]]}))
        self.assertFalse(verify_candidate(p,{"kind":"lexicographic_ranking","rows":[[-1,0],[0,1]]}))
        self.assertFalse(run_program(p,make_lex_prefix([{"op":"coord","name":"typo"}]))['verified'])

    def test_fixed_point_and_endpoint_oracle(self):
        # Build concrete edges from all these systems independently. A terminating
        # result cannot admit an enabled self-loop; a separating certificate
        # cannot reject a one-step example. This test is not the universal proof.
        for u,v in itertools.product(range(-2,3), repeat=2):
            if not (u or v):continue
            p=translation([[u,v],[0,0]])
            self.assertFalse(discover(p,budget=60)['verified'])
            s=[3,3];t=[3+u,3+v]
            p=translation([[u,v]],'unreachable',s,t)
            self.assertFalse(discover(p,budget=100)['verified'])

    def test_counterexample_prunes(self):
        p=translation([[2,1],[-1,-2]],'unreachable',[0,0],[1,1])
        r=discover(p,budget=500)
        L=r["local_theory"]
        for w in L['counterexamples']:
            a,b=w['from'],w['to']
            self.assertIn([j-i for i,j in zip(a,b)],[[2,1],[-1,-2]])
            self.assertGreater(sum(i*j for i,j in zip(w['rejected'],b)),sum(i*j for i,j in zip(w['rejected'],a)))
        self.assertGreater(L["pruned_by_reused_counterexample"],0)

    def test_counter_to_word_program_transfer(self):
        # Mapping forgets order, unlike alpha-renaming of two isomorphic graphs.
        old=discover(nested())["program"]
        p={"objects":{"W":{"type":"finite_alphabet","symbols":["R","B","A"]}},
           "relations":[{"type":"substring_rewrite_rules","on":"W","pairs":[
               {"lhs":["R","A"],"rhs":["A","B","B","A"]},
               {"lhs":["B"],"rhs":["A","A"]}
           ]}],"target":{"type":"termination","on":"W"}}
        got=specialize_program(old,{"u":"R","v":"B"},p)
        self.assertTrue(got["verified"])
        self.assertEqual(got["certificate"]["kind"],"contextual_word_ranking")
        r=discover(p)
        self.assertTrue(r["verified"])
        self.assertTrue(verify_candidate(p,r["certificate"]))
        self.assertFalse(discover(p,ablate=["transfer"])["verified"])
        for l,rword in itertools.product([[],["A"],["R","B"]],repeat=2):
            for pair in p["relations"][0]["pairs"]:
                def values(z):
                    return tuple(sum(row[p['objects']['W']['symbols'].index(c)] for c in z) for row in got['certificate']['rows'])
                self.assertGreater(values(l+pair["lhs"]+rword),values(l+pair["rhs"]+rword))
        # Count-preserving rewrite: the certificate says nothing about it.
        p["relations"][0]["pairs"].append({"lhs":["R","B"],"rhs":["B","R"]})
        self.assertFalse(specialize_program(old,{"u":"R","v":"B"},p)["verified"])
        self.assertFalse(verify_candidate(p,got["certificate"]))
