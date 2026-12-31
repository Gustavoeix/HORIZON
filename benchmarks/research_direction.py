"""Compare JSON traffic for identical decisions, including final evidence export."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from horizon.harness import invoke

ROOT = Path(__file__).resolve().parents[1]


def rounds():
    # The two universal sign tests concern the change in x+y for *one* move.
    def route(name, idea, change, bridge):
        return dict(action="approach", gap="policy", id=name, idea=idea, bridge=bridge,
                    discriminator="Does this move decrease x+y by at least one?",
                    test=dict(kind="global_polynomial_sign", domain="N", coefficients=[-change-1]))
    yield []
    yield [route("growth", "Try total mass on the move adding one y.", 1,
                 "A decreasing mass for each enabled move would give a finite strategy.")]
    yield [route("pair", "Try removing pairs greedily.", -2,
                 "A decrease away from the axes still needs an argument on both axes.")]
    # Label whether the one-step pair deletion is enabled. This panel tests
    # the local idea only, and is deliberately insufficient for the theorem.
    yield [dict(action="contrast", gap="policy", cases=["(2,0)", "(1,1)", "(0,2)", "(2,2)"],
                outcomes=[0, 1, 0, 1], observables={"sum": [2, 2, 2, 4]})]
    yield [dict(action="contrast", gap="policy", observables={"nonzero_coordinates": [1, 2, 1, 2]})]
    yield [dict(action="formalize", goal=json.loads((ROOT / "examples/prism-reachability.json").read_text())["prism"],
                interpretation="Use upward guards and translations. Seek words acting on units that lift to all residuals.",
                unverified_assumptions=[])]


def run():
    original = json.loads((ROOT / "examples/research-direction.json").read_text())
    spec = original["spec"]
    key = dict(engine="inquiry", mission=original["mission"])
    logs = {}
    traces = {}
    checkpoints = {}
    with TemporaryDirectory() as root:
        for mode in ("portable", "compact"):
            log = logs[mode] = []
            trace = traces[mode] = []
            cp = None

            def call(command, request):
                out = invoke(command, request, root)
                log.append([dict(command=command, data=request), out])
                return out

            for i, queue in enumerate(rounds()):
                if mode == "portable":
                    r = call("RESEARCH", dict(spec=spec, proposals=queue, checkpoint=cp))
                    cp = r["checkpoint"]
                else:
                    r = call("RESUME", dict(key, proposals=queue)) if i else call("RESEARCH", original)
                assert r["status"] != "rejected", r
                trace.append({k: r[k] for k in ("work", "steps", "direction", "typed_goal_status")})
            if mode == "compact":
                cp = call("STATUS", dict(key, detail="full"))["checkpoint"]
            checkpoints[mode] = cp
            checked = call("PRISM INQUIRY VERIFY", dict(spec=spec, checkpoint=cp))
            assert checked["accepted"] and checked["feedback"]["typed_goal_status"] == "proof"
            assert checked["feedback"]["text_status"] == "open"
    assert traces["portable"] == traces["compact"]
    assert checkpoints["portable"] == checkpoints["compact"]
    return logs, traces["portable"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--packets", action="store_true", help="emit canonical message strings for offline token counting")
    args = parser.parse_args()
    logs, trace = run()
    messages = {mode: [json.dumps(msg, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
                       for pair in log for msg in pair] for mode, log in logs.items()}
    if args.packets:
        print(json.dumps(messages))
    else:
        print(json.dumps(dict(stages=[s["direction"]["stage"] for s in trace],
                              work=sum(s["work"] for s in trace),
                              bytes={k: sum(len(s.encode()) for s in v) for k,v in messages.items()},
                              provider_tokens=None, same_checkpoint=True), indent=2))


if __name__ == "__main__":
    main()
