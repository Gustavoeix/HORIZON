"""Matched candidate caps; same contracts, work caps, verifiers and estimates."""
from pathlib import Path
import json

from frontier.harness import invoke
from frontier.forge.ir import digest

ROOT = Path(__file__).resolve().parents[1]


def main():
    packet = json.loads((ROOT/"examples/forge56-adaptive-assist.json").read_text())
    spec = {k:v for k,v in packet["forge"].items() if k not in ("kind","candidate_limit")}
    out=[]
    for limit in (2,4):
        for policy in ("adaptive","declared"):
            received=invoke("FORGE ACCELERATE ASSIST",spec | {"policy":policy,
                           "budget":packet["budget"],"candidate_limit":limit})
            if received["goal_reached"]:
                native = packet["forge"] | {"policy":policy,"candidate_limit":limit}
                wrapped={"kind":"forge_extensible_discovery/1",
                         "problem":digest(native),
                         "receipt":received["certificate"]}
                assert invoke("VERIFY", {"forge":native,"certificate":wrapped})["accepted"]
            out.append({"cap":limit,"policy":policy,"status":received["status"],"work":received["work"],
                        "dispatches":received["accounting"]["selection_dispatches"],
                        "history":[[x["id"],x["outcome"]] for x in received["history"]]})
    print(json.dumps({"scope":"feature-aware demonstration, not a host benchmark or a proof of optimal scheduling",
                      "rows":out,"host_tokens":None},indent=2))


if __name__ == "__main__":
    main()
