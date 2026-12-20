"""Turn stalled proof steps into scoped, inert next-round obligations."""
from collections import defaultdict

from ..store import require, sha
from . import attack, contents, create, named, read, tractability
from .graph import live_review
from .schema import fields, ident, normalize, seal_fields, statement, statement_key, text

QUERIES = {"handoff-plan", "handoff-status"}
WRITES = {"handoff-stage", "handoff-commit"}


def prefix(s):
    return attack.prefix(s).replace("attack:", "handoff:", 1)


def get(s, id_):
    name = prefix(s) + ident(id_)
    require(name in s, "unknown handoff")
    return s[name]


def summarize(s, p):
    return attack.view(s, {"portfolio": p["id"]})


def plan(s, id_):
    p = attack.get(s, id_, "portfolio")
    view = summarize(s, p)
    parent = named(contents(s), p["lemma"], "goal")
    base = {"portfolio": p["id"], "lemma": parent["id"], "lemma_digest": parent["digest"],
            "next_action_only": True, "launches": False, "closes_mission": False}
    st = view["status"]
    if any(r["state"] not in {"COMPLETED", "TERMINATED"} for r in view["jobs"].values()):
        return {**base, "action": "hold", "why": "Portfolio still has unfinished jobs."}
    if st == "quarantine_conflict":
        return {**base, "action": "quarantine", "why": "Incompatible live reviews on the exact lemma."}
    if view["proof_support"] or view["refutation_support"]:
        return {**base, "action": "review_existing_result", "why": "A supported argument needs coordinator decision."}
    reviewed = {r["report"]: r["verdict"] for r in attack.rows(s).values()
                if r["type"] == "review" and r["id"] not in view["stale_reviews"]
                and r["report"] in view["reports"]}
    if any(r["outcome"] in {"proof_draft", "counterexample_draft"} and
           reviewed.get(k) not in {"partial", "reject"}
           for k, r in view["reports"].items()):
        return {**base, "action": "hold", "why": "Review outstanding proof or counterexample drafts first."}

    grouped = defaultdict(list)
    stale = []
    for rid, r in sorted(view["reports"].items()):
        if not attack.current_report(s, r):
            stale.append(rid)
            continue
        b = r.get("blocker")
        if r["outcome"] != "blocked" or not b or "obligation" not in b:
            continue
        child = b["obligation"]
        digest = statement_key(child)
        grouped[digest].append((rid, r, b, child))
    if not grouped:
        return {**base, "action": "request_precise_blocker", "stale": stale,
                "why": "No live blocked report gives a fully scoped mathematical obligation."}
    old = [r for k, r in s.items() if k.startswith(prefix(s)) and
           r["lemma_digest"] == parent["digest"] and r["type"] == "staged"]
    candidates = []
    for fp, xs in grouped.items():
        rid, rep, b, child = xs[0]
        subset = (child["scope"] != parent["scope"] or child["quantifiers"] != parent["quantifiers"] or
                  set(child["hypotheses"]) != set(parent["hypotheses"]))
        same = normalize(child["claim"]) == normalize(parent["claim"])
        used = any(z["focus_key"] == fp for z in old)
        classes = {row["method_key"] for _, row, _, _ in xs}
        candidate = {"focus_key": fp, "proposition": child, "support": {i: sha(r) for i, r, _, _ in xs},
                     "mechanism_count": len(classes), "found_in": rid, "why": b["reason"],
                     "next_check": b["next_check"],
                     "bridge_obligations": ["Show the child applies under the original hypotheses.",
                                            "Show this child and all named siblings imply the parent."],
                     "can_stage_same_scope": not (subset or same or used),
                     "reason_if_held": ("same claim as parent" if same else
                                        "changed scope or hypotheses; needs an explicit separate split" if subset else
                                        "focus already staged; change mathematical mechanism" if used else None)}
        candidates.append(candidate)
    candidates.sort(key=lambda v: (not v["can_stage_same_scope"], -v["mechanism_count"], v["focus_key"]))
    return {**base, "action": "propose_focus" if any(c["can_stage_same_scope"] for c in candidates) else "switch_or_hold",
            "candidates": candidates, "stale": stale,
            "note": "Mechanism counts prioritize inspection only. They are not evidence of truth or sufficiency."}


def stage(s, d, head):
    fields(d, ("id", "expected_head", "portfolio", "focus_key"))
    p = plan(s, d["portfolio"])
    require(p["action"] == "propose_focus", "portfolio not eligible for a mathematical handoff")
    chosen = next((x for x in p["candidates"] if x["focus_key"] == d["focus_key"]), None)
    require(chosen and chosen["can_stage_same_scope"], "proposed blocker needs scope repair or was already staged")
    return seal_fields({"type": "staged", "id": ident(d["id"]), "anchor": head["id"],
                        "target": sha(s["target"]), "portfolio": p["portfolio"],
                        "lemma": p["lemma"], "lemma_digest": p["lemma_digest"],
                        "focus_key": chosen["focus_key"], "focus": chosen["proposition"],
                        "support": chosen["support"], "next_check": chosen["next_check"],
                        "bridge_obligations": chosen["bridge_obligations"], "launches": False})


