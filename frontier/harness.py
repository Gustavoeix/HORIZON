"""Native FRONTIER 5.1 entry point. Historical workflows are an explicit fallback."""
import json
import sys


def invoke(command, data=None, root=".frontier"):
    cmd = command.upper().removeprefix("FRONTIER ").removeprefix("NOUS ")
    d = dict(data or {})
    if cmd == "CHECK":
        from .praxis import ROOT, capabilities, integrity
        expected = json.loads((ROOT / "manifest.json").read_text())
        if integrity() != expected:
            raise ValueError("source digest mismatch")
        return dict(
            frontier="5.1.0-rc.1",
            forge="1.1", logos="2.0", episteme="1.0",
            default_agents=0, historical_corpus="archive_only", model_training="off",
            backends=capabilities(),
            sources=len(expected),
        )
    if cmd == "FORGE EVIDENCE DELTA":
        from .synergia import forge_delta
        return forge_delta(d, root)
    from .forge_runtime import handles, dispatch
    if handles(cmd, d):
        return dispatch(cmd, d, root)
    from .legacy_harness import legacy_invoke
    return legacy_invoke(cmd, d, root)


if __name__ == "__main__":
    raw = sys.argv[2] if len(sys.argv) > 2 else "{}"
    print(json.dumps(invoke(sys.argv[1], json.load(sys.stdin) if raw == "-" else json.loads(raw)),
                     ensure_ascii=False))
