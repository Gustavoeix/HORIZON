from .store import Store, require, dump, sha
from . import hive as h, engines as e, evolve, strategy, outline, discovery
import time
from .research import next_step
from .discovery import attack, handoff, tractability
from .memory import tournament, normalized


def execute(path, b, op, d=None):
    d = d or {}
    a = Store(path)
    try:
        with a.db:
            a.db.execute("BEGIN IMMEDIATE")
            s, events = a.replay(b)
            before = {k: dump(v) for k, v in s.items()}
            if op == "tractability-status":
                require(s.get("target"), "lock mission target first")
                card = tractability.lookup(s, d["card"])
                info = handoff.status(s, {"handoff": card["handoff"]})
                decision = ("stale" if info["state"]=="stale_or_conflicted" else
                            tractability.approval_status(s,info["handoff"],card,d.get("review")))
                return {"card":card,"decision":decision,"closes_mission":False}
            if op in handoff.QUERIES:
                return handoff.execute(s, op, d, events[-1] if events else None)
            if op in attack.QUERIES:
                return attack.execute(s, op, d, events[-1] if events else None)
            if op in ("disc-frontier", "disc-briefs"):
                return discovery.read(s, d, op == "disc-briefs")
            if op == "outline-input":
                return outline.snapshot(s, events, d)
            if op == "checkpoint":
                require(events)
                scope = d.get("scope", "mission")
                require(scope in ("mission", "strategy", "agent", "proof"))
                key = a.put(dict(scope=scope, branch=b, state=s, head=events[-1]))
                a.db.execute(
                    "INSERT OR REPLACE INTO snapshots VALUES(?,?,?,?)",
                    (b, scope, events[-1]["n"], key),
                )
                return key
            if op == "restore":
                require(not events)
                snap = a.get(d["blob"])
                original, history = a.replay(snap["branch"], snap["head"]["n"])
                require(
                    original == snap["state"]
                    and history[-1] == snap["head"]
                    and not h.active(original)
                )
                original.update(status="paused", limit=0, parent=d)
                a.save(b, {}, original, op, [])
                return original["target"]
            if op == "verify":
                for k in a.db.execute("SELECT id FROM blobs"):
                    a.get(k[0])
                for key, v in s.items():
                    if key.startswith("m:") and "blob" in v:
                        a.get(v["blob"])
                return len(events)
            if op == "replay":
                return a.replay(b, d.get("revision"))
            if op == "delta":
                return events[d.get("after", 0) :]
            if op == "branch":
                require(not events)
                s, _ = a.replay(d["from"], d.get("revision"))
                require(s and not h.active(s))
                s.update(limit=0, parent=d, status="paused")
            elif op == "init":
                require(
                    not s
                    and type(d.get("budget", 100)) == int
                    and d.get("budget", 100) >= 0
                )
                n = d.get("agents", 0)
                require(type(n) == int and 0 <= n <= 6)
                cap = d.get("host_slots", 0)
                require(type(cap) == int and cap >= 0)
                s.update(
                    version=6,
                    status="active",
                    target=d.get("target"),
                    authorized=n,
                    limit=(
                        min(n, cap)
                        if d.get("native_tool") and d.get("depth_one") is True
                        else 0
                    ),
                    tools=d.get("tools", []),
                    budget=d.get("budget", 100),
                    spent=0,
                    policy=evolve.BASE.copy(),
                    host=d,
                )
            else:
                require(s and s["version"] == 6, "initialize first")
            out = None
            if op == "tournament":
                return tournament(s, h.jobs(s))
            if op == "status":
                return dict(
                    status=s["status"],
                    limit=s["limit"],
                    authorized=s["authorized"],
                    used=s["spent"],
                    budget=s["budget"],
                    head=events[-1],
                    slots=len(h.active(s)),
                    queue=h.ready(s),
                    states={k: v["state"] for k, v in h.jobs(s).items()},
                )
            elif op == "get":
                return a.get(d["blob"]) if "blob" in d else s[d["key"]]
            elif op == "search":
                return {
                    k: v
                    for k, v in s.items()
                    if k.startswith("m:")
                    and d["query"].casefold() in dump(v).casefold()
                }
            elif op in ("pause", "stop", "finish"):
                require(
                    s["status"] in ("active", "paused") and not h.active(s),
                    "drain host slots first",
                )
                s["status"] = {
                    "pause": "paused",
                    "stop": "stopped",
                    "finish": "finished",
                }[op]
                if op == "finish":
                    out = evolve.evaluate(s)
            elif op == "resume":
                require(s["status"] in ("paused", "active"))
                s["status"] = "active"
                out = dict(
                    target=s["target"],
                    pending=h.ready(s),
                    reconcile=h.active(s),
                    memory=[k for k in s if k.startswith("m:")],
                )
            elif op in ("init", "branch"):
                out = dict(limit=s["limit"], status=s["status"])
            elif op == "evolve":
                out = evolve.evaluate(s)
            elif op == "approve":
                v = s["candidate:" + d["id"]]
                require(
                    v["decision"] == "review"
                    and s["policy"] == v["old"]
                    and d.get("approval")
                    and d.get("audit")
                )
                require(evolve.evaluate(s)["id"] == d["id"])
                e.health()
                s.setdefault("versions", []).append([s["policy"], d])
                s["policy"] = v["new"]
                s["candidate:" + d["id"]]["decision"] = "approved"
            elif op == "rollback":
                require(d.get("approval"))
                s["policy"], r = s["versions"].pop()
                s["candidate:" + r["id"]]["decision"] = "rolled back"
            else:
                require(s["status"] == "active")
                if op == "pilot":
                    # A recorded counterexample is the only automatic reason to prune.
                    j = s["j:" + d["id"]]
                    require(j["state"] == "CREATED")
                    m = s["m:" + d["evidence"]]
                    require(
                        m["status"] == "verified" and m["claim"] == j["spec"]["pilot"]
                    )
                    r = a.get(m["blob"])
                    j["pilot"] = d["evidence"]
                    if (
                        r["status"] == "refuted"
                        and j["spec"].get("requires_pilot") is True
                    ):
                        out = h.transition(
                            s, d["id"], "TERMINATED", dict(receipt=d["evidence"])
                        )
                    elif r["status"] == "proved":
                        j["spec"]["progress"] = 1
                elif op == "next":
                    plan = next_step(s)
                    if "attack_portfolio" in d:
                        plan["handoff"] = handoff.plan(s, d["attack_portfolio"])
                    if "discovery_goal" in d:
                        plan["discovery"] = discovery.read(s, {"goal": d["discovery_goal"]}, True)
                    if "strategy_gap" in d:
                        plan["strategy"] = strategy.recommend(s, d["strategy_gap"], d.get("strategy_route"))
                    return plan
                elif op in handoff.WRITES:
                    out = handoff.execute(s, op, d, events[-1])
                elif op == "tractability-draft":
                    info=handoff.status(s, {"handoff":d["handoff"]})
                    require(info["state"]=="next_lemma_ready_for_explicit_review","handoff not current")
                    out=tractability.candidate(s,info["handoff"],d,events[-1])
                elif op in attack.WRITES:
                    if op == "attack-open":
                        for (other,) in a.db.execute("SELECT branch FROM heads WHERE branch<>?", (b,)):
                            require(not h.active(a.replay(other)[0]), "another branch holds native slots")
                        linked = [row["id"] for key,row in s.items() if key.startswith(handoff.prefix(s))
                                  and row.get("type")=="committed" and row.get("child")==d.get("lemma")]
                        require(not linked or d.get("handoff") in linked,"staged child requires its tractability-reviewed handoff")
                        if "handoff" in d:
                            d = handoff.authorized_focus(s, d)
                        else:
                            require("tractability" not in d and "admission_receipt" not in d,"cannot self-attach admission")
                    out = attack.execute(s, op, d, events[-1])
                elif op in discovery.TYPES:
                    out = discovery.create(s, op, d, events[-1])
                elif op in ("strategy-gap", "strategy-route", "strategy-trial", "strategy-next"):
                    out = strategy.execute(s, op, d, events[-1])
                    if op == "strategy-next":
                        return out
                elif op == "target":
                    require(not s["target"] and d["statement"])
                    s["target"] = d
                elif op == "authorize":
                    require(d.get("approval") and not h.active(s))
                    n = d["agents"]
                    require(type(n) == int and 0 <= n <= 6)
                    require(
                        type(d.get("host_slots", 0)) == int
                        and d.get("host_slots", 0) >= 0
                    )
                    s.update(
                        authorized=n,
                        host=d,
                        limit=(
                            min(n, d.get("host_slots", 0))
                            if d.get("native_tool") and d.get("depth_one") is True
                            else 0
                        ),
                    )
                elif op == "transfer":
                    other, ev = a.replay(d["from"])
                    item = other["m:" + d["id"]]
                    require(
                        item.get("status") in ("audited", "verified")
                        and not item.get("deps")
                    )
                    out = "m:" + sha([ev[-1]["id"], d["id"]])
                    require(out not in s)
                    s[out] = dict(
                        kind="experience",
                        claim=item,
                        scope=other["target"],
                        head=ev[-1]["id"],
                        status="unverified",
                    )
                elif op == "deep":
                    name = d.get("protocol", "workflow")
                    s["phase"] = name
                    out = e.protocol(name)
                elif op == "task":
                    out = h.create(s, d)
                elif op == "schedule":
                    require(s["target"], "lock target first")
                    for (other,) in a.db.execute(
                        "SELECT branch FROM heads WHERE branch<>?", (b,)
                    ):
                        require(
                            not h.active(a.replay(other)[0]),
                            "another branch holds native slots",
                        )
                    out = {}
                    for k in h.ready(s):
                        if (
                            len(h.active(s)) >= s["limit"]
                            or sum(j["allocation"] for j in h.active(s)) + s["spent"]
                            >= s["budget"]
                        ):
                            break
                        out[k] = h.transition(s, k, "READY", {})["brief"]
                elif op == "move":
                    require(d["to"] != "READY", "use schedule")
                    job = s["j:" + d["id"]]
                    if job["spec"].get("attack"):
                        require(d["to"] != "COMPLETED", "use attack-submit for portfolio reports")
                        if d["to"] == "RUNNING":
                            attack.binding(s, job, d.get("native"), d.get("receipt"))
                    out = h.transition(s, d["id"], d["to"], d)
                elif op == "import":
                    state = e.legacy(d["path"], d["original"])
                    out = a.put(dict(state=state, original=d["original"]))
                    s["legacy"] = out
                elif op == "record":
                    key = "m:" + d["id"]
                    require(
                        key not in s
                        and d["status"]
                        in (
                            "hypothesis",
                            "experimental",
                            "unverified",
                            "audited",
                            "refuted",
                            "open",
                        )
                    )
                    require(
                        d["claim"]
                        and d["kind"]
                        and "blob" not in d
                        and d["kind"] != "computation"
                    )
                    deps = [s["m:" + x] for x in d.get("deps", [])]
                    if d["status"] == "audited":
                        require(
                            d.get("proof")
                            and d.get("review")
                            and all(
                                x["status"] in ("audited", "verified") for x in deps
                            )
                        )
                    if d.get("source"):
                        job = s["j:" + d["source"]]
                        require(job["state"] in ("RUNNING", "WAITING"))
                        d["deps"] = sorted(
                            set(d.get("deps", []) + job["spec"].get("deps", []))
                        )
                        if d["status"] == "audited":
                            require(
                                all(
                                    s["m:" + x]["status"] in ("audited", "verified")
                                    for x in d["deps"]
                                )
                            )
                    s[key] = d
                elif op == "invalidate":
                    require(d["reason"])
                    bad = {d["id"]}
                    s["m:" + d["id"]].update(status="refuted", reason=d["reason"])
                    while True:
                        more = {
                            k[2:]
                            for k, v in s.items()
                            if k.startswith("m:")
                            and bad.intersection(v.get("deps", []))
                        } - bad
                        if not more:
                            break
                        for k in more:
                            s["m:" + k]["status"] = "open"
                        bad.update(more)
                    for key in list(s):
                        if key.startswith("stats:"):
                            s[key] = [0, 0]
                    out = sorted(bad)
                elif op == "failure":
                    k = "fail:" + d["reason"]
                    s[k] = s.get(k, 0) + 1
                    if s[k] >= 2:
                        out = evolve.evaluate(s)
                elif op == "exact":
                    k = "m:" + sha([6, normalized(d)])
                    if k in s:
                        require(
                            s[k]["status"] in ("verified", "experimental")
                            and s[k].get("kind") == "computation",
                            "blocked cache entry",
                        )
                        return dict(
                            cache=True,
                            id=k,
                            certified_input=s[k]["claim"],
                            result=a.get(s[k]["blob"]),
                        )
                    start = time.perf_counter_ns()
                    r = e.exact(d["kind"], d["task"])
                    elapsed = time.perf_counter_ns() - start
                    s[k] = dict(
                        claim=d,
                        kind="computation",
                        blob=a.put(r),
                        ns=elapsed,
                        status=(
                            "verified"
                            if d["kind"] in ("sum", "box")
                            and (r.get("verification") or {}).get("valid")
                            else "experimental"
                        ),
                    )
                    out = dict(cache=False, id=k, result=r)
                else:
                    raise ValueError("unknown command")
            a.save(b, before, s, op, events)
            return out if out is not None else s["status"]
    finally:
        a.db.close()
