"""CHRONOS checkpoints for the translation-graph theory."""

from logos.episteme import induce, instantiate, prioritize

from logos.morphe import key
from logos.episteme import plan, train, tree, generalize, walk
from logos.collision_check import scope, verify
from .memory import connect

REF = "episteme/v1"


def empty():
    return dict(programs={}, theta={}, receipts=[], schemas={})


def dispatch(cmd, d, root):
    from logos.methods40 import choice, grid, transfer, action, uniformity

    if d.get("agents"):
        raise PermissionError("use trusted host bridge")
    if d.get("evaluation") and cmd in {"ADMIT THEORY", "RESTORE THEORY"}:
        raise PermissionError("held-out session")
    algorithms = {
        "ACTION": action,
        "U2": uniformity,
        "DRC": choice,
        "GRID": grid,
        "SPECIALIZE THEORY": transfer,
    }
    if cmd in algorithms:
        return algorithms[cmd](d)
    with connect(root) as db:
        lib = db.get(REF, empty())
        if cmd == "LIBRARY":
            return dict(version=db.put(lib), **lib)
        if cmd == "RESTORE THEORY":
            older = db.load(d["version"])
            cur = lib
            while cur != older:
                if not cur.get("parent"):
                    raise ValueError("not an ancestor")
                cur = db.load(cur["parent"])
            db.set(REF, older)
            return dict(restored=db.put(older))
        if cmd == "CHECK THEORY":
            return dict(valid=verify(d["lengths"], d["proof"]))
        if cmd == "ADMIT THEORY":
            run = db.load(d["checkpoint"])
            if (
                run.get("evaluation")
                or db.get("admissible/" + d["checkpoint"]) is not True
            ):
                raise PermissionError("missing private development receipt")
            proof = run["proof"]
            if not verify(run["lengths"], proof):
                raise ValueError("open proof")
            if d["checkpoint"] not in lib["receipts"]:
                lib["parent"] = db.put(lib)
                lib["receipts"].append(d["checkpoint"])
                lib["theta"] = train(run["samples"], lib["theta"])
                for w in proof.values():
                    if not w:
                        continue
                    h = key(w)
                    delta, guards = walk(w)
                    same = [
                        x["word"]
                        for x in lib["programs"].values()
                        if len(x["word"]) == len(w) and x["word"] != w
                    ]
                    if same:
                        schema = generalize(tree(same[0]), tree(w))
                        lib["schemas"][key(schema)] = dict(
                            pattern=schema,
                            parents=[key(same[0]), h],
                            status="candidate",
                        )
                    lib["programs"].setdefault(
                        h,
                        dict(
                            word=w,
                            induced=induce(w, run["events"]),
                            requires_zero=delta,
                            requires_nonzero=sorted(guards),
                            source=d["checkpoint"],
                        ),
                    )
                db.set(REF, lib)
            return dict(version=db.put(lib), programs=len(lib["programs"]))
        lengths = scope(d.get("lengths", [4, 8, 16]))
        mission = "theory/" + key(
            [
                lengths,
                d.get("mission", "default"),
                d.get("reuse", True),
                d.get("guidance", False),
            ]
        )
        if d.get("evaluation"):
            mission = "heldout/" + mission
        previous = db.get(mission)
        if previous:
            run = db.load(previous)
            if run["status"] == "verified":
                return summary(db, run, d)
            lib = db.load(run["library"])
        else:
            run = dict(
                lengths=lengths,
                library=db.put(lib if d.get("reuse", True) else empty()),
                guidance=d.get("guidance", False),
                proof={},
                pending=[[]],
                events=[],
                samples=[],
                status="open",
            )
            if d.get("evaluation"):
                run["evaluation"] = True
            lib = db.load(run["library"])
        words = list(dict.fromkeys(tuple(w) for w in run["proof"].values() if w))
        steps = int(d.get("steps", 64))
        cap = int(d.get("cap", 30000))
        if not 1 <= steps <= 500 or not 1 <= cap <= 200000:
            raise ValueError("budget")
        if (
            previous
            and len(run["pending"]) == 1
            and run["events"]
            and run["events"][-1]["context"] == run["pending"][0]
            and run["events"][-1]["cap"] >= cap
        ):
            return summary(db, run, d)
        run["parent"] = previous
        for _ in range(steps):
            if not run["pending"]:
                break
            rows = run["pending"].pop()
            h = key(rows)
            if h in run["proof"]:
                continue
            w, guards, stats, samples = plan(
                [tuple(r) for r in rows],
                lengths,
                list(
                    dict.fromkeys(
                        prioritize(lib, rows)
                        + words
                        + list(instantiate(lib["schemas"]))
                    )
                ),
                lib["theta"] if run["guidance"] else {},
                cap,
            )
            run["events"].append(dict(context=rows, cap=cap, **stats))
            run["samples"].extend(samples)
            if w is None:
                run["pending"].insert(0, rows)
                break
            run["proof"][h] = w
            if w and tuple(w) not in words:
                words.append(tuple(w))
            run["pending"].extend(sorted(rows + [list(v)]) for v in guards)
        if not run["pending"]:
            if not verify(lengths, run["proof"]):
                raise ArithmeticError("certificate rejected")
            run["status"] = "verified"
        if not d.get("evaluation"):
            db.set("admissible/" + db.put(run), True)
        db.set(mission, db.put(run))
        return summary(db, run, d)


def summary(db, run, d):
    out = dict(
        checkpoint=db.put(run),
        status=run["status"],
        nodes=len(run["proof"]),
        pending=len(run["pending"]),
        expanded=sum(e["expanded"] for e in run["events"]),
        scope="three distinct translations of an abelian group",
        lengths=run["lengths"],
    )
    if run["pending"]:
        out.update(
            obligation=run["pending"][-1],
            handoff="resolve collision quotient or increase search budget",
        )
    if d.get("full"):
        out["run"] = run
    return out
