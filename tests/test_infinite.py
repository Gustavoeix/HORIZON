import json
from itertools import product
from pathlib import Path
from unittest import TestCase
from frontier.forge import engine, select56
from horizon.prism.discover import discover
from horizon.prism.semantic import translate
from horizon.atlas import run

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class Infinite(TestCase):
    def test_source_and_replay(self):
        text = json.loads((EXAMPLES/"prism-infinite.json").read_text())["text"]
        p = translate(text)["problem"]
        r = discover(p)
        self.assertEqual(r["replay"]["longest_safe_length"],8)
        c = r["certificate"]
        c["receipt"]["height"] = 7
        self.assertFalse(engine.verify(p,c)["accepted"])
        report = translate("Additional assumptions\n"+text)
        self.assertIsNone(report["problem"])
        self.assertEqual(report["infinite_questions"][0]["problem"],p)
        self.assertIsNone(discover(p,budget=1)["certificate"])

    def test_core(self):
        report = run(json.loads((EXAMPLES/"atlas-infinite.json").read_text()))
        self.assertTrue(report["inclusion_minimal"])
        core = report["forcing_patterns"]
        self.assertEqual(core,["000","0?0?0","1??1??1","1???1???1"])
        for trial in report["trials"]:
            self.assertTrue(engine.verify(trial["problem"],trial["certificate"])["accepted"])
        for word,i in report["necessity_trials"].items():
            trial = report["trials"][i]
            self.assertTrue(set(core)-{word} <= set(trial["problem"]["patterns"]))
            self.assertEqual(trial["status"],"verified")
        def safe(w):
            return not any(w[i]==w[i+d]==w[i+2*d]==str(int(d>2))
                           for d in range(1,5) for i in range(len(w)-2*d))
        self.assertEqual([sum(map(safe,product("01",repeat=n))) for n in (12,13)],[17,0])

    def test_period_boundary(self):
        p = dict(kind="infinite_avoidance",colors=2,patterns=["00"])
        c = discover(p)["certificate"]
        self.assertTrue(engine.verify(p,c)["accepted"])
        c["receipt"]["period"] = "010"
        self.assertFalse(engine.verify(p,c)["accepted"])

    def test_assist(self):
        gaps = ["large","small"]
        frontier = dict(kind="reasoning_bottleneck",hypotheses=[],gaps=gaps,goal="T",
                        rules=[dict(id=g,premises=[g],conclusion="T") for g in gaps])
        bindings = {g:dict(kind="infinite_avoidance",colors=2,patterns=[pattern])
                    for g,pattern in zip(gaps,["0????0","00"])}
        q = dict(frontier=frontier,bindings=bindings,candidates=[dict(id=g,gap=g) for g in gaps])
        r = select56.run(q)
        self.assertEqual(r["history"][0]["gap"],"small")
        self.assertTrue(select56.replay(q,r["certificate"])["accepted"])