def still_live(s, x):
    p = attack.get(s, x["portfolio"], "portfolio")
    v = summarize(s, p)
    return (v["status"] != "quarantine_conflict" and not v["proof_support"] and not v["refutation_support"] and
            all(rid in v["reports"] and sha(v["reports"][rid]) == digest and
                attack.current_report(s, v["reports"][rid]) for rid, digest in x["support"].items()))


def binding(d, staged):
    siblings = d["siblings"]
    require(isinstance(siblings, list) and len(siblings) <= 10, "expected bounded sibling obligations")
    siblings = [ident(x) for x in siblings]
    require(len(set(siblings)) == len(siblings), "duplicate sibling")
    return {"handoff": staged["digest"], "child": ident(d["child"]), "route": ident(d["route"]),
            "siblings": siblings, "applicability": text(d["applicability"]), "lift": text(d["lift"]),
            "falsifier": text(d["falsifier"])}


def commit(s, d, head):
    fields(d, ("id", "expected_head", "handoff", "review", "child", "route", "siblings",
               "applicability", "lift", "falsifier"))
    x = get(s, d["handoff"])
    require(x["type"] == "staged" and still_live(s, x), "handoff is stale, conflicted or superseded")
    require(not any(v.get("handoff_id") == x["id"] for k, v in s.items() if k.startswith(prefix(s))),
            "handoff already consumed")
    b = binding(d, x)
    ref = ident(d["review"])
    r = s.get("m:" + ref, {})
    require(live_review(s, ref) and r.get("status") == "audited" and
            r.get("kind") == "handoff-review" and r.get("scope") == {"handoff": x["digest"], "binding": sha(b)}
            and r.get("claim") == b, "need reviewed scope and explicit proposed bridge for this binding")
    require(b["lift"] != x["focus"]["claim"], "lift must connect the child to its parent")
    premise = create(s, "disc-goal", {"id": b["child"], "expected_head": head["id"],
                                      "statement": x["focus"]}, head)
    route = create(s, "disc-route", {"id": b["route"], "expected_head": head["id"],
                                    "goal": x["lemma"], "premises": [b["child"], *b["siblings"]],
                                    "family": "handoff", "bridge": b["applicability"] + " Then: " + b["lift"],
                                    "falsifier": b["falsifier"]}, head)
    # The scope handoff audit is not the discovery graph's separate bridge proof.
    return seal_fields({"type": "committed", "id": ident(d["id"]), "handoff_id": x["id"],
                        "lemma_digest": x["lemma_digest"], "child": premise["id"],
                        "child_digest": premise["digest"], "route": route["id"],
                        "review": ref, "review_hash": sha(r), "support": x["support"],
                        "notes": x["next_check"], "proof_status": "open", "launches": False})


def status(s, d):
    fields(d, ("handoff",))
    x = get(s, d["handoff"])
    origin = get(s, x["handoff_id"]) if x["type"] == "committed" else x
    valid = still_live(s, origin)
    if x["type"] == "committed":
        ref = x["review"]
        valid = valid and live_review(s, ref) and sha(s["m:" + ref]) == x["review_hash"]
    state = "stale_or_conflicted" if not valid else ("next_lemma_ready_for_explicit_review" if x["type"] == "committed" else "staged")
    return {"handoff": x, "state": state, "launches": False,
            "next_briefs": read(s, {"goal": x["child"]}, True) if valid and x["type"] == "committed" else None}


def execute(s, op, d, head):
    require(s.get("target"), "lock mission target first")
    if op == "handoff-plan":
        fields(d, ("portfolio",))
        return plan(s, d["portfolio"])
    if op == "handoff-status":
        return status(s, d)
    require(s["status"] == "active" and d.get("expected_head") == head["id"], "stale handoff write")
    key = prefix(s) + ident(d.get("id"))
    require(key not in s, "duplicate handoff ID")
    require(sum(k.startswith(prefix(s)) for k in s) < 64, "handoff capacity reached")
    row = stage(s, d, head) if op == "handoff-stage" else commit(s, d, head)
    s[key] = row
    return row


def authorized_focus(s, data):
    """Validate linkage; attack-open still supplies host authority and budget."""
    ref = ident(data["handoff"])
    v = status(s, {"handoff": ref})
    require(v["state"] == "next_lemma_ready_for_explicit_review", "handoff not current")
    row = v["handoff"]
    require(row["child"] == data.get("lemma"), "authorized lemma differs from handoff")
    require(named(contents(s), row["child"], "goal")["digest"] == row["child_digest"], "child lemma changed")
    require(not any(r.get("origin_handoff") == ref for r in attack.rows(s).values()),
            "handoff has already been used for a portfolio")
    projection = read(s, {"goal": row["child"]}, False)["frontier"]
    require(projection["state"] == "open", "child already has support, refutation or conflict; review it first")
    receipt = tractability.ensure_dispatch(s,row,data)
    memo = "Investigate only the staged child. Next decisive step: " + row["notes"]
    if "notes" in data:
        memo += " Coordinator: " + text(data["notes"], 450)
    return {**data, "notes": memo[:1800], "admission_receipt":receipt}
