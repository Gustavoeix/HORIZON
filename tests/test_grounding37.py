import copy
import unittest

from frontier.harness import invoke
from logos.grounding37 import T336,T432,dispatch,source,trajectory,verify


class Grounding37(unittest.TestCase):
    def test_status_counts_prior_structural_and_new_strictly_separately(self):
        stat=invoke("FRONTIER GROUNDING STATUS",{})
        old=stat["legacy"]
        self.assertEqual((old["structural_rows"],old["preliminary_grounded"],old["pending"]),
                         (24749,4051,20698))
        self.assertEqual(old["verified_proof_trajectories_admitted"],0)
        self.assertEqual([(x["tier"],x["count"]) for x in stat["tiers"]],
                         [("legacy_structural_only",24749),
                          ("source_reviewed_manuscript",2),
                          ("new_curated_mechanically_replayed",2)])
        with self.assertRaises(ValueError):
            source("caller-says-reviewed")

    def test_graph_orientations_replayed_including_singleton(self):
        record=invoke("FRONTIER GROUNDING TRAJECTORY",{"trajectory_id":T432})
        c=record["certificate"]
        self.assertEqual(record["replay"]["status"],"verified")
        self.assertEqual(c["payload"]["result"]["component_roots"],[[1],[4],[6]])
        bad=copy.deepcopy(c)
        bad["payload"]["steps"][2]["ledger"][0]["nonroots"]=2
        self.assertEqual(verify(bad)["status"],"rejected")
        bad=copy.deepcopy(c)
        bad["input"]["arcs"].append([0,3])
        self.assertEqual(verify(bad)["status"],"rejected")

    def test_gluing_zero_separator_and_novel_joint_rejection(self):
        out=trajectory(T336)
        c=out["certificate"]
        self.assertEqual(c["payload"]["steps"][2]["full_assignments"],16)
        self.assertEqual(c["payload"]["steps"][2]["zero_separator_assignments"],8)
        self.assertEqual(verify(c)["status"],"verified")
        bad=copy.deepcopy(c)
        # Symmetric shift preserving total: still must pass the exact product
        # identity and original bag marginals, not merely normalization.
        jointly=bad["payload"]["result"]["joint"]
        jointly[0],jointly[1]=jointly[1],jointly[0]
        self.assertEqual(verify(bad)["status"],"rejected")

    def test_false_source_and_promoted_tier_are_not_admitted(self):
        c=trajectory(T432)["certificate"]
        bad=copy.deepcopy(c);bad["source_id"]="legacy-trajectory-180"
        self.assertEqual(verify(bad)["status"],"rejected")
        bad=copy.deepcopy(c);bad["tier"]="legacy_replayed"
        self.assertEqual(verify(bad)["status"],"rejected")
        bad=copy.deepcopy(c);bad["source_record_hash"]="0"*64
        self.assertEqual(verify(bad)["status"],"rejected")
        self.assertFalse(source(c["source_id"])["admitted_legacy_trajectory"])

    def test_source_supervision_only_for_actual_replayed_controls(self):
        cs=[trajectory(t)["certificate"] for t in (T432,T336)]
        fit=invoke("FRONTIER GROUNDING TRAIN",{"certificates":cs})
        self.assertEqual((fit["reviewed_source_roles"],fit["legacy_trajectories_admitted"]),(2,0))
        self.assertEqual(fit["model"]["origins"],{"source_reviewed":2})
        self.assertFalse(fit["evaluation"])
        self.assertTrue(any(w for values in fit["model"]["weights"].values() for w in values.values()))
        forged=copy.deepcopy(cs)
        forged[1]["payload"]["result"]["mass"]=0
        with self.assertRaisesRegex(ValueError,"unreplayed"):
            dispatch("GROUNDING TRAIN",{"certificates":forged})
        with self.assertRaisesRegex(ValueError,"repeated"):
            dispatch("GROUNDING TRAIN",{"certificates":[cs[0],cs[0]]})
