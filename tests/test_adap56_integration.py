"""Public MRA integration and cross-scope non-promotion."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from frontier.harness import invoke
from frontier.forge import operator56

ROOT=Path(__file__).resolve().parents[1]


def ex(name):
    return json.loads((ROOT/"examples"/name).read_text())


def chain():
    s=["low","middle","high"]
    return {"kind":"finite_operator_synthesis","sorts":{"E":s},
            "operations":{"max":{"inputs":["E","E"],"output":"E","table":[s[max(i,j)] for i in range(3) for j in range(3)]},
                          "flip":{"inputs":["E"],"output":"E","table":s[::-1]}},
            "inputs":["E","E"],"output":"E","target":[s[min(i,j)] for i in range(3) for j in range(3)]}


class PublicIntegration(unittest.TestCase):
    def test_reuse_nonisomorphic_structure_and_replay_original(self):
        first=chain()
        source=operator56.discover(first)["certificate"]
        target=ex("forge56-finite-shortcut.json")["forge"]
        p={"kind":"finite_operator_reinterpretation","source":first,"source_certificate":source,
           "target":target,"rename":{"max":"combine","flip":"reflect"}}
        v=invoke("FORGE ACCELERATE",{"forge":p,"detail":"full","budget":5000})
        self.assertEqual(v["status"],"verified")
        self.assertEqual(v["insight"]["decision"],"reuse_same_program_under_checked_new_semantics")
        self.assertTrue(invoke("VERIFY",{"forge":p,"certificate":v["certificate"]})["accepted"])
        altered=p | {"rename":{"max":"combine","flip":"combine"}}
        self.assertFalse(invoke("VERIFY",{"forge":altered,"certificate":v["certificate"]})["accepted"])
        self.assertEqual(invoke("FORGE ACCELERATE",{"forge":altered,"detail":"full","budget":5000})["status"],"open")

    def test_macro_inlined_and_checked_against_base_grammar(self):
        first=chain()
        items=first["sorts"]["E"]
        goal=first | {"target":[items[min(2-i,j)] for i in range(3) for j in range(3)]}
        p={"kind":"finite_operator_macro_synthesis","definition":first,
           "source_certificate":operator56.discover(first)["certificate"],"symbol":"meet","target":goal}
        v=invoke("FORGE ACCELERATE",{"forge":p,"detail":"full","budget":5000})
        self.assertEqual(v["status"],"verified")
        self.assertTrue(invoke("VERIFY",{"forge":p,"certificate":v["certificate"]})["accepted"])
        self.assertFalse(any(row.get("op")=="meet" for row in v["insight"]["program"]["nodes"]))
        self.assertEqual(invoke("RESEARCH",{"forge":p|{"symbol":"flip"},"evaluation":True})["status"],"open")

    def test_diagnosis_then_native_assist_compact_replay(self):
        d=invoke("FORGE ACCELERATE",ex("forge56-bottleneck.json"))
        self.assertEqual(d["insight"]["mandatory"],["return_bridge"])
        self.assertEqual(d["insight"]["state"],"repairable")
        p=ex("forge56-adaptive-assist.json")
        with TemporaryDirectory() as root:
            compact=invoke("FORGE ACCELERATE",p|{"detail":"compact"},root)
            self.assertEqual(compact["status"],"verified")
            expected={"receipt":compact["receipt"],"expected_problem":compact["problem"],
                      "expected_insight":compact["insight"]}
            self.assertEqual(set(compact["insight"]["discharged"]),{"algebraic_model","return_bridge"})
            self.assertTrue(invoke("FORGE ACCELERATE REPLAY",expected,root)["accepted"])
            forged=compact["insight"]|{"discharged":["presentation_extra"]}
            self.assertFalse(invoke("FORGE ACCELERATE REPLAY",expected|{"expected_insight":forged},root)["accepted"])
            open_arm=invoke("FORGE ACCELERATE",p|{"forge":p["forge"]|{"policy":"declared"}},root)
            self.assertEqual(open_arm["status"],"open")


if __name__ == "__main__":
    unittest.main()
