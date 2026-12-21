"""Native Codex/ChatGPT adapter. No daemon, model API or autonomous delegation."""

import json, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from logos.morphe import key, wire
from .memory import connect
from .praxis import capabilities, worker, integrity, ROOT

MODES = {
    "LIGHT": 32,
    "ADAPTIVE": 128,
    "DISCOVERY": 512,
    "DEEP RESEARCH": 4096,
    "LEARNING": 256,
    "CERTIFICATION": 4096,
}


def compact(result, full):
    if full:
        return result
    out = {k: v for k, v in result.items() if k not in ("attempts", "events")}
    if isinstance(out.get("cursor"), dict):
        out["cursor"] = dict(
            steps=out["cursor"]["steps"], pending=len(out["cursor"]["front"])
        )
    out["actions"] = [a["action"] for a in result.get("attempts", [])]
    for a in result.get("attempts", []):
        for k, v in a["evidence"].items():
            if k in ("cursor", "nodes", "spent", "size", "root"):
                continue
            out[k] = (
                v if len(wire(v)) <= 700 else dict(hash=key(v), detail="FRONTIER SHOW")
            )
    if len(wire(out.get("open", []))) > 700:
        out["open"] = dict(count=len(out["open"]))
    if out.get("status") in ("open", "suspended"):
        out["handoff"] = "review scope, missing hypotheses or budget"
    return out


