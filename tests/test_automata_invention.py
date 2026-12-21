import copy
from itertools import product
import unittest

from logos.automata_invention import compile_recognizer, invent_recognizer, verify_recognizer


def spec_two():
    # Component 0 detects aaa; component 1 forbids bb.
    # Extra states in component 0 mimic the same residual or are unreachable.
    return {
        "alphabet":["a","b"],
        "components":[
            {"initial":0,"transitions":[[1,4],[2,4],[3,4],[3,3],[1,4],[5,5]],
             "accepting":[3,5]},
            {"initial":0,"transitions":[[0,1],[0,2],[2,2]],"accepting":[0,1]},
        ],
        "accept":["and",0,1],
    }


class ExactAutomataSynthesis(unittest.TestCase):
    def test_refinement_and_invented_minimal_concepts(self):
        s=spec_two()|{"accept":0}
        r=invent_recognizer(s)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(r["concepts"],4)
        self.assertEqual(r["audit"]["minimality"],"proved")
        self.assertTrue(r["counterexamples"])
        self.assertIn(["a","a","a"],r["counterexamples"])
        machine=r["certificate"]["machine"]
        self.assertEqual(len(machine["transitions"]),4)
        self.assertEqual(len(r["certificate"]["distinguishers"]),6)

    def test_exact_combination_and_held_out_words(self):
        s=spec_two()
        r=invent_recognizer(s)
        self.assertEqual(r["status"],"proved")
        self.assertTrue(verify_recognizer(s,r["certificate"])["valid"])
        recognize=compile_recognizer(s,r["certificate"])
        for n in range(9):
            for w in product("ab",repeat=n):
                text="".join(w)
                self.assertEqual(recognize(w),"aaa" in text and "bb" not in text)
        self.assertTrue(recognize("ab"*4096+"aaa"))
        self.assertFalse(recognize("ab"*4096+"b"))
        with self.assertRaises(ValueError):
            recognize("abaX")

    def test_distinct_boolean_representations(self):
        s=spec_two()|{"accept":["xor",0,["not",1]]}
        r=invent_recognizer(s)
        self.assertEqual(r["status"],"proved")
        recognize=compile_recognizer(s,r["certificate"])
        for n in range(7):
            for w in product("ab",repeat=n):
                text="".join(w)
                self.assertEqual(recognize(w),("aaa" in text)!=("bb" in text))

    def test_wrong_scope_and_truncated_certificate_rejected(self):
        s=spec_two(); cert=invent_recognizer(s)["certificate"]
        wrong_spec=s|{"accept":["or",0,1]}
        self.assertFalse(verify_recognizer(wrong_spec,cert)["valid"])
        self.assertFalse(verify_recognizer(s,cert|{"relation":[]})["valid"])
        self.assertFalse(verify_recognizer(s,cert|{"relation":cert["relation"][:-1]})["valid"])
        self.assertFalse(verify_recognizer(s,cert|{"distinguishers":[]})["valid"])

    def test_short_sample_agreement_is_not_a_certificate(self):
        s=spec_two()|{"accept":0}; c=invent_recognizer(s)["certificate"]
        false=copy.deepcopy(c)
        false["machine"]["accepting"]=[]
        self.assertFalse(verify_recognizer(s,false)["valid"])
        false=copy.deepcopy(c)
        false["distinguishers"]=[[i,j,[]] for i,j,_ in c["distinguishers"]]
        self.assertFalse(verify_recognizer(s,false)["valid"])
        # Minimality is optional; equating languages and proving minimality differ.
        audit=verify_recognizer(s,c|{"distinguishers":None})
        self.assertEqual(audit["equivalence"],"proved")
        self.assertEqual(audit["minimality"],"open")

    def test_budget_and_malformed_teacher(self):
        s=spec_two()
        r=invent_recognizer(s,budget=1)
        self.assertEqual(r["status"],"open")
        self.assertNotIn("certificate",r)
        with self.assertRaises(ValueError):
            invent_recognizer(s|{"accept":["not",True]})
        with self.assertRaises(ValueError):
            invent_recognizer({**s,"alphabet":["a","a"]})
        with self.assertRaises(ValueError):
            invent_recognizer({"examples":[["aaa",True]]})

    def test_empty_and_universal_languages_can_have_one_residual(self):
        for formula, answer in ((["or",0,["not",0]],True),
                                (["and",0,["not",0]],False)):
            s=spec_two()|{"accept":formula}
            r=invent_recognizer(s)
            self.assertEqual(r["concepts"],1)
            self.assertEqual(r["audit"]["minimality"],"proved")
            self.assertEqual(compile_recognizer(s,r["certificate"])(""),answer)
