"""Native host regression: flags, replay polarity, and compatibility."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from frontier.forge.audit51 import heldout51
from frontier.harness import invoke


class TestForge51Native(TestCase):
    def test_original_erdos_sublemma_and_adversarial_changes(self):
        f = Path(__file__).resolve().parents[1] / "examples/forge51_erdos60_polynomial.json"
        packet = json.loads(f.read_text())
        with TemporaryDirectory() as d:
            r = invoke("FRONTIER RESEARCH", packet, d)
            self.assertEqual(r["status"], "verified")
            self.assertEqual(r["host_calls"], 0)
            keep = {"forge": packet["forge"], "certificate": r["certificate"]}
            v = invoke("FRONTIER VERIFY", keep, d)
            self.assertTrue(v["accepted"])
            self.assertEqual(v["polarity"], "proof")
            corrupted = deepcopy(keep)
            corrupted["forge"]["relations"][0]["bounds"][0][1] = "2"
            self.assertFalse(invoke("FRONTIER VERIFY", corrupted, d)["accepted"])
            self.assertFalse(list(Path(d).iterdir()))

    def test_mixed_proof_never_accepts_a_refuting_witness_as_a_positive_child(self):
        goals = {tag: p for tag, _, p in heldout51()}
        proof = goals["mixed_convex_box"]
        fail = goals["false_box_bound"]
        union = {
            "objects": proof["objects"] | fail["objects"],
            "relations": proof["relations"] + fail["relations"],
            "target": {"type": "all_of", "targets": [proof["target"], fail["target"]]},
        }
        with TemporaryDirectory() as d:
            p = {"forge": union, "evaluation": True}
            r = invoke("FRONTIER RESEARCH", p, d)
            # A counterexample in one focus cannot refute truth under
            # arbitrary ambient relations. It may not close the conjunction
            # or be lifted before feasibility of the ambient is certified.
            self.assertEqual(r["status"], "open")
            self.assertIsNone(r["certificate"])
            atomic = invoke("FRONTIER RESEARCH", {"forge": fail, "evaluation": True}, d)
            self.assertEqual(atomic["status"], "refuted")
            submitted = {"forge": fail, "certificate": atomic["certificate"]}
            v = invoke("FRONTIER VERIFY", submitted, d)
            self.assertTrue(v["accepted"])
            self.assertEqual(v["polarity"], "refutation")
            v = invoke("FRONTIER VERIFY", submitted | {"forge": union}, d)
            self.assertFalse(v["accepted"])

    def test_structural_conjunction_shares_lemmas_and_mixed_types(self):
        goals = {tag: p for tag, _, p in heldout51()}
        a = goals["three_stage_normalizer"]
        b = goals["duplicated_weather"]
        p = {"objects": a["objects"] | b["objects"],
             "relations": a["relations"] + b["relations"],
             "target": {"type": "all_of", "targets": [a["target"], b["target"], b["target"]]}}
        with TemporaryDirectory() as d:
            r = invoke("FRONTIER RESEARCH", {"forge": p, "evaluation": True}, d)
            self.assertEqual(r["status"], "verified")
            self.assertEqual(len(r["certificate"]["children"]), 2)
            v = invoke("FRONTIER VERIFY", {"forge": p, "certificate": r["certificate"]}, d)
            self.assertTrue(v["accepted"])
            self.assertEqual(v["polarity"], "proof")

    def test_legacy_benchmark_reproduces_exact_case_counts(self):
        r = invoke("FRONTIER BENCHMARK", {"suite": "5.0"})
        arms = {tuple(x["disabled"]): x for x in r["evaluation"]["ablation_arms"]}
        self.assertEqual(arms[()]["exact"], 6)
        self.assertEqual(sum(i["work"] for i in arms[()]["rows"]), 222)
        self.assertEqual(sum(i["work"] for i in arms[("library",)]["rows"]), 405)
