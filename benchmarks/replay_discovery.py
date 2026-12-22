"""Recheck archived discovery certificates independently of search and network."""
import json
from pathlib import Path
from horizon.harness import invoke

ROOT = Path(__file__).resolve().parents[1]
FILE = Path(__file__).with_name("discovery_receipts.json")


def example(name):
    return json.loads((ROOT/"examples"/("prism-"+name+".json")).read_text())


def replay():
    data = json.loads(FILE.read_text())
    finite = example("hidden")["target"]
    source = invoke("PRISM TRANSLATE",example("text"))
    family = dict(kind="selector_family",operation="mix",program=data["finite"]["receipt"]["selector"])
    for label,problem in [("finite",finite),("family",family),("cuts",source["problem"])]:
        verdict = invoke("HORIZON VERIFY",dict(prism=problem,certificate=data[label]))
        if not verdict.get("accepted") or verdict.get("polarity")!="proof":
            raise AssertionError((label,verdict))
        print(label,verdict["scope"])


if __name__=="__main__":
    replay()
