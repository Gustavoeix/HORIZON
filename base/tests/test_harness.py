import unittest, tempfile, sqlite3, json, concurrent.futures
from pathlib import Path
from harness import runtime, engines, hive, evolve
from harness.__main__ import parse
from benchmarks.compare import case


def spec(i):
    return dict(
        goal=str(i),
        role="ANALYSIS",
        domain="R",
        strategy="square",
        tools=[],
        success="proof",
        stop="witness",
        cost=2,
    )


class Regression(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.db = t.name + "/mission"

    def call(self, op, **d):
        return runtime.execute(self.db, "a", op, d)

    def start(self, n=0, **d):
        return self.call(
            "init",
            agents=n,
            host_slots=6,
            native_tool="contract fixture",
            depth_one=True,
            target="forall x in R",
            **d
        )

    def test_zero(self):
        self.start()
        self.call("task", **spec(1))
        self.assertFalse(self.call("schedule"))
        with self.assertRaises(ValueError):
            self.call("authorize", agents=6)

    def test_limits(self):
        with self.assertRaises(ValueError):
            self.start(7)
        self.assertEqual(self.call("init", agents=6)["limit"], 0)
        self.assertEqual(self.call("next")["protocol"], "kairos")

    def test_concurrency(self):
        self.start(4)
        for i in range(8):
            self.call("task", **spec(i))
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            self.assertEqual(
                sum(map(len, pool.map(lambda _: self.call("schedule"), range(4)))), 4
            )
        self.assertEqual(len(self.call("resume")["reconcile"]), 4)

    def test_budget(self):
        self.start(6, budget=3)
        for i in range(4):
            self.call("task", **spec(i))
        self.assertEqual(
            sum(x["allocation"] for x in self.call("schedule").values()), 3
        )

    def test_lifecycle_contract(self):
        self.start(1)
        k = self.call("task", **spec(1))
        self.call("schedule")
        with self.assertRaises(ValueError):
            self.call("move", id=k, to="RUNNING")
        for state in [
            "RUNNING",
            "WAITING",
            "SUSPENDED",
            "RESUMED",
            "RUNNING",
            "TERMINATED",
        ]:
            self.call(
                "move", id=k, to=state, native="unit-test", receipt="schema fixture"
            )
        self.assertEqual(self.call("status")["slots"], 0)

    def test_duplicates(self):
        self.start()
        self.call("task", **spec(2))
        with self.assertRaises(ValueError):
            self.call("task", **spec(2))
        d = case(4)
        self.call("exact", **d)
        d["task"]["poly"].reverse()
        self.assertTrue(self.call("exact", **d)["cache"])

    def test_replay(self):
        self.start()
        self.call(
            "record", id="p", claim={2: "∀x ∈ ℝ", 10: "x>0"}, status="open", kind="gap"
        )
        self.assertEqual(self.call("get", key="m:p")["claim"]["2"], "∀x ∈ ℝ")
        self.assertEqual(len(self.call("delta", after=1)), 1)
        self.call("pause")
        self.call("resume")
        runtime.execute(self.db, "b", "branch", {"from": "a", "revision": 2})
        self.assertEqual(runtime.execute(self.db, "b", "status")["limit"], 0)

    def test_tamper(self):
        self.start()
        c = sqlite3.connect(self.db)
        with c:
            c.execute("UPDATE log SET prev='bad'")
        with self.assertRaises(ValueError):
            self.call("status")
        c.close()

    def test_invalidate(self):
        self.start()
        for name, deps in [("lemma", []), ("proof", ["lemma"])]:
            self.call(
                "record",
                kind="proof",
                claim="x=x",
                status="audited",
                proof="refl",
                review="checked",
                id=name,
                deps=deps,
            )
        self.call("invalidate", id="lemma", reason="scope")
        self.assertEqual(self.call("get", key="m:proof")["status"], "open")

    def test_migration(self):
        import hermes, aion

        self.start()
        p = Path(self.db + "old")
        orig = dict(original="x=x", sufficient="reflexivity", obstacle="check")
        aion.control(p, orig, packet=hermes.start(orig))
        k = self.call("import", path=str(p), original=orig)
        self.assertEqual(self.call("get", blob=k)["state"], json.loads(p.read_text()))

    def test_evolution(self):
        self.start()
        self.call("failure", reason="timeout")
        r = self.call("failure", reason="timeout")
        self.assertEqual(r["decision"], "rejected")
        with self.assertRaises(ValueError):
            self.call("approve", id=r["id"], approval=True, audit=True)

    def test_commands(self):
        self.assertEqual(parse("ARITHMOS INIT — 4 AGENTS"), ("init", 4))
        self.assertEqual(parse("Inicialize o ARITHMOS sem subagentes."), ("init", 0))
        self.assertEqual(parse("ARITHMOS PERSISTENCE RESUME")[0], "resume")

    def test_host_contract(self):
        self.assertTrue(engines.verify())
        self.assertIn(
            "name: arithmos",
            (engines.ROOT / ".agents/skills/arithmos/SKILL.md").read_text(),
        )
        self.assertIn("KAIROS", engines.protocol("kairos"))

    def test_crash(self):
        import subprocess, sys

        self.start()
        code = "import sqlite3,os,sys;c=sqlite3.connect(sys.argv[1]);c.execute('DELETE FROM log');os._exit(17)"
        self.assertEqual(
            subprocess.run([sys.executable, "-c", code, self.db]).returncode, 17
        )
        self.assertEqual(self.call("verify"), 1)

    def test_snapshot(self):
        self.start()
        key = self.call("checkpoint", scope="proof")
        self.assertEqual(
            runtime.execute(self.db, "fork", "restore", dict(blob=key)), "forall x in R"
        )
        self.assertEqual(runtime.execute(self.db, "fork", "status")["status"], "paused")

    def test_pilots(self):
        self.start(2)
        for k in (1, 2):
            d = case(k)
            j = self.call("task", **spec(k), pilot=d, requires_pilot=True)
            m = self.call("exact", **d)
            self.call("pilot", id=j, evidence=m["id"][2:])
        self.assertEqual(self.call("schedule")[j]["allocation"], 4)
        self.assertEqual(self.call("status")["slots"], 1)

    def test_policy_roundtrip(self):
        # Fixture checks the code path only, never scientific performance.
        self.start(1)
        for i, (strategy, good, rel) in enumerate(
            [("A", True, 1), ("B", False, 1.45), ("B", False, 1.45), ("A", True, 1)]
        ):
            k = self.call("task", **dict(spec(i), strategy=strategy, relevance=rel))
            self.call("schedule")
            self.call("move", id=k, to="RUNNING", native="fixture", receipt="unit")
            self.call(
                "record",
                id=k,
                kind="lemma",
                claim="x=x",
                source=k,
                status="audited" if good else "open",
                proof="reflexivity",
                review="fixture",
            )
            self.call("move", id=k, to="COMPLETED", receipt="unit", result=k)
        r = self.call("finish")
        self.assertEqual(r["decision"], "review", r)
        self.call("approve", id=r["id"], approval="unit", audit="unit")
        self.assertEqual(self.call("get", key="policy"), r["new"])
        self.call("rollback", approval="unit")
        self.assertEqual(self.call("get", key="policy"), r["old"])
