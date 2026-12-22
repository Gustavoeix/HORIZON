"""Replay the checked-in controls without launching theorem search or ATLAS."""
import json
from pathlib import Path

from benchmarks.folding import cube
from benchmarks.relational import ramsey
from frontier.forge import engine

ROOT = Path(__file__).resolve().parents[1]
FILE = Path(__file__).with_name("research_receipts.json")


def controls():
    local = json.loads((ROOT/"examples/prism-erdos60.json").read_text())["prism"]
    return {
        "erdos60_local": (local,"proof"),
        "erdos60_weakened": (local | {"axioms":local["axioms"][2:]},"proof"),
        "erdos60_without_collision_rule": (local | {"axioms":local["axioms"][:2]},"refutation"),
        "ramsey_34_lower": (ramsey(3,4,8),"refutation"),
        "ramsey_34_upper": (ramsey(3,4,9),"proof"),
        "cube4_density": (cube(4),"proof"),
    }


def replay():
    certificates = json.loads(FILE.read_text())
    for name,(problem,expected) in controls().items():
        result = engine.verify(problem,certificates[name])
        if result.get("accepted") is not True or result.get("polarity")!=expected:
            raise AssertionError((name,result))
        print(name,expected,result["work"])


if __name__ == "__main__":
    replay()
