"""Public-CLI controls by an auditor; frozen before inspecting candidate outputs."""
import unittest
from hashlib import sha256
from benchmarks.open_inquiry_audit import (
    DIGEST, LOCK, ROOT, checked_bridges, checked_inquiry, checked_math, checked_synthesis,
)


class OpenInquiryIndependentAudit(unittest.TestCase):
    def test_preregistration_and_unrestricted_prose(self):
        self.assertEqual(sha256(LOCK.read_bytes()).hexdigest(),DIGEST)
        self.assertEqual(checked_inquiry(ROOT)['prose'],'open')

    def test_return_to_typed_goal_and_negative_evidence(self):
        self.assertTrue(checked_bridges(ROOT)['checked_two_premise_chain'])

    def test_new_session_query_no_view_oracle_supplied(self):
        self.assertTrue(checked_synthesis(ROOT)['independent_countermodel'])

    def test_frozen_mathematical_oracles(self):
        self.assertEqual([r['status'] for r in checked_math(ROOT)],
                         ['verified','open','verified','refuted'])


if __name__=='__main__':
    unittest.main()
