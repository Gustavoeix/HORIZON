"""Deterministic research briefs, not autonomous proof or model calls."""


def generate(goal, projection, contrasts, transfers, cap):
    out = []
    root = goal["id"]
    fixed = {"scope": goal["scope"], "quantifiers": goal["quantifiers"],
             "hypotheses": goal["hypotheses"], "target_digest": goal["digest"]}
    if projection["frontier"]["state"] != "open":
        return {"state": "review_frontier", "briefs": [], "open": projection["frontier"]["needs"],
                "note": "Lab support or obstruction does not resolve the original mission."}
    for obs in sorted(contrasts, key=lambda r: r["id"]):
        if obs["role"] != "development":
            continue
        b = obs["comparison"]
        out.append({"id": "refine-" + obs["id"], "move": "refine_representation", "fixed": fixed,
                    "evidence": [obs["id"]], "observable": b["difference"],
                    "changed": "Add the differing feature to the current representation.",
                    "obligations": [
                        "Construct or recover that feature under the original hypotheses.",
                        "Prove when equal refined interfaces admit the same extensions.",
                        "Prove the lift back without forgetting the recorded losses.",
                    ],
                    "falsifier": "Two configurations agree under the refined interface but the same admissible exterior still distinguishes them.",
                    "known_losses": b["loss"], "status": "hypothesis"})
    for route in projection["frontier"].get("proof", ()):
        if route["needs"]:
            out.append({"id": "backchain-" + route["route"], "move": "work_backwards", "fixed": fixed,
                        "obligations": route["needs"], "first": route["needs"][0],
                        "falsifier": "A verified instance satisfies the assumptions of the proposed bridge but falsifies its conclusion.",
                        "status": "open_obligations"})
    for t in sorted(transfers, key=lambda r: r["id"]):
        if t["transfer"]["source"]["status"] == "disputed":
            continue
        out.append({"id": "transfer-" + t["id"], "move": "transfer_theorem", "fixed": fixed,
                    "evidence": [t["id"]], "obligations": t["transfer"]["open"],
                    "falsifier": "An original instance violates a mapped source hypothesis or the lift fails in the original scope.",
                    "status": "open_obligations"})
    # Allocate across mechanisms first; repeated variants do not crowd the queue.
    first, remaining, seen = [], [], set()
    for item in out:
        name = item["move"]
        (remaining if name in seen else first).append(item)
        seen.add(name)
    chosen = (first + remaining)[:cap]
    return {"state": "candidate_briefs" if chosen else "need_structural_evidence", "goal": root,
            "open": projection["frontier"]["needs"], "briefs": chosen,
            "next_evidence": None if chosen else "Give a precise sufficient bridge, a checked contrast with common exterior, or a pinned theorem and return map."}
