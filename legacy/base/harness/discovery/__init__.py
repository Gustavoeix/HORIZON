"""An opt-in discovery journal; it never changes HERMES proof status."""
from copy import deepcopy

from ..store import dump, require, sha
from . import briefs, contrast, graph, transfer
from .schema import fields, ident, ids, normalize, seal_fields, statement, statement_key, text


TYPES = {"disc-goal": "goal", "disc-route": "route", "disc-contrast": "contrast",
         "disc-transfer": "transfer", "disc-review": "review", "disc-candidate": "candidate"}
OPS = frozenset((*TYPES, "disc-frontier", "disc-briefs"))
MAX_ROWS = 128


def namespace(s):
    return "disc:" + sha(s["target"]) + ":"


def contents(s):
    key = namespace(s)
    return {row["id"]: row for k, row in s.items() if k.startswith(key)}


def named(rows, raw, kind=None):
    ident(raw)
    require(raw in rows and (kind is None or rows[raw]["type"] == kind), "unknown discovery object")
    return rows[raw]


def read(s, d, want_briefs):
    require(s.get("target"), "lock mission target first")
    fields(d, ("goal",), ("limit",))
    rows = contents(s)
    key = named(rows, d["goal"], "goal")["id"]
    goals = {i: v for i, v in rows.items() if v["type"] == "goal"}
    routes = {i: v for i, v in rows.items() if v["type"] == "route"}
    reviews = [v for v in rows.values() if v["type"] == "review"]
    view = graph.evaluate(s, goals, routes, reviews, key)
    if not want_briefs:
        return view
    cap = d.get("limit", 4)
    require(type(cap) is int and 1 <= cap <= 8, "limit must be 1 through 8")
    selected = [v for v in rows.values() if v.get("goal") == key]
    usable = [v for v in selected if v["type"] == "contrast" and
              (not v.get("source_review") or
               (graph.live_review(s, v["source_review"]) and
                sha(s["m:" + v["source_review"]]) == v["source_hash"]))]
    generated = briefs.generate(goals[key], view, usable,
                                [v for v in selected if v["type"] == "transfer"], cap)
    graph_items = {i: v for i, v in rows.items() if v["type"] == "candidate"}
    generated["candidate_drafts"] = [
        {"id": x["id"], "status": "hypothesis" if
         all(not rows[e].get("source_review") or any(v["id"] == e for v in usable)
             for e in x["support"]) else "stale_support",
         "claim": x["statement"]["claim"], "parent": x.get("parent"), "obligations": x["bridge_obligations"]}
        for x in graph_items.values() if x["goal"] == key
    ]
    if not generated["briefs"] and view["frontier"]["state"] == "open":
        subgoals = [x for x in view["frontier"]["needs"] if x in goals and x != key]
        if subgoals:
            generated["backward_focus"] = [{"id": x, "claim": goals[x]["claim"],
                                             "instruction": "Request disc-briefs for this smaller obligation."}
                                            for x in subgoals[:cap]]
    return {"projection": view, **generated}


