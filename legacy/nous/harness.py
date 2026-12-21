"""Native host command adapter. No server or model client."""

import json
import re
import sys
from pathlib import Path

from base.bootstrap import check
from base.harness import engines, runtime

from .core import Memory, cycle, digest
from .release import integrity
from .evaluation import audit, benchmark, evolve, rollback
from .logic import DOMAINS, moves, nodes, term
from .mathesis import advance, status
from .poiesis import concepts, induction, validate_finite


def dispatch(mem, command, data, mission):
    d = data
    if command == "NOUS CHECK":
        check(engines.ROOT)
        return dict(
            version="1.0.0",
            release=integrity(),
            base=dict(
                version=(engines.ROOT / "VERSION").read_text().strip(),
                files=engines.verify(),
            ),
            sqlite=mem.db.execute("pragma integrity_check").fetchone()[0],
        )
    if command == "NOUS INIT":
        if d.get("agents", 0) and d.get("authorized_agents") != d["agents"]:
            raise PermissionError("explicit count")
        from .checkpoint import restore

        if d.get("checkpoint", True):
            restore(mem, d.get("papers", 756))
        return runtime.execute(mission, "main", "init", d)
    if command == "NOUS PERSISTENCE RESUME":
        out = dict(last=mem.get("last"), learning=status(mem))
        if Path(mission).exists():
            out["mission"] = runtime.execute(mission, "main", "resume")
        return out
    if command == "NOUS DISCOVER" or (
        command == "NOUS RESEARCH" and ("goal" in d or "discover" in d)
    ):
        from .discovery import discover

        request = d.get("discover", d)
        result = discover(mem, request)
        if "tokens" in d:
            if type(d["tokens"]) != int or d["tokens"] < 0:
                raise ValueError("tokens")
            mem.record("tokens", d["tokens"])
        mem.put("last", dict(problem=request, result=result))
        mem.record(
            "discovery",
            dict(id=result["id"], status=result["status"], cached=result["cache_hit"]),
        )
        return result
    if command == "NOUS RESEARCH":
        if "grounding" in d:
            from .grounding import dispatch as ground

            return ground(d["grounding"])
        if "deep_semantic" in d:
            from .deep import plan

            return plan(d["deep_semantic"])
        if "experimental_semantic" in d:
            from .semantic import dispatch_experimental

            return dispatch_experimental(d["experimental_semantic"])
        if "structural" in d:
            from .structural import plan

            request = d["structural"]
            model = mem.get("phase2_model")
            if not model:
                raise ValueError("structural checkpoint required")
            if len(request["context"]) < 2 or request["language"] not in model[1]:
                raise ValueError("provide two actions and a known language")
            return {"suggestions": plan(model, request["language"], request["context"])}
        if "mission" in d:
            from .synergia import coordinate

            return coordinate(mission, d["mission"], d.get("payload", {}))
        if "statement" in d:
            return runtime.execute(mission, "main", "target", d)
        if "horn" in d:
            from .horn import solve

            p = d["horn"]
            r = solve(mem, p, d.get("budget", 100), d.get("synthetic") is True)
        elif "finite" in d:
            p = d["finite"]
            r = induction(**p)
            if not validate_finite(p, r):
                raise ArithmeticError("invalid finite certificate")
        elif "curriculum" in d:
            if d.get("synthetic") is not True:
                raise PermissionError("synthetic curriculum only")
            suite = sorted(
                d["curriculum"],
                key=lambda p: sum(len(list(nodes(term(p[k])))) for k in ("lhs", "rhs")),
            )
            r = []
            for i, p in enumerate(suite):
                before = mem.get("theta", {})
                r.append(cycle(mem, p, d.get("budget", 100), i))
                if d.get("validation"):
                    from .evaluation import guard_policy

                    guard_policy(mem, before, d["validation"], d.get("budget", 100))
                    if mem.get("pool"):
                        evolve(mem, d["validation"], d.get("budget", 100))
            p = suite
        else:
            p = d["problem"]
            budget = d.get(
                "budget",
                max(32, 8 * sum(len(list(nodes(term(p[k])))) for k in ("lhs", "rhs"))),
            )
            r = cycle(
                mem,
                p,
                budget,
                d.get("seed", 0),
                d.get("synthetic") is True,
                d.get("certificate"),
            )
            r["concepts"] = concepts(p)
        if "tokens" in d:
            if type(d["tokens"]) != int or d["tokens"] < 0:
                raise ValueError("tokens")
            mem.record("tokens", d["tokens"])
        mem.put("last", dict(problem=p, result=r))
        mem.record("research", dict(problem=p, result=r))
        return r
    if command == "NOUS LEARNING STATUS":
        out = status(mem)
        if mem.get("structural_status"):
            out["structural"] = mem.get("structural_status")
        if "chunk" in d:
            if d.get("authorization") != command or d["chunk"] not in {
                h for hs in out["chunks"].values() for h in hs
            }:
                raise PermissionError("review scope")
            out["text"] = mem.get("chunk:" + d["chunk"])
        return out
    if command == "NOUS LEARNING PAUSE":
        job = mem.get("job")
        if not job or job["status"] == "complete":
            raise ValueError("no active job")
        job["status"] = "paused"
        mem.put("job", job)
        return status(mem)
    match = re.fullmatch(r"NOUS LEARN (?:— |- )?(?:(\d+) PAPERS|FULL CORPUS)", command)
    if match or command == "NOUS LEARNING RESUME":
        return advance(mem, command, d, int(match[1]) if match and match[1] else None)
    if command == "NOUS OPERATORS":
        from .discovery import artifact
        from .ground_rules import rules

        return dict(
            contracts=sorted(rules),
            induced=sorted(artifact("release/contracts.json.gz")["schemas"]),
            relational=sorted(artifact("semantic/experimental.json.gz")["catalog"]),
            mechanisms=sorted(artifact("deep/model.json.gz")["catalog"]),
            domains=DOMAINS,
            active=mem.get("ops", {}),
            candidates=mem.get("pool", {}),
        )
    if command in ("NOUS KNOWLEDGE STATUS", "NOUS DIAGNOSTICS"):
        tokens = mem.history("tokens", -1)
        return dict(
            version="1.0.0",
            discovery_policy=digest(mem.get("discovery_policy", {})),
            events=mem.counts(),
            theta=len(mem.get("theta", {})),
            fingerprint=digest(mem.get("theta", {})),
            versions=len(mem.get("versions", [])),
            tokens=sum(tokens) if tokens else None,
            cache=moves.cache_info()._asdict(),
            learning=status(mem),
        )
    if command == "NOUS EVOLVE":
        if d.get("policy") == "discovery":
            from .exelixis import evolve_policy

            return evolve_policy(mem, d.get("rollback", False))
        if d.get("rollback"):
            return dict(event=rollback(mem))
        return (audit if d.get("audit") else evolve)(
            mem, d["suite"], d.get("budget", 100)
        )
    if command == "NOUS BENCHMARK":
        from .studies import paired, report

        if "tasks" in d:
            families = set(d["training_families"])
            for kind in ["training", "horn_training"]:
                families.update(x["problem"]["family"] for x in mem.history(kind, -1))
            for kind in ("evolution", "policy_guard"):
                for event in mem.history(kind, -1):
                    families.update(p["family"] for p in event["suite"])
            r = report(d["tasks"], d["results"], families)
        else:
            r = benchmark(mem, d["cases"], d.get("external"), d.get("budget", 200))
            if "before" in d:
                r["change"] = paired(d["before"], r)
        mem.record("benchmark", r)
        return r
    raise ValueError(command)


def invoke(command, data=None, root=".nous"):
    folder = Path(root)
    folder.mkdir(parents=True, exist_ok=True)
    mem = Memory(folder / "memory.sqlite")
    try:
        with mem.db:
            mem.db.execute("begin immediate")
            return dispatch(mem, command, data or {}, str(folder / "mission.sqlite"))
    finally:
        mem.db.close()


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
