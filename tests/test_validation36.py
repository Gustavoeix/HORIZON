"""Independent mathematical regression and simulated intake-schema tests.

No provider requests occur here. The test double pokes the verification logic;
valid unit schema is not evidence that a real host benchmark has run.
"""
from copy import deepcopy
from unittest import TestCase

from benchmarks.validation36 import (
    ARMS, MATH_LOCK, digest, mathematical_controls, verify_host_comparison,
)


def fake_adapters():
    case={"case_id":"unit-case","problem_sha256":digest("unit problem"),
          "prompts":dict(zip(ARMS,map(digest,ARMS),strict=True))}
    p={"schema":"frontier_host_ab_v1","run_id":"unit_run","provider":"unit",
       "model":"unit","model_build":"unit-rev","settings_sha256":digest("unit config"),
       "budget":{"max_calls":3,"total_tokens":131,"wall_ms":60},
       "treatments":{a:digest(["unit treatment",a]) for a in ARMS},"cases":[case],
       "schedule":[[case["case_id"],a] for a in ARMS]}
    h=digest(p)
    refs=["unit-run-0","unit-run-1"]
    runs={}
    uses={}
    for i,(ref,a) in enumerate(zip(refs,ARMS,strict=True)):
        call="unit-call-"+str(i)
        session="unit-session-"+str(i)
        runs[ref]=dict(source="verified_isolated_runner",run_id=p["run_id"],ref=ref,ordinal=i,
                       case_id=case["case_id"],arm=a,protocol_sha256=h,
                       problem_sha256=case["problem_sha256"],prompt_sha256=case["prompts"][a],
                       treatment_sha256=p["treatments"][a],settings_sha256=p["settings_sha256"],
                       budget=deepcopy(p["budget"]),session_id=session,isolated=True,fresh=True,
                       isolated_workdir=True,all_calls_recorded=True,clock_id="unit-runner",
                       started_ns=i*100_000_000,finished_ns=i*100_000_000+10_000_000,
                       call_refs=[call],status="proved" if i==1 else "open",artifact_sha256=digest(ref))
        uses[call]=dict(source="provider_reported",measurement="actual",provider="unit",model="unit",
                         model_build="unit-rev",settings_sha256=p["settings_sha256"],ref=call,
                         provider_request_id="unit-rpc-"+str(i),session_id=session,input_tokens=35,
                         output_tokens=19,total_tokens=54,cached_input_tokens=0,reasoning_tokens=7)
    accepted_artifacts={r["artifact_sha256"]:r["status"] for r in runs.values()}
    def replay(problem,artifact,verdict):
        return accepted_artifacts.get(artifact) if problem==case["problem_sha256"] else None
    return p,h,refs,runs,uses,replay


class HostAdmission(TestCase):
    def trial(self,edit=lambda *_:None):
        p,h,refs,runs,uses,replay=fake_adapters()
        edit(p,refs,runs,uses)
        return verify_host_comparison(p,h,refs,lookup_run=runs.__getitem__,
                                      lookup_usage=uses.__getitem__,replay=replay)

    def test_simulated_schema_only_with_three_trusted_callbacks(self):
        p,h,refs,*_=fake_adapters()
        self.assertEqual(verify_host_comparison(p,h,refs)["status"],"rejected")
        r=self.trial()
        self.assertEqual(r["status"],"admitted")
        row=r["pairs"][0]["model_frontier"]
        self.assertEqual(row["tokens"]["total_tokens"],54)
        self.assertEqual(row["wall_ms"],10.0)
        self.assertEqual(row["status"],"proved")

    def test_no_estimates_synthetic_telemetry_or_accounting_mismatch(self):
        for k,v in [("measurement","estimated"),("source","synthetic"),("model_build","other"),
                    ("total_tokens",55),("reasoning_tokens",20),("cached_input_tokens",36),
                    ("input_tokens",True),("provider_request_id","unit-rpc-1")]:
            with self.subTest(k=k,v=v):
                r=self.trial(lambda p,refs,runs,uses: uses["unit-call-0"].__setitem__(k,v))
                self.assertEqual(r["status"],"rejected")

    def test_requires_isolation_same_problem_same_budget_and_timing(self):
        for k,v in [("fresh",False),("isolated_workdir",False),("all_calls_recorded",False),
                    ("session_id","unit-session-1"),("prompt_sha256",digest("other")),
                    ("problem_sha256",digest("other")),("treatment_sha256",digest("other")),
                    ("budget",{"max_calls":3,"total_tokens":168,"wall_ms":60}),
                    ("clock_id","other"),("finished_ns",61_000_000),("ordinal",1),
                    ("artifact_sha256",digest("unverified"))]:
            with self.subTest(k=k,v=v):
                r=self.trial(lambda p,refs,runs,uses: runs[refs[0]].__setitem__(k,v))
                self.assertEqual(r["status"],"rejected")

    def test_lock_pair_completeness_and_provider_source(self):
        for f in (
            lambda p,refs,runs,uses: p.__setitem__("model","other"),
            lambda p,refs,runs,uses: refs.pop(),
            lambda p,refs,runs,uses: refs.reverse(),
            lambda p,refs,runs,uses: refs.extend(refs),
            lambda p,refs,runs,uses: refs.__setitem__(0,runs[refs[0]]),
            lambda p,refs,runs,uses: uses.pop("unit-call-0"),
            lambda p,refs,runs,uses: runs[refs[0]]["call_refs"].append("unit-call-0"),
        ):
            self.assertEqual(self.trial(f)["status"],"rejected")

    def test_valid_subrequests_cannot_exceed_aggregate_token_allowance(self):
        def over(p,refs,runs,uses):
            for i in ("unit-call-new-1","unit-call-new-2"):
                uses[i]=dict(uses["unit-call-0"],ref=i,provider_request_id=i)
                runs[refs[0]]["call_refs"].append(i)
        self.assertEqual(self.trial(over)["reason"],"aggregate token budget exceeded")


class TransferControl(TestCase):
    def test_public_forest_transfer_vs_independent_full_chain_oracle(self):
        r=mathematical_controls()
        self.assertEqual(r["math_lock"],MATH_LOCK)
        self.assertEqual(r["host"]["status"],"not_run")
        self.assertIsNone(r["host"]["provider_tokens"])
        self.assertEqual([x["betti"] for x in r["transfer_controls"]],
                         [[1,2,1],[1,2,0],[1,1,0],[2,3,2]])
        self.assertEqual(sum(len(x["query_statuses"]) for x in r["transfer_controls"]),18)
        self.assertEqual({s for row in r["transfer_controls"] for s in row["query_statuses"]},
                         {"bounds","nontrivial","not_cycle"})
