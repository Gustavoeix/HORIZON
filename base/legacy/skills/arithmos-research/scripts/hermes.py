"""Portable protocol. Standard library only. Receivers retain their trusted parent."""

import hashlib, json, re, math
from copy import deepcopy

SCHEMA = "arithmos/hermes-2.0"
METHODS = (
    "direct",
    "contradiction",
    "induction",
    "descent",
    "invariant",
    "algebra",
    "analysis",
    "combinatorics",
    "construction",
    "refutation",
)


def encode(x):
    return json.dumps(
        x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def digest(x):
    return hashlib.sha256(encode(x).encode()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(s, n=4000):
    require(isinstance(s, str) and 0 < len(s.strip()) <= n, "missing or oversized text")
    return s


def strings(xs):
    require(type(xs) == list and len(xs) <= 64, "expected short list")
    for item in xs:
        text(item)
    return xs


def seal(state):
    require(len(encode(state).encode()) <= 262144, "checkpoint size limit")
    return {"schema": SCHEMA, "state": state, "sha256": digest(state)}


def unpack(packet):
    require(
        set(packet) == {"schema", "state", "sha256"}
        and packet["schema"] == SCHEMA
        and digest(packet["state"]) == packet["sha256"],
        "invalid HERMES envelope",
    )
    s = deepcopy(packet["state"])
    require(s["lock"] == digest(s["problem"]), "statement changed")
    require(
        s["phase"]
        in ("THEORY", "REVIEW", "CANDIDATE", "AUDITED", "VERIFIED", "ASSISTED_REVIEW"),
        "invalid phase",
    )
    require(set(s["frontier"]).isdisjoint(s["facts"]), "conflicting obligations")
    for k, v in s["facts"].items():
        require(
            all(
                d in s["facts"] and s["facts"][d]["order"] < v["order"]
                for d in v["depends"]
            ),
            "missing or cyclic dependency",
        )
    if "graph" in s:
        plan(s)
    return s


def start(problem, total=24, per_method=6):
    require(
        set(problem)
        <= {"original", "references", "assumptions", "task", "obstacle", "sufficient"},
        "unknown problem field",
    )
    text(problem["original"], 16000)
    for k in ("references", "assumptions"):
        strings(problem.get(k, []))
    require(
        type(total) == type(per_method) == int and 1 <= per_method <= total <= 10000,
        "invalid action budget",
    )
    return seal(
        dict(
            problem=problem,
            lock=digest(problem),
            phase="THEORY",
            facts={},
            discarded={},
            frontier={
                "target": dict(
                    obstacle=text(problem["obstacle"]),
                    sufficient=text(problem["sufficient"]),
                )
            },
            seen=[],
            stalls=0,
            blocked=[],
            spent={},
            total=total,
            per_method=per_method,
            measured_tokens=None,
            unobserved=0,
            candidate=None,
            revision=0,
        )
    )


def charge(s, method, key, tokens=None):
    require(
        method in METHODS and method not in s["blocked"], "change mathematical approach"
    )
    require(key not in s["seen"], "duplicate action")
    require(
        sum(s["spent"].values()) < s["total"]
        and s["spent"].get(method, 0) < s["per_method"],
        "action budget exhausted",
    )
    s["seen"].append(key)
    s["spent"][method] = s["spent"].get(method, 0) + 1
    if tokens is not None:
        require(type(tokens) == int and tokens >= 0, "invalid observed usage")
        s["measured_tokens"] = (s["measured_tokens"] or 0) + tokens
    else:
        s["unobserved"] += 1
    s["revision"] += 1


def norm(s):
    return " ".join(s.casefold().split())


def signature(value):
    # Mathematical case and operators matter.
    return " ".join(text(value, 32000).split())


def plan(s):
    """AND within a route, OR between routes. Memoized local choice, shared costs once."""
    g = s.get("graph")
    if not g:
        return None
    require(len(g["nodes"]) <= 192, "compact graph required")
    nodes, routes = g["nodes"], g["routes"]
    require("target" in nodes, "missing original")
    require(nodes["target"]["statement"] == s["problem"]["original"], "changed goal")
    seen = set()
    edges = {k: [] for k in nodes}
    for k, n in nodes.items():
        require(
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", k) and k not in routes,
            "bad node",
        )
        sig = signature(n["statement"])
        require(sig not in seen, "duplicate proposition")
        seen.add(sig)
        require(
            n["status"]
            in (
                "conjecture",
                "disputed",
                "hypothesis",
                "conditional",
                "experimental",
                "external",
                "demonstrated",
            ),
            "unknown status",
        )
        require(
            n["assumptions"] == s["problem"].get("assumptions", []),
            "hidden assumptions",
        )
        text(n["quantifiers"])
        text(n["obstacle"])
        require(
            type(n["weight"]) is int and 0 < n["weight"] <= 1000000, "invalid weight"
        )
        text(n["basis"])
        require(
            set(strings(n.get("incompatible", []))) <= nodes.keys(),
            "unknown incompatibility",
        )
        if n.get("status") == "demonstrated":
            text(n["argument"], 32000)
            text(n["review"])
            require(k != "target", "target must pass audit")
    mechanisms = set()
    for key, r in routes.items():
        parent = r["goal"]
        deps = strings(r["needs"])
        require(
            parent in nodes
            and deps
            and len(set(deps)) == len(deps)
            and set(deps) <= nodes.keys(),
            "invalid dependencies",
        )
        require(
            text(r["lift"]) and text(r["gain"]) and text(r["pilot"]),
            "missing return implication",
        )
        require(
            signature(r["lift"])
            not in (
                signature(nodes[parent]["statement"]),
                *(signature(nodes[d]["statement"]) for d in deps),
            ),
            "restatement is not a lift",
        )
        require(
            text(r["risk"]) and type(r["cost"]) is int and 0 <= r["cost"] <= 1000000,
            "missing pilot limitations or cost",
        )
        require(signature(r["pilot"]) != signature(r["gain"]), "pilot evidence needed")
        sig = (parent, tuple(sorted(deps)))
        require(sig not in mechanisms, "redundant reduction")
        mechanisms.add(sig)
        edges[parent].append(key)
    memo = {}
    visiting = set()

    def visit(k):
        require(k not in visiting, "circular proof")
        if k in memo:
            return memo[k]
        visiting.add(k)
        choices = []
        via = nodes[k].get("via")
        if via:
            require(
                via in edges[k]
                and not routes[via].get("retired")
                and nodes[k]["status"] == "demonstrated"
                and all(
                    nodes[j]["status"] == "demonstrated" for j in routes[via]["needs"]
                ),
                "unproved dependency",
            )
        for key in edges[k]:
            r = routes[key]
            parts = [visit(d) for d in r["needs"]]
            if (
                (via and via != key)
                or r.get("retired")
                or any(x is None for x in parts)
            ):
                continue
            ids = {k}
            chain = {k: key}
            for group, path in parts:
                ids.update(group)
                chain.update(path)
            require(
                not any(
                    ids.intersection(nodes[j].get("incompatible", [])) for j in ids
                ),
                "incompatible obligations",
            )
            choices.append((ids, chain))
        visiting.remove(k)

        def cost(choice):
            ids, path = choice
            return (
                sum(
                    nodes[j]["weight"]
                    for j in ids
                    if nodes[j].get("status") != "demonstrated"
                ),
                sum(routes[j]["cost"] for j in path.values()),
                len(ids),
                sorted(path.values()),
            )

        if not edges[k] or (nodes[k].get("status") == "demonstrated" and not via):
            memo[k] = ({k}, {})
        else:
            memo[k] = min(choices, key=cost, default=None)
        return memo[k]

    best = visit("target")
    require(memo.keys() == nodes.keys(), "orphan lemma")
    if not best:
        return None
    ids, chain = best
    pending = {i for i in ids if nodes[i].get("status") != "demonstrated"}
    ready = [
        i
        for i in pending
        if i not in chain or pending.isdisjoint(routes[chain[i]]["needs"])
    ]
    focus = min(ready, key=lambda i: (-nodes[i]["weight"], i))
    remaining = sum(nodes[i]["weight"] for i in pending)
    total = sum(nodes[i]["weight"] for i in ids)
    return dict(
        route=chain,
        done=sorted(ids - pending),
        pending=sorted(pending),
        critical=sorted(ready),
        focus=focus,
        obstacle=nodes[focus]["obstacle"],
        residual=remaining,
        coverage=100 * (total - remaining) // total,
    )


def report(packet):
    s = unpack(packet)
    p = plan(s)
    # Portable packets carry claims only. Reconstruct before granting full credit.
    percent = p["coverage"] if p and len(s["frontier"]) == 1 else None
    return dict(
        literature="reported open at intake" if s.get("initial") else "unconfirmed",
        originality="review final sources"
        if any(r["stage"] == "final" for r in s.get("literature", {}).values())
        else "not assessed",
        mode=s.get("mode", "targeted"),
        phase=s["phase"],
        percent=percent,
        remaining=None if percent is None else 100 - percent,
        confidence="conditional on declared weights and reviews"
        if percent is not None
        else "undetermined",
        route=p,
        change=s.get("change"),
        formal="requires local receipt check",
        next_role={
            "REVIEW": "APORIA",
            "CANDIDATE": "ELEGCHOS",
            "ASSISTED_REVIEW": "HERMES",
            "AUDITED": "recheck",
            "VERIFIED": "recheck",
        }.get(s["phase"], "SYNTHESIS" if p and p["focus"] == "target" else "THEORIA"),
    )


def revise(s, e):
    before = plan(s)
    g = s.setdefault("graph", dict(nodes={}, routes={}))
    nodes, routes = g["nodes"], g["routes"]
    a = e["action"]
    key = text(e["name"], 40)
    if a == "route":
        require(
            key not in routes and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key),
            "duplicate route",
        )
        for k, n in e["nodes"].items():
            require(
                k not in nodes
                and set(n) - {"incompatible"}
                == {
                    "statement",
                    "assumptions",
                    "quantifiers",
                    "weight",
                    "basis",
                    "obstacle",
                },
                "invalid new node",
            )
            nodes[k] = dict(n, status="conjecture")
        routes[key] = {
            field: e[field]
            for field in ("goal", "needs", "lift", "gain", "pilot", "risk", "cost")
        }
        require(signature(e["gain"]) != signature(e["lift"]), "no new operation")
    elif a == "retire":
        require(not routes[key].get("retired"), "already retired")
        routes[key]["retired"] = text(e["argument"])
    else:
        n = nodes[key]
        require(key != "target", "use proof or counterexample for target")
        if a == "refute":
            require(n["status"] == "demonstrated", "no proof to challenge")
            n.update(status="disputed", objection=text(e["argument"]))
            n.pop("via", None)
        else:
            require(n["status"] != "demonstrated", "challenge before replacing")
            status = e["status"]
            require(
                status
                in (
                    "hypothesis",
                    "experimental",
                    "conditional",
                    "external",
                    "demonstrated",
                ),
                "invalid evidence",
            )
            if status == "demonstrated":
                require(text(e["review"]) != e["argument"], "separate review needed")
                n["review"] = e["review"]
            via = e.get("via")
            if via:
                require(
                    status == "demonstrated"
                    and via in routes
                    and routes[via]["goal"] == key
                    and not routes[via].get("retired"),
                    "wrong proof route",
                )
                require(
                    all(
                        nodes[j]["status"] == "demonstrated"
                        for j in routes[via]["needs"]
                    ),
                    "open proof prerequisites",
                )
                n["via"] = via
            require(not e.get("depends"), "cite the route with via")
            n.update(status=status, argument=text(e["argument"], 32000))
    if a in ("retire", "refute"):
        changed = True
        while changed:
            changed = False
            for item in nodes.values():
                if via := item.get("via"):
                    route = routes[via]
                    if route.get("retired") or any(
                        nodes[j]["status"] != "demonstrated" for j in route["needs"]
                    ):
                        item.update(status="conditional", lost_route=item.pop("via"))
                        changed = True
    after = plan(s)
    old = set(before["pending"]) if before else set()
    new = set(after["pending"]) if after else set()
    trend = (
        "replan"
        if not after
        else "baseline"
        if not before
        else (
            "improved"
            if after["residual"] < before["residual"]
            else "worse"
            if after["residual"] > before["residual"]
            else "unchanged"
        )
    )
    s["change"] = dict(
        added=sorted(new - old),
        removed=sorted(old - new),
        trend=trend,
        previous=before and before["residual"],
        current=after and after["residual"],
    )
    return trend


def graph_brief(s):
    p = plan(s)
    if not p:
        return {"decision": "replace retired routes"}
    g = s["graph"]
    k = p["focus"]
    return dict(
        focus=k,
        statement=g["nodes"][k]["statement"],
        obstacle=p["obstacle"],
        lift=g["routes"][p["route"][k]]["lift"] if k in p["route"] else None,
        critical=p["critical"],
        coverage=p["coverage"],
        change=s.get("change"),
        retrieve="state.graph.nodes and state.graph.routes",
        route=p["route"],
        proofs=p["done"],
    )


def assess(s, focus, method, kind, structural=False):
    """A second failure only corroborates a stall at the same live obstacle."""
    state = digest([focus, s["frontier"].get(focus), sorted(s["facts"])])

    prior = s.get("progress", {})
    if "graph" in s:
        current = plan(s)
        state = digest(
            [state, current and current["pending"], current and current["residual"]]
        )
    stagnant = kind in ("necessary", "failed", "unsubstantiated")
    repeated = (
        stagnant
        and prior.get("stagnant")
        and prior.get("front") == state
        and prior.get("method") == method
    )
    if stagnant:
        history = s.setdefault("stagnation", {})
        repeated = repeated or (state in history and kind != "failed")
        history[state] = method
        if len(history) > 32:
            del history[next(iter(history))]
    elif kind != "pivot":
        s.pop("stagnation", None)
    s["progress"] = dict(
        kind=kind, focus=focus, front=state, method=method, stagnant=stagnant
    )
    s["stalls"] = 2 if repeated else int(stagnant)
    if structural or repeated:
        s["phase"] = "REVIEW"
        if structural:
            s.setdefault("retired", {}).setdefault(focus, []).append(method)
        s["blocked"] = [method]
        s["review_focus"] = focus


def advance(packet, event):
    s = unpack(packet)
    if (
        s["phase"] in ("CANDIDATE", "ASSISTED_REVIEW")
        and event.get("action") == "challenge"
    ):
        require(
            set(event) == {"action", "parent", "argument"}
            and event["parent"] == packet["sha256"],
            "invalid review",
        )
        s.pop("review", None)
        defect = text(event["argument"])
        rejected = digest(s["candidate"])
        s["discarded"][rejected] = dict(reason=defect[:500], method="review")
        s["frontier"]["target"]["review"] = defect
        s.update(
            phase="THEORY",
            candidate=None,
            parent=packet["sha256"],
            revision=s["revision"] + 1,
        )
        return seal(s)
    require(s["phase"] in ("THEORY", "REVIEW"), "theory closed")
    if event.get("action") in ("route", "retire", "record", "refute"):
        require(
            s["phase"] == "THEORY" and event["parent"] == packet["sha256"],
            "review or stale graph",
        )
        method = event["method"]
        require(
            method == s.pop("required_method", method)
            and method not in s.get("retired", {}).get("target", []),
            "change mechanism",
        )
        key = digest(
            {
                k: v
                for k, v in event.items()
                if k not in ("parent", "observed_tokens", "method")
            }
        )
        charge(s, method, key, event.get("observed_tokens"))
        trend = revise(s, event)
        bad = trend in ("worse", "unchanged", "replan")
        assess(s, "target", method, "unsubstantiated" if bad else trend)
        if trend == "replan":
            s.update(phase="REVIEW", review_focus="target", blocked=[method])
        s["parent"] = packet["sha256"]
        return seal(s)
    require(
        set(event)
        <= {
            "action",
            "method",
            "argument",
            "depends",
            "focus",
            "name",
            "sufficient",
            "observed_tokens",
            "parent",
            "change",
            "reverse",
            "measure",
            "family",
            "remaining",
            "reason",
        }
        and event["parent"] == packet["sha256"],
        "wrong parent or event fields",
    )
    action = event["action"]
    method = event["method"]
    argument = text(event["argument"], 32000)
    focus = event.get("focus", "target")
    require(focus in s["frontier"], "not a live obligation")
    require(
        method not in s.get("retired", {}).get(focus, []),
        "structurally excluded method at this obligation",
    )
    deps = strings(event.get("depends", []))
    require(all(k in s["facts"] for k in deps), "unestablished dependency")
    if s["phase"] == "REVIEW":
        require(
            action == "pivot" and method not in s["blocked"],
            "strategic review required",
        )
        text(event["change"])
    else:
        require(action != "pivot", "no review pending")
    key = digest([focus, norm(argument)])
    kind = action
    goal = s["frontier"][focus]
    charge(s, method, key, event.get("observed_tokens"))
    if action == "pivot":
        require(
            focus == s.pop("review_focus", focus)
            and norm(event["change"]) != norm(goal["obstacle"]),
            "review the stalled obligation",
        )
        goal["diagnosis"] = argument
        s["frontier"][focus]["new_route"] = event["change"]
        s.update(phase="THEORY", stalls=0, required_method=method, blocked=[])
        assess(s, focus, method, "pivot")
    else:
        require(method == s.pop("required_method", method), "follow reviewed approach")
        if action in ("reduce", "equivalence", "simplify"):
            link = text(event["sufficient"])
            require(
                norm(argument)
                not in {norm(v["obstacle"]) for v in s["frontier"].values()}
                and norm(argument) != norm(link),
                "circular or duplicate reduction",
            )
            detail = {}
            if action == "equivalence":
                reverse = text(event["reverse"])
                require(norm(reverse) != norm(link), "both directions required")
                detail["reverse"] = reverse
            if action == "simplify":
                metric = event["measure"]
                require(
                    set(metric) == {"name", "before", "after"}
                    and type(metric["before"]) == type(metric["after"]) == int
                    and 0 <= metric["after"] < metric["before"],
                    "no decreasing measure",
                )
                text(metric["name"])
                if "measure" in goal:
                    require(
                        metric["name"] == goal["measure"]["name"]
                        and metric["before"] == goal["measure"]["after"],
                        "discontinuous measure",
                    )
                detail["measure"] = metric
            if action == "reduce":
                kind = "sufficient" if event.get("reason") else "unsubstantiated"
                if kind == "sufficient":
                    detail["gain"] = text(event["reason"])
                    require(
                        norm(detail["gain"]) not in (norm(argument), norm(link)),
                        "missing structural gain",
                    )
            detail["relation"] = kind
            name = text(event["name"], 48)
            require(
                re.fullmatch("[a-z][a-z0-9_]*", name)
                and name not in s["facts"]
                and name not in s["frontier"],
                "invalid obligation",
            )
            s["frontier"][name] = dict(
                obstacle=argument, sufficient=link, parent=focus, **detail
            )
        elif action in ("eliminate", "exclude"):
            family = text(event["family"], 300)
            sig = digest([focus, norm(family)])
            exclusions = s.setdefault("exclusions", {})
            require(sig not in exclusions, "family already eliminated")
            exclusions[sig] = dict(
                focus=focus,
                family=family,
                reason=argument,
                method=method,
                scope="reported",
            )
            if action == "eliminate":
                remaining = text(event["remaining"])
                require(
                    norm(remaining)
                    not in (
                        norm(family),
                        norm(goal["obstacle"]),
                        norm(goal.get("remaining", "")),
                    ),
                    "no narrowing",
                )
                goal["remaining"] = remaining
            else:
                goal["obstruction"] = argument
                goal["excluded_family"] = family
        elif action == "establish":
            require(
                focus != "target"
                and not any(v.get("parent") == focus for v in s["frontier"].values()),
                "unresolved child or target",
            )
            children = {
                k for k, v in s["facts"].items() if v["goal"]["parent"] == focus
            }
            require(children.issubset(deps), "missing child")
            s["facts"][focus] = dict(
                goal=s["frontier"].pop(focus),
                argument=argument,
                depends=deps,
                order=s["revision"],
                status="PROVISIONAL",
            )
        elif action in ("proof", "counterexample"):
            require(
                focus == "target"
                and set(s["frontier"]) == {"target"}
                and all(
                    k in deps
                    for k, v in s["facts"].items()
                    if v["goal"]["parent"] == "target"
                ),
                "incomplete frontier",
            )
            s.update(
                phase="CANDIDATE",
                candidate=dict(kind=action, argument=argument, depends=deps),
            )
        elif action == "failed":
            s["discarded"][key] = dict(method=method, reason=argument[:500])
        elif action == "necessary":
            s["discarded"][key] = dict(
                method=method, reason="Necessary only: " + argument[:460]
            )
        else:
            raise ValueError("unknown action")
        assess(s, focus, method, kind, action == "exclude")
    s["parent"] = packet["sha256"]
    return seal(s)


def accept(parent, events):
    """Reconstruct only permitted deltas. No imported audit, proof code or privileges."""
    require(type(events) == list and 1 <= len(events) <= 64, "invalid delta")
    for event in events:
        parent = advance(parent, event)
    return parent


def context(packet, query="", limit=3500):
    s = unpack(packet)
    words = set(re.findall(r"\w+", query.lower()))

    def score(k):
        return len(
            words.intersection(re.findall(r"\w+", encode(s["facts"][k]).lower()))
        ), s["facts"][k]["order"]

    out = dict(
        lock=s["lock"],
        phase=s["phase"],
        original=s["problem"]["original"],
        assumptions=s["problem"].get("assumptions", []),
        frontier=s["frontier"],
        blocked=s["blocked"],
        progress=s.get("progress", {}).get("kind"),
        required_method=s.get("required_method"),
        retired=s.get("retired", {}),
        last_rejections=[
            s["discarded"][k] for k in reversed(s["seen"][-2:]) if k in s["discarded"]
        ],
        facts={},
        remaining=s["total"] - sum(s["spent"].values()),
        measured_tokens=s["measured_tokens"],
        unobserved_actions=s["unobserved"],
    )
    if s.get("problem", {}).get("references"):
        out["references"] = {
            "count": len(s["problem"]["references"]),
            "retrieve": "state.problem.references",
        }
    if "graph" in s:
        out["attack"] = graph_brief(s)
        if len(encode(out)) > limit:
            out["attack"] = {
                k: v
                for k, v in out["attack"].items()
                if k in ("focus", "coverage", "retrieve", "decision")
            }
    if s.get("pilot"):
        out["pilot"] = {
            "outcome": s["pilot"]["outcome"],
            "retrieve": "state.pilot",
            "initial": "state.initial",
        }
    if s.get("literature"):
        out["sources"] = {"count": len(s["literature"]), "retrieve": "state.literature"}
    for optional in ("retired", "required_method", "last_rejections", "progress"):
        if not out[optional]:
            del out[optional]
    if len(encode(out)) > limit:
        out.pop("last_rejections", None)
    require(len(encode(out)) <= limit, "increase limit for mandatory context")

    if s.get("candidate"):
        candidate = s["candidate"]
        out["candidate"] = candidate
        if len(encode(out)) > limit:
            out["candidate"] = {
                "sha256": digest(candidate),
                "retrieve": "state.candidate before reviewing",
            }
            require(len(encode(out)) <= limit, "increase limit for candidate locator")

    def closure(k):
        if k in out["facts"]:
            return
        for dep in s["facts"][k]["depends"]:
            closure(dep)
        out["facts"][k] = s["facts"][k]

    for k in sorted(s["facts"], key=score, reverse=True):
        old = out["facts"].copy()
        closure(k)
        if len(encode(out)) > limit:
            out["facts"] = old
    return dict(context=out, estimate_chars_div_4=math.ceil(len(encode(out)) / 4))


def assisted(packet, anchor, review):
    """Record an attributed conventional review. This never authorizes compilation."""
    s = unpack(packet)
    require(
        s["phase"] == "CANDIDATE"
        and encode(anchor) == encode(s["problem"])
        and set(s["frontier"]) == {"target"},
        "candidate and original required",
    )
    candidate = s["candidate"]
    require(
        candidate["kind"] in ("proof", "counterexample"),
        "conventional solution required",
    )
    text(candidate["argument"], 32000)
    deps = set(strings(candidate.get("depends", [])))
    require(
        deps <= set(s["facts"])
        and all(
            k in deps for k, v in s["facts"].items() if v["goal"]["parent"] == "target"
        ),
        "incomplete candidate dependencies",
    )
    require(
        set(review)
        == {
            "parent",
            "reviewer",
            "fidelity",
            "attack",
            "resolution",
            "dependencies",
            "gaps",
            "translation",
        }
        and review["parent"] == packet["sha256"],
        "wrong review binding",
    )
    for k in ("reviewer", "fidelity", "attack", "resolution", "translation"):
        text(review[k])
    require(
        norm(review["attack"]) != norm(review["resolution"]), "unanswered objection"
    )
    if strings(review["gaps"]):
        return advance(
            packet,
            dict(
                action="challenge",
                parent=packet["sha256"],
                argument=text("\n".join(review["gaps"])),
            ),
        )
    refs = review["dependencies"]
    needed = set(s["facts"]) | {
        f"assumption:{i}" for i, _ in enumerate(anchor.get("assumptions", []))
    }
    needed |= {f"reference:{i}" for i, _ in enumerate(anchor.get("references", []))}
    require(type(refs) == dict and set(refs) == needed, "account for every dependency")
    for note in refs.values():
        text(note)
    s.update(phase="ASSISTED_REVIEW", review=review)
    return seal(s)


def handoff(packet, anchor, review):
    s = unpack(packet)
    require(
        s["phase"] == "ASSISTED_REVIEW"
        and encode(s["problem"]) == encode(anchor)
        and encode(s["review"]) == encode(review),
        "original and external review required",
    )
    candidate = {**s, "phase": "CANDIDATE"}
    del candidate["review"]
    require(
        encode(assisted(seal(candidate), anchor, review)) == encode(packet),
        "reviewed proof changed",
    )
    return dict(
        schema="arithmos/formalization-brief-1",
        status="MANUAL_FORMALIZATION_PENDING",
        lock=s["lock"],
        problem=anchor,
        dependencies=s["facts"],
        candidate=s["candidate"],
        review=review,
        automatic_verification=False,
    )


if __name__ == "__main__":
    import sys

    def read(path):
        with open(path, encoding="utf8") as f:
            return json.load(f)

    if sys.argv[1] == "start":
        result = start(read(sys.argv[2]))
    elif sys.argv[1] == "status":
        result = report(read(sys.argv[2]))
    elif sys.argv[1] == "context":
        result = context(read(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "")
    elif sys.argv[1] in ("review", "handoff"):
        result = (assisted if sys.argv[1] == "review" else handoff)(
            *(read(path) for path in sys.argv[2:])
        )
    else:
        result = accept(read(sys.argv[1]), read(sys.argv[2]))
    print(encode(result))
