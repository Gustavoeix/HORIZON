"""HORIZON command interface over the compatible native worker."""
import json
import sys
from frontier.harness import invoke as native

COMPONENTS = ["PRISM", "ATLAS", "VECTOR", "LENS", "AXIOM", "PULSE", "APEX"]


def invoke(command, data=None, root=".frontier"):
    cmd = command.upper().strip().removeprefix("HORIZON ")
    request = dict(data or {})
    if cmd in ("PENTASYNTHESIS", "PENTASYNTHESIS CHECK", "PENTASYNTHESIS VERIFY") or (
        cmd in ("RESEARCH", "VERIFY") and request.get("engine") == "pentasynthesis"
    ):
        from .pentasynthesis_bridge import dispatch
        return dispatch(cmd, request)
    if cmd == "ATLAS ACTIVATE" or cmd.startswith("ATLAS ACTIVATE "):
        action = cmd[len("ATLAS ACTIVATE"):].strip() or "RUN"
        if not request and action == "RUN":
            return {"activation":"single request", "state":"awaiting input",
                    "usage":"HORIZON ATLAS ACTIVATE with a JSON conjecture packet",
                    "persistent":False}
        if action in ("PLAN", "RUN"):
            from .atlas import dispatch
            if action == "PLAN":
                request["attempts"] = 0
                return dispatch(request, root)
            bibliography = request.pop("bibliography",None)
            report = dispatch(request, root)
            if bibliography is not None:
                from .lens import on_obstacle
                report["bibliography"] = on_obstacle(report,bibliography)
            return report
        if action == "READ":
            from .atlas import dispatch
            from .lens import arxiv
            papers, log = arxiv(request.pop("arxiv", None))
            request["papers"] = request.get("papers", []) + papers
            report = dispatch(request, root)
            report["retrieval"] = log
            return report
        if action == "SHOW":
            from .atlas import show
            return show(request, root)
        if action == "LITERATURE":
            from .lens import search, follow
            if {"seeds","depth","focus","max_lookups"} & request.keys():
                return follow(request)
            return search(request)
        if action in ("STATUS", "ROLLBACK"):
            return native("FORGE LIBRARY " + action, request, root)
        raise ValueError("unknown ATLAS action")
    if "ATLAS" in cmd.split():
        raise PermissionError("ATLAS is off. Use HORIZON ATLAS ACTIVATE for one request.")
    if ((cmd == "RESEARCH" and ("spec" in request or request.get("engine") == "inquiry"))
            or (cmd in ("STATUS", "RESUME") and request.get("engine") == "inquiry")):
        from .investigation import dispatch
        return dispatch(cmd, request, root)
    if cmd == "SCOUT":
        from frontier.forge_runtime import _bounded, _call
        _bounded(request)
        return _call("scout", request, 30)
    if cmd in ("PRISM TRANSLATE","PRISM DISCOVER"):
        from frontier.forge_runtime import _bounded, _call
        _bounded(request)
        return _call("semantic" if cmd=="PRISM TRANSLATE" else "concept_discovery",request,30)
    if cmd == "PRISM THEORY":
        if set(request) - {"target","budget","limit"}:
            raise ValueError("Use ATLAS ACTIVATE for literature inputs")
        from frontier.forge_runtime import _bounded, _call
        _bounded(request)
        return _call("relational_theory", request, 30)
    if "prism" in request:
        if "forge" in request:
            raise ValueError("provide one problem")
        request["forge"] = request.pop("prism")
    if request.get("engine") == "prism":
        request["engine"] = "forge"
    cmd = cmd.removeprefix("PRISM ") if cmd.startswith("PRISM APEX") else cmd
    if cmd.split(" ")[0] == "APEX":
        cmd = "FORGE ACCELERATE" + cmd[4:]
    elif cmd.startswith("PRISM "):
        cmd = "FORGE " + cmd[6:]
    out = native(cmd, request, root)
    if cmd == "CHECK":
        out["horizon"] = out.pop("frontier")
        out["prism"] = out.pop("forge")
        out["components"] = COMPONENTS
    if isinstance(out, dict) and out.get("engine") in ("FORGE 1.1", "forge"):
        out["engine"] = "PRISM 1.1" if out["engine"] == "FORGE 1.1" else "prism"
    if cmd == "FORGE CAPABILITIES":
        out["inquiry"].update(directed="RESEARCH with spec", mission_engine="inquiry",
                              independent_brief=True, empirical_contrast=True,
                              correspondence="additive_density and schematic analogies",
                              metasynthesis="facts, universal rules and a goal with witness holes")
        out["pentasynthesis"] = {
            "optional": True, "engine": "pentasynthesis", "check": "PENTASYNTHESIS CHECK",
            "commands": ["RESEARCH", "VERIFY"], "scope": "finite tasks, binary recurrences and polynomial induction",
        }
        out["discovery"] = ["PRISM TRANSLATE","PRISM DISCOVER"]
        from frontier.forge.laboratory import KINDS
        out["scout"] = {"command":"SCOUT","typed_targets":sorted(KINDS)}
        out["theory"] = {"command":"PRISM THEORY","kind":"relational_consequence"}
        out["atlas"] = {"default":"off","once":"ATLAS ACTIVATE","actions":["PLAN","RUN","LITERATURE","READ","SHOW","STATUS","ROLLBACK"]}
        for block in ("exploration", "inquiry", "accelerator"):
            for key, value in out[block].items():
                if isinstance(value, str):
                    out[block][key] = value.replace("FORGE ACCELERATE", "APEX").replace("FORGE ", "PRISM ")
    return out


if __name__ == "__main__":
    raw = sys.argv[2] if len(sys.argv) > 2 else "{}"
    print(json.dumps(invoke(sys.argv[1], json.load(sys.stdin) if raw == "-" else json.loads(raw)),
                     ensure_ascii=False))
