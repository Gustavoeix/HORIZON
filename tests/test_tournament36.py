import copy
import json
import unittest
from dataclasses import replace

from frontier.harness import invoke
from logos import deep_search, tournament36
from logos.morphe import read


def obstruction_chain():
    a=["and","p","q"]; b=["and","a","s"]
    return dict(objects={x:"Bool" for x in "pqsar"},
        context=["p","q","s",["implies",a,"a"],["implies",b,["not","p"]]],
        goal="r",tournament_lemmas=[a,b],
        tournament_strategies=["deduction","bidirectional"])


class StrategyTournament36(unittest.TestCase):
    def test_two_intermediate_lemmas_compose_to_checked_proof(self):
        d=obstruction_chain(); s=read(d)
        control=tournament36.run(s,dict(d,tournament_lemmas=[]),100)
        self.assertEqual(control["status"],"open")
        r=tournament36.run(s,d,100)
        self.assertEqual(r["status"],"proved")
        self.assertEqual(r["verified_lemmas"],2)
        self.assertLessEqual(r["spent"],100)
        proof=json.loads(json.dumps(r["certificate"]))
        self.assertTrue(tournament36.verify(s,proof))
        self.assertEqual([x["lemma"] for x in proof["lemmas"]],d["tournament_lemmas"])
        self.assertFalse(deep_search.verify(s,proof["residual"]))

    def test_resumable_partial_is_not_a_proof(self):
        d=obstruction_chain()
        first=invoke("FRONTIER TOURNAMENT36",dict(problem=d,budget=5))
        self.assertEqual(first["status"],"suspended")
        partial=invoke("FRONTIER TOURNAMENT36 REPLAY",dict(problem=d,certificate=first["certificate"]))
        self.assertEqual(partial["status"],"partial")
        self.assertEqual(len(partial["lemmas"]),1)
        self.assertFalse(tournament36.verify(read(d),first["certificate"]))
        cursor=json.loads(json.dumps(first["cursor"]))
        duplicate=copy.deepcopy(cursor)
        second=invoke("FRONTIER TOURNAMENT36",dict(problem=d,budget=80,cursor=cursor))
        self.assertEqual(cursor,duplicate)
        self.assertEqual(second["status"],"proved")
        self.assertEqual(invoke("FRONTIER TOURNAMENT36 REPLAY",dict(
            problem=d,certificate=second["certificate"]))["status"],"proved")
        with self.assertRaisesRegex(ValueError,"binding"):
            invoke("FRONTIER TOURNAMENT36",dict(problem=dict(d,tournament_quantum=1),budget=80,cursor=cursor))

    def test_proof_under_extra_premises_is_not_exportable(self):
        d=obstruction_chain();s=read(d)
        r=tournament36.run(s,d,100)
        cert=copy.deepcopy(r["certificate"])
        cert["lemmas"].reverse()
        self.assertIsNone(tournament36.replay(s,cert))
        fake=copy.deepcopy(r["certificate"])
        extra=("and","p","q")
        local=replace(s,gamma=s.gamma+(extra,),G=(extra,))
        invented=deep_search.run(local,d,15)
        self.assertEqual(invented["status"],"proved")
        fake["lemmas"][0]["proof"]=invented["certificate"]
        self.assertIsNone(tournament36.replay(s,fake))

    def test_duplicate_lane_retires_without_refuting(self):
        d=dict(objects={x:"Bool" for x in "pqrst"},
            context=["p",["implies","p","q"],["implies","p","s"],["implies","p","t"]],
            goal="r",tournament_quantum=1,tournament_patience=1,
            tournament_strategies=["deduction","bidirectional"])
        r=tournament36.run(read(d),d,100)
        self.assertEqual(r["status"],"open")
        self.assertNotIn("certificate",r)
        self.assertGreater(r["retired"],0)
        self.assertIn(dict(lane="bidirectional",spent=1,novel=0,
                           outcome="stagnant_without_novelty"),r["trace"])
        self.assertEqual(r["spent"],sum(x["spent"] for x in r["trace"]))
