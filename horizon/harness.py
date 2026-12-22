"""HORIZON command interface over the compatible native worker."""
import json
import sys
from frontier.harness import invoke as native

COMPONENTS = ["PRISM", "ATLAS", "VECTOR", "LENS", "AXIOM", "PULSE", "APEX"]


def invoke(command, data=None, root=".frontier"):
    cmd = command.upper().strip().removeprefix("HORIZON ")
    request = dict(data or {})
    if cmd in ("ATLAS RUN", "PRISM ATLAS RUN", "ATLAS PLAN"):
        from .atlas import dispatch
        if cmd == "ATLAS PLAN":
            request["attempts"] = 0
        return dispatch(request, root)
    if cmd == "ATLAS SHOW":
        from .atlas import show
        return show(request, root)
    if cmd == "ATLAS LITERATURE":
        from .lens import search
        return search(request)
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
    cmd = cmd.replace("FORGE ATLAS ", "FORGE LIBRARY ")
    out = native(cmd, request, root)
    if cmd == "CHECK":
        out["horizon"] = out.pop("frontier")
        out["prism"] = out.pop("forge")
        out["components"] = COMPONENTS
    if isinstance(out, dict) and out.get("engine") in ("FORGE 1.1", "forge"):
        out["engine"] = "PRISM 1.1" if out["engine"] == "FORGE 1.1" else "prism"
    if cmd == "FORGE CAPABILITIES":
        out["atlas"] = ["ATLAS PLAN", "ATLAS LITERATURE", "ATLAS RUN", "ATLAS SHOW"]
        for block in ("exploration", "inquiry", "accelerator"):
            for key, value in out[block].items():
                if isinstance(value, str):
                    out[block][key] = value.replace("FORGE ACCELERATE", "APEX").replace("FORGE ", "PRISM ")
    return out


if __name__ == "__main__":
    raw = sys.argv[2] if len(sys.argv) > 2 else "{}"
    print(json.dumps(invoke(sys.argv[1], json.load(sys.stdin) if raw == "-" else json.loads(raw)),
                     ensure_ascii=False))
