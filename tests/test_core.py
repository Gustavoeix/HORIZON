import json
import tempfile
import unittest
from pathlib import Path

from nous.core import Memory, cycle, digest, library, probabilities, search
from nous.evaluation import audit, benchmark, evolve, rollback
from nous.harness import invoke
from nous.logic import decompose, evaluate, extract, moves, term, verify
from nous.mathesis import select
from nous.poiesis import concepts

P = dict(domain="sum", lhs=[["e", "x"], "e"], rhs="x", family="unit")
Q = dict(P, domain="words", lhs=[["e", ["a", "b"]], "e"], rhs=["a", "b"])
U = dict(domain="union", lhs=[["x", "x"], "x"], rhs="x", family="duplicate")
CMD = "NOUS LEARN — 1 PAPERS"


class Tests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name)
        self.mem = Memory(self.path / "test.db")
        self.addCleanup(self.mem.db.close)

    def call(self, c, d=None):
        return invoke(c, d, self.path)

    def test_dag(self):
        r = search(P)
        self.assertEqual(r["graph"]["nodes"][1]["parent"], 0)
        self.assertEqual(r["graph"]["hypotheses"], ["left", "right"])

    def test_forgery(self):
        with self.assertRaises(ValueError):
            decompose(P, [[["idem", []]], []])
        with self.assertRaises(ValueError):
            decompose(P, [[], []])

    def test_domain(self):
        op = next(extract(U, search(U)["certificate"]))
        self.assertFalse(
            any(
                k == "macro"
                for k, v, t in moves(term(U["lhs"]), "sum", library({"macro": op}))
            )
        )

    def test_exact_counterexamples(self):
        for d in ["sum", "words", "product", "union", "max"]:
            p = dict(domain=d, lhs=["x", "y"], rhs="y")
            c = search(p)["witness"]
            self.assertNotEqual(evaluate(term(p["lhs"]), d, c), evaluate("y", d, c))

    def test_reverse(self):
        p = dict(P, lhs="x", rhs=["e", "x"])
        self.assertEqual(search(p, reverse=False)["status"], "open")
        self.assertTrue(verify(p, search(p)["certificate"]))

    def test_budget(self):
        self.assertEqual(search(P, budget=0)["status"], "open")

    def test_policy(self):
        cycle(self.mem, P)
        w = self.mem.get("theta")
        self.assertTrue(any(w.values()))
        self.assertAlmostEqual(
            sum(probabilities(w, ["bias"], ["left", "swap"]).values()), 1
        )
        self.assertTrue(self.mem.counts()["rollout"])
        cycle(self.mem, U)
        self.assertNotEqual(w, self.mem.get("theta"))

    def test_evolution(self):
        cycle(self.mem, P)
        self.assertTrue(evolve(self.mem, [Q])["accepted"])
        r = search(Q, self.mem.get("ops"))
        self.assertTrue(verify(Q, r["certificate"]))
        self.assertLess(r["expanded"], search(Q)["expanded"])
        self.assertFalse(audit(self.mem, [Q], 50)["regression"])
        rollback(self.mem)
        self.assertEqual(self.mem.get("ops"), {})

    def test_no_gain(self):
        cycle(self.mem, P)
        self.assertFalse(evolve(self.mem, [U])["accepted"])

    def test_gap(self):
        cycle(self.mem, P, budget=0)
        self.assertTrue(evolve(self.mem, [Q])["accepted"])

    def test_resume(self):
        self.call("NOUS INIT")
        r = self.call("NOUS RESEARCH", dict(problem=P, synthetic=True))
        info = self.call("NOUS KNOWLEDGE STATUS")
        self.assertGreater(info["theta"], 0)
        self.assertEqual(
            self.call("NOUS PERSISTENCE RESUME")["last"]["result"]["status"],
            r["status"],
        )
        self.assertEqual(
            info["fingerprint"], self.call("NOUS DIAGNOSTICS")["fingerprint"]
        )

    def test_tokens(self):
        self.assertIsNone(self.call("NOUS DIAGNOSTICS")["tokens"])
        self.call("NOUS RESEARCH", dict(problem=P, tokens=31))
        self.assertEqual(self.call("NOUS DIAGNOSTICS")["tokens"], 31)

    def test_concept(self):
        self.assertIn("definition", concepts(dict(P, lhs=[["a", "b"], ["a", "b"]])))

    def test_isolation(self):
        cycle(self.mem, P)
        with self.assertRaises(ValueError):
            benchmark(self.mem, [dict(P, family="other")])
        with self.assertRaises(ValueError):
            benchmark(self.mem, [dict(U, family="unit")])
        before = self.mem.get("theta")
        b = benchmark(self.mem, [U])
        self.assertEqual(b["proof_rate"]["D"], 1)
        self.assertNotIn("A", b["proof_rate"])
        self.assertEqual(self.mem.get("theta"), before)

    def test_import(self):
        b = benchmark(
            self.mem,
            [P],
            {
                "A": {digest(P): search(P)},
                "B": {digest(P): dict(status="proved", certificate=[[], []])},
            },
        )
        self.assertEqual(b["proof_rate"]["A"], 1)
        self.assertEqual(b["proof_rate"]["B"], 0)

    def test_authorization(self):
        for c in [
            CMD,
            "NOUS LEARN — FULL CORPUS",
            "NOUS LEARN — 50 PAPERS",
            "NOUS LEARNING RESUME",
        ]:
            with self.assertRaises(PermissionError):
                self.call(c)
        self.assertEqual(self.call("NOUS LEARNING STATUS")["status"], "idle")

    def test_diversity(self):
        self.assertEqual(
            [p["id"] for p in select([dict(id=i, area=i // 2) for i in range(4)], 2)],
            [0, 2],
        )

    def test_fixture(self):
        (self.path / "fixture.tex").write_text("synthetic equality")
        d = dict(
            root=str(self.path),
            papers=[dict(id="t", area="a", files=["fixture.tex"])],
            authorization=CMD,
        )
        chunk = self.call(CMD, d)["chunks"]["fixture.tex"][0]
        self.assertEqual(self.call("NOUS LEARNING PAUSE")["status"], "paused")
        c = "NOUS LEARNING RESUME"
        annotation = dict(source=chunk, problem=P, certificate=search(P)["certificate"])
        with self.assertRaises(ValueError):
            self.call(
                c,
                dict(
                    authorization=c,
                    annotations={
                        "t": dict(
                            proofs=[annotation, dict(annotation, certificate=[[], []])]
                        )
                    },
                ),
            )
        self.assertEqual(self.call("NOUS DIAGNOSTICS")["theta"], 0)
        out = self.call(
            c, dict(authorization=c, annotations={"t": dict(proofs=[annotation])})
        )
        self.assertEqual(out["status"], "complete")
        self.call(CMD, d)
        self.assertEqual(self.call("NOUS DIAGNOSTICS")["events"]["training"], 1)

    def test_agents(self):
        with self.assertRaises(PermissionError):
            self.call("NOUS INIT", dict(agents=2))
        self.assertEqual(self.call("NOUS INIT")["limit"], 0)

    def test_finite(self):
        p = dict(
            states={
                "a": {"x": 0, "y": 0},
                "b": {"x": 1, "y": 1},
                "c": {"x": 0, "y": 1},
                "d": {"x": 2, "y": 1},
            },
            edges=[["a", "b"], ["b", "a"], ["c", "d"]],
            initial=["a"],
            safe=["a", "b", "c"],
        )
        out = self.call("NOUS RESEARCH", dict(finite=p))
        self.assertEqual(out["status"], "proved")
        self.assertNotIn("c", out["invariant"])
        p["edges"].append(["b", "c"])
        self.assertEqual(
            self.call("NOUS RESEARCH", dict(finite=p))["counterexample"],
            ["a", "b", "c", "d"],
        )

    def test_reservation(self):
        out = self.call(
            "NOUS INIT",
            dict(
                agents=1,
                authorized_agents=1,
                host_slots=1,
                native_tool="test_fixture",
                depth_one=True,
                target={"statement": "test"},
            ),
        )
        self.assertEqual(out["limit"], 1)
        job = dict(
            role="POIESIS",
            goal="lemma",
            strategy="induction",
            success="proof",
            stop="gap",
            domain="finite",
            tools=[],
            cost=1,
        )
        key = self.call("NOUS RESEARCH", dict(mission="task", payload=job))
        result = self.call("NOUS RESEARCH", dict(mission="schedule"))
        self.assertIn(key, result)

    def test_no_agent_escalation(self):
        with self.assertRaises(ValueError):
            self.call("NOUS INIT", dict(agents=7, authorized_agents=7))

    def test_review(self):
        from nous.studies import report

        task = dict(id="p", family="g", level="advanced", statement="goal")
        review = dict(
            evidence="checked",
            proof=digest("proof"),
            verdict="valid",
            useful_lemmas=["L"],
            invariants=[],
            new_strategies=[],
            transfers=[],
        )
        entry = dict(
            problem=digest(task),
            proof="proof",
            reviews=[dict(review, reviewer="one"), dict(review, reviewer="two")],
        )
        out = report([task], {"p": {"B": entry}}, [])
        self.assertEqual(out["rows"][1]["useful_lemmas"], ["L"])
        with self.assertRaises(ValueError):
            report([task], {}, ["g"])

    def test_paired(self):
        from nous.studies import paired

        b = benchmark(self.mem, [P])
        self.assertFalse(paired(b, b)["gained"])

    def test_curriculum(self):
        d = json.loads(
            (Path(__file__).parents[1] / "examples/curriculum.json").read_text()
        )
        self.call("NOUS RESEARCH", d)
        self.assertEqual(self.call("NOUS DIAGNOSTICS")["events"]["policy_guard"], 2)
        self.assertTrue(self.call("NOUS OPERATORS")["active"])

    def test_alternative_witness(self):
        from nous.kernel import check_witness

        p = dict(domain="sum", lhs="x", rhs="e")
        self.assertTrue(check_witness(p, {"x": 7}))
        self.assertFalse(check_witness(p, {"x": 0, "e": 1}))

    def test_corrupt_operator(self):
        cycle(self.mem, P)
        pool = self.mem.get("pool")
        next(iter(pool.values()))["result"] = "e"
        self.mem.put("pool", pool)
        with self.assertRaises(ValueError):
            evolve(self.mem, [Q])
        self.assertFalse(self.mem.get("ops"))

    def test_reuse_witness(self):
        cycle(self.mem, dict(domain="sum", lhs=["a", "b"], rhs="a"))
        r = cycle(self.mem, dict(domain="sum", lhs=["x", "y"], rhs="x"))
        self.assertTrue(r["reused"])
        self.assertEqual(
            cycle(self.mem, dict(domain="sum", lhs=["x", "y"], rhs=["y", "x"]))[
                "status"
            ],
            "proved",
        )

    def test_meta(self):
        for i in range(3):
            cycle(self.mem, P)
        self.assertEqual({r["arm"] for r in self.mem.history("meta")}, {0, 1, 2})
