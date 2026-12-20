"""Backward AND/OR obligations and provenance-filtered, recomputed status."""
from collections import defaultdict

from ..store import require, sha


def live_review(state, ref):
    # Postorder walk: shared dependencies are checked once per receipt.
    stack = [(ref, False)]
    active, done = set(), set()
    while stack:
        node, leaving = stack.pop()
        if leaving:
            active.remove(node)
            done.add(node)
            continue
        if node in done:
            continue
        if node in active or len(active | done) >= 512:
            return False
        row = state.get("m:" + node, {})
        deps = row.get("deps", [])
        if (row.get("status") not in {"audited", "verified"} or not isinstance(deps, list)
                or len(deps) > 128 or not all(isinstance(x, str) for x in deps)):
            return False
        active.add(node)
        stack.append((node, True))
        stack.extend((x, False) for x in reversed(deps))
    return True


def review_ok(state, item, ref, effect):
    row = state.get("m:" + ref, {})
    return bool(live_review(state, ref) and row.get("status") == "audited" and
                row.get("kind") == "discovery-review" and
                row.get("scope") == {"discovery": item["digest"], "effect": effect} and
                row.get("claim") == {"discovery": item["digest"], "effect": effect})


def acyclic(routes):
    edges = defaultdict(set)
    for r in routes:
        edges[r["goal"]].update(r["premises"])
    active, done = set(), set()

    def visit(g):
        require(g not in active, "cycle between proof obligations")
        if g in done:
            return
        active.add(g)
        for p in edges[g]:
            visit(p)
        active.remove(g)
        done.add(g)

    for x in tuple(edges):
        visit(x)


def evaluate(state, goals, routes, reviews, root):
    by_goal = defaultdict(list)
    live = defaultdict(dict)
    stale = []
    objects = {**goals, **routes}
    for review in reviews:
        obj = objects[review["object"]]
        ref, effect = review["evidence"], review["effect"]
        if not review_ok(state, obj, ref, effect) or sha(state["m:" + ref]) != review["hash"]:
            stale.append(review["id"])
            continue
        live[review["object"]].setdefault(effect, []).append(ref)
    for r in routes.values():
        by_goal[r["goal"]].append(r)
    seen = {}

    def visit(g):
        if g in seen:
            return seen[g]
        a = live[g]
        if a.get("lemma_proof") and a.get("lemma_refutation"):
            data = {"state": "conflict_review", "needs": [g], "proof": [], "reviews": a}
        elif a.get("lemma_refutation"):
            data = {"state": "refuted_obligation", "needs": [], "proof": [], "reviews": a}
        elif a.get("lemma_proof"):
            data = {"state": "reviewed_support", "needs": [], "proof": [], "reviews": a}
        else:
            candidates = []
            for r in sorted(by_goal[g], key=lambda v: v["id"]):
                appl = live[r["id"]]
                if appl.get("bridge_refutation"):
                    continue
                children = [visit(p) for p in r["premises"]]
                if any(q["state"] in {"refuted_obligation", "conflict_review"} for q in children):
                    continue
                need = sorted(set(p for q in children for p in q["needs"]))
                if not appl.get("bridge_proof"):
                    need.append("bridge:" + r["id"])
                candidates.append({"route": r["id"], "needs": need,
                                   "premises": r["premises"], "bridge_reviews": appl.get("bridge_proof", [])})
            candidates.sort(key=lambda v: (len(v["needs"]), v["route"]))
            first = candidates[0] if candidates else None
            data = {"state": "composed_reviewed_support" if first and not first["needs"] else "open",
                    "needs": first["needs"] if first else [g], "proof": candidates,
                    "preferred": first["route"] if first else None}
        seen[g] = data
        return data

    root_projection = visit(root)
    return {"goal": root, "frontier": root_projection, "visited": seen,
            "stale_reviews": sorted(stale), "closes_mission": False}
