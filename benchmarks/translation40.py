from frontier.harness import invoke
from logos.literature import screen
import json, sys, time, tempfile
from pathlib import Path
from collections import Counter


def investigation(root):
    def call(c, **d):
        return invoke(c, d, root)

    screen_result = screen(
        dict(
            family="power_two_cycles",
            scope=dict(min_degree=3, max_order=None, forbidden_induced_path_order=None),
            conclusion="power_of_two_cycle",
        )
    )
    t = time.perf_counter()
    for _ in range(40):
        x = call("THEORY", mission="eg64", full=True, steps=100)
        if (
            x["status"] == "verified"
            or "guards" not in x["run"]["events"][-1]
            and x["run"]["events"][-1]["expanded"] > 0
        ):
            break
    x["seconds"] = time.perf_counter() - t
    r = x.pop("run")
    print(x)
    x["catalog"] = screen_result["provenance"]
    x["obstructions"] = r["events"]
    if x["status"] == "verified":
        proof = r["proof"]
        params = dict(proof=proof, lengths=r["lengths"])
        x["certificate"] = params
        x["verified"] = call("CHECK THEORY", **params)
        x["admission"] = call("ADMIT THEORY", checkpoint=x["checkpoint"])
        lib = call("LIBRARY")
        x["library"] = lib
        print(
            Counter(map(len, proof.values())),
            len(lib["programs"]),
            len(lib["schemas"]),
            len(r["samples"]),
        )
        transfers = Counter()
        for n in range(3, 31):
            for i in range(1, n):
                for j in range(i + 1, n):
                    witness = call(
                        "SPECIALIZE THEORY", order=n, shifts=[0, i, j], **params
                    )
                    transfers[len(witness["certificate"]["cycle"])] += 1
        x["witnesses"] = dict(transfers)
        print(transfers)
    return x


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        Path(sys.argv[1]).write_text(
            json.dumps(investigation(root), indent=2, sort_keys=True)
        )