def invoke(command, data=None, root=".frontier"):
    d = dict(data or {})
    cmd = command.upper().removeprefix("FRONTIER ").removeprefix("NOUS ")
    if cmd == "MIGRATE":
        from .migration import migrate

        return migrate(target=root)
    if cmd == "SEARCH":
        d.setdefault("operators", ["search"])
        cmd = "DISCOVER"
    if cmd == "REASON":
        d.setdefault(
            "operators",
            ["deduce", "reverse", "congruence", "egraph", "search", "finite", "ideal"],
        )
        cmd = "DISCOVER"
    cmd = {
        "LEARN": "LEARNING",
        "ABSTRACT": "ANALOGY",
        "SYNTHESIZE": "DISCOVERY",
        "VERIFY": "CERTIFICATION",
    }.get(cmd, cmd)
    if d.get("mode") == "FORMAL":
        cmd = "FORMAL"
    if d.get("evaluation") and cmd in ("EVOLVE", "PROMOTE"):
        raise PermissionError("held-out data")
    if cmd == "FORMAL":
        from .backends import lean_ground

        return lean_ground(d)
    if cmd == "BACKENDS":
        from .backends import probe

        return {k: probe(k) for k in d.get("names", ["sympy"])}
    if cmd == "CHECK":
        expected = json.loads((ROOT / "manifest.json").read_text())
        if integrity() != expected:
            raise ValueError("source digest mismatch")
        return dict(
            frontier="3.0.0-rc.1",
            logos="1.1",
            backends=capabilities(),
            sources=len(expected),
        )
    if cmd == "BATCH":
        with ThreadPoolExecutor(2) as pool:
            return list(
                pool.map(
                    lambda x: invoke("DISCOVER", x, Path(root) / ("batch-" + key(x))),
                    d["items"],
                )
            )
    if d.get("agents"):
        raise PermissionError("use trusted host bridge")
    if cmd in MODES or cmd == "BYPASS":
        d["mode"] = cmd
        cmd = "DISCOVER"
    if cmd == "DISCOVER" and d.get("mode") == "BYPASS":
        return dict(status="bypass")
    if cmd == "DISCOVER" and not set(d) & {
        "goal",
        "maps",
        "graph",
        "samples",
        "examples",
    }:
        return dict(
            status="bypass" if d.get("host_ready") else "clarify",
            required=["typed goal or discovery data"],
        )
    if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
        raise ValueError("input boundary")
    name = d.pop("mission", "default")
    full = d.pop("full", False)
    if not isinstance(name, str) or not name:
        raise ValueError("mission")
    if Path(root) == Path(".frontier") and not (Path(root) / "logos.sqlite").exists():
        from .migration import migrate

        migrate(target=root)
    with connect(root) as db:
        head = db.get("head:" + name)
        snap = db.load(head) if head else {}
        model = db.load(snap["policy"]) if head else {}
        library = db.load(snap["library"]) if head else []
        if cmd == "CHECKPOINT":
            if not head:
                raise ValueError("empty mission")
            db.set("snapshot:" + d.get("label", head), head)
            return dict(checkpoint=head)
        if cmd in ("INIT", "STATUS"):
            return dict(
                mission=name, checkpoint=head, policy=key(model), programs=len(library)
            )
        if cmd == "ANALOGY" and "abstraction" in d.get("ablate", []):
            return []
        if cmd in ("INDEX", "ANALOGY"):
            from .kosmos import record, retrieve

            return record(db, d) if cmd == "INDEX" else retrieve(db, d)
        if cmd == "QUERY":
            return db.query(d["kind"], d["pattern"])
        if cmd == "SHOW":
            snap = db.load(d.get("checkpoint", head))
            return dict(
                snapshot=snap,
                request=db.load(snap["request"]),
                result=db.load(snap["result"]),
            )
        if cmd == "BRANCH":
            if not head or db.get("head:" + d["name"]):
                raise ValueError("branch conflict")
            db.set("head:" + d["name"], head)
            return dict(checkpoint=head)
        if cmd == "ROLLBACK":
            if not snap.get("parent"):
                raise ValueError("no parent")
            db.set("head:" + name, snap["parent"])
            return dict(checkpoint=snap["parent"], redo=head)
        if cmd == "RESTORE":
            saved = db.load(d["checkpoint"])
            for field in ("request", "result", "policy", "library"):
                db.load(saved[field])
            db.set("head:" + name, d["checkpoint"])
            return dict(checkpoint=d["checkpoint"])
        if cmd == "REPLAY":
            from logos.paideia import replay

            events = []
            h = head
            while h:
                row = db.load(h)
                result = db.load(row["result"])
                if result.get("mode") == "LEARNING":
                    events[:0] = result["events"]
                h = row["parent"]
            return dict(
                events=len(events),
                consistent=key(replay(events))
                == key({k: v for k, v in model.items() if k != "strategies"}),
            )
        if cmd == "EVOLVE":
            from .exelixis import evolve

            return evolve(db, name, snap, model, library, d)
        if cmd == "STRATEGIES":
            return model.get("strategies", {})
        if cmd == "PROMOTE":
            from .exelixis import promote

            return promote(db, name, snap, model, library, d)
        cursor = 0
        if cmd == "RESUME":
            last = db.load(snap["result"])
            cursor = last.get("cursor")
            if not cursor:
                return compact(dict(last, checkpoint=head), full)
            d = db.load(snap["request"]) | {
                k: d[k] for k in ("budget", "seconds") if k in d
            }
        elif cmd != "DISCOVER":
            raise ValueError("command")
        mode = d.get("mode", "ADAPTIVE")
        if mode not in MODES:
            raise ValueError("mode")
        budget = d.get("budget", MODES[mode])
        seconds = d.get("seconds", 10)
        if (
            type(budget) != int
            or not 1 <= budget <= 100000
            or type(seconds) != int
            or not 1 <= seconds <= 120
        ):
            raise ValueError("resources")
        if mode == "LIGHT":
            budget = min(32, budget)
        if mode == "LEARNING" and d.get("evaluation"):
            raise PermissionError("held-out")
        frozen = d.get("unlearned", False) or "learning" in d.get("ablate", [])
        if frozen and mode == "LEARNING":
            raise ValueError("conflicting options")
        policy = {} if frozen else model
        programs = [] if frozen else library
        refresh = d.pop("refresh", False)
        ck = "cache:" + key(
            [d, cursor, policy, programs, integrity(), capabilities(), name]
        )
        if not refresh and mode != "LEARNING" and not cursor:
            old = db.get(ck)
            if old:
                cached = db.load(old["result"])
                if not cached.get("cursor") or old["checkpoint"] == head:
                    return compact(
                        dict(
                            cached,
                            checkpoint=old["checkpoint"],
                            cache_hit=True,
                            tokens_reported=d.get("tokens"),
                        ),
                        full,
                    )
        try:
            out = worker(
                [dict(d, _library=programs), policy, mode, budget, cursor], seconds
            )
        except (TimeoutError, subprocess.TimeoutExpired):
            return dict(status="resource_limit", checkpoint=head)
        if mode == "LEARNING":
            from logos.paideia import learn

            for event in out["events"]:
                if event["status"] != "sample_fit":
                    learn(model, event)
        out.update(cache_hit=False, tokens_reported=d.get("tokens"), mode=mode)
        h = db.commit(name, d, out, model, library)
        if mode != "LEARNING":
            db.set(ck, dict(result=db.put(out), checkpoint=h))
        return compact(dict(out, checkpoint=h), full)


if __name__ == "__main__":
    raw = sys.argv[2] if len(sys.argv) > 2 else "{}"
    print(
        json.dumps(
            invoke(
                sys.argv[1], json.load(sys.stdin) if raw == "-" else json.loads(raw)
            ),
            ensure_ascii=False,
        )
    )