def create(s, op, d, head):
    require(s.get("target") and s["status"] == "active", "active locked mission required")
    require(isinstance(d, dict) and len(dump(d).encode()) <= 40_000, "discovery record too large")
    require(d.get("expected_head") == head["id"], "stale discovery write; recheck against current revision")
    id_ = ident(d.get("id"))
    rows = contents(s)
    require(id_ not in rows and len(rows) < MAX_ROWS, "duplicate or full discovery journal")
    kind = TYPES[op]
    common = ("id", "expected_head")
    out = {"id": id_, "type": kind, "mission": sha(s["target"])}
    if kind == "goal":
        fields(d, (*common, "statement"), ("strategy_gap",))
        item = statement(d["statement"])
        sig = statement_key(item)
        require(not any(r.get("statement_key") == sig for r in rows.values()), "equivalent stored goal")
        out.update(item, statement_key=sig)
        if "strategy_gap" in d:
            gap = ident(d["strategy_gap"])
            require("sgap:" + sha(s["target"]) + ":" + gap in s, "unknown strategy gap")
            out["strategy_gap"] = gap
    elif kind == "route":
        fields(d, (*common, "goal", "premises", "family", "bridge", "falsifier"), ("parent", "delta"))
        goal = named(rows, d["goal"], "goal")
        parents = ids(d["premises"], 12)
        require(parents and goal["id"] not in parents, "route needs distinct earlier premises")
        premises = [named(rows, k, "goal") for k in parents]
        require(not (goal["scope"]["coverage"] == "general" and
                     all(p["scope"]["coverage"] != "general" for p in premises)),
                "point and finite checks alone cannot support a general obligation")
        family = ident(d["family"])
        bridge, falsifier = text(d["bridge"]), text(d["falsifier"])
        require(normalize(bridge) != normalize(goal["claim"]), "bridge only repeats conclusion")
        sig = sha([goal["id"], family, sorted(parents)])
        require(not any(r.get("mechanism") == sig for r in rows.values()), "route mechanism already recorded")
        out.update(goal=goal["id"], goal_digest=goal["digest"], premises=parents,
                   premise_digests={p["id"]: p["digest"] for p in premises}, family=family,
                   bridge=bridge, falsifier=falsifier, mechanism=sig)
        if "parent" in d or "delta" in d:
            parent = named(rows, d.get("parent"), "route")
            require(parent["goal"] == goal["id"], "mutation must keep the fixed target")
            out.update(parent=parent["id"], parent_digest=parent["digest"], delta=text(d.get("delta")))
        graph.acyclic([r for r in rows.values() if r["type"] == "route"] + [out])
    elif kind == "contrast":
        fields(d, (*common, "goal", "role", "adapter", "data"))
        g = named(rows, d["goal"], "goal")
        require(d["role"] in ("development", "holdout"), "invalid evidence partition")
        if d["adapter"] == "boundary-matchings/1":
            cmp = contrast.boundary_matchings(d["data"])
        elif d["adapter"] == "reviewed-traces/1":
            ref = ident(fields(d["data"], ("evidence",))["evidence"])
            cmp = contrast.audited_pair(s, ref, g, graph.live_review)
            out.update(source_review=ref, source_hash=sha(s["m:" + ref]))
        else:
            raise ValueError("unsupported contrast adapter")
        fp = sha([g["digest"], cmp])
        require(not any(r.get("comparison_key") == fp for r in rows.values()), "contrast already known")
        out.update(goal=g["id"], role=d["role"], comparison=cmp, comparison_key=fp,
                   proves_target=False)
    elif kind == "transfer":
        fields(d, (*common, "goal", "plan"))
        g = named(rows, d["goal"], "goal")
        p = transfer.compile_transfer(d["plan"], g)
        fp = sha([g["digest"], p])
        require(not any(r.get("transfer_key") == fp for r in rows.values()), "transfer already known")
        out.update(goal=g["id"], transfer=p, transfer_key=fp)
    elif kind == "candidate":
        fields(d, (*common, "goal", "statement", "family", "change", "falsifier", "support",
                   "construct", "sufficient"), ("parent",))
        g = named(rows, d["goal"], "goal")
        hypothesis = statement(d["statement"])
        category = ident(d["family"])
        support = ids(d["support"], 8)
        require(hypothesis["scope"] == g["scope"], "do not silently change the scope")
        require(normalize(hypothesis["claim"]) != normalize(g["claim"]), "draft restates the goal")
        require(support, "provide a development contrast or a pinned transfer")
        for e in support:
            item = named(rows, e)
            require(item.get("goal") == g["id"] and
                    ((item["type"] == "contrast" and item["role"] == "development") or
                     (item["type"] == "transfer" and item["transfer"]["source"]["status"] != "disputed")),
                    "invalid support or evidence reserved for falsification")
            if item.get("source_review"):
                require(graph.live_review(s, item["source_review"]) and
                        sha(s["m:" + item["source_review"]]) == item["source_hash"], "stale reviewed contrast")
        change, falsifier = text(d["change"]), text(d["falsifier"])
        construct, sufficient = statement(d["construct"]), statement(d["sufficient"])
        require(all(v["scope"] == g["scope"] for v in (construct, sufficient)),
                "bridge scopes must be explicit and equal to the obligation")
        require(normalize(sufficient["claim"]) != normalize(g["claim"]), "spell out the sufficient bridge")
        fp = sha([g["id"], category, statement_key(hypothesis)])
        require(not any(r.get("candidate_key") == fp for r in rows.values()), "candidate already recorded")
        out.update(goal=g["id"], goal_digest=g["digest"], candidate_key=fp, family=category,
                   statement=hypothesis, change=change, falsifier=falsifier, support=support,
                   bridge_obligations={"construct": construct, "sufficient": sufficient}, status="hypothesis")
        if "parent" in d:
            parent = named(rows, d["parent"], "candidate")
            require(parent["goal"] == g["id"], "candidate version changes goal")
            out.update(parent=parent["id"], parent_digest=parent["digest"])
    else:
        fields(d, (*common, "object", "effect", "evidence"))
        obj = named(rows, d["object"])
        accepted = {"goal": {"lemma_proof", "lemma_refutation"}, "route": {"bridge_proof", "bridge_refutation"}}
        effect = d["effect"]
        require(isinstance(effect, str) and effect in accepted.get(obj["type"], ()), "unsupported review effect")
        evidence = ident(d["evidence"])
        require(graph.review_ok(s, obj, evidence, effect), "review absent, stale or outside exact scope")
        require(not any(v.get("evidence") == evidence for v in rows.values()), "review already imported")
        out.update(object=obj["id"], effect=effect, evidence=evidence, hash=sha(s["m:" + evidence]))
    out = seal_fields(out)
    s[namespace(s) + id_] = out
    return deepcopy(out)
