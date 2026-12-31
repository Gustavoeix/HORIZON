"""Research policy over an exactly replayed inquiry. No prose can discharge a goal."""
from collections import Counter
from itertools import combinations

from .ir import digest
from .logic import need


def refine(previous, event):
    """Find a small joint observable separating opposite outcomes on a fixed panel.

    Pair coverage is invariant under relabeling of observed values. Reject a
    renamed or redundant column set, even if its author calls it a new theory.
    """
    if previous is None:
        cases, outcomes = event.get("cases"), event.get("outcomes")
        need(type(cases) is list and 2 <= len(cases) <= 32 and
             all(type(x) is str and x.strip() and len(x) <= 96 for x in cases)
             and len(set(cases)) == len(cases), "provide 2..32 distinct case names")
        need(type(outcomes) is list and len(outcomes) == len(cases) and
             all(type(v) is int for v in outcomes) and set(outcomes) == {0, 1},
             "provide both outcomes on the same cases")
        columns = {}
    else:
        need("cases" not in event and "outcomes" not in event, "contrast cases and outcomes are fixed")
        cases, outcomes, columns = previous["cases"], previous["outcomes"], previous["columns"]
    new = event["observables"]
    need(type(new) is dict and new and len(new) + len(columns) <= 32 and not new.keys() & columns.keys(),
         "provide new observables, at most 32 total")
    for name, values in new.items():
        need(name.strip() and len(name) <= 128 and type(values) is list and len(values) == len(cases)
             and all(type(v) is int or (type(v) is str and 0 < len(v) <= 80) for v in values),
             "one integer or short label per case")
    columns = columns | new
    pairs = {(i, j) for i, j in combinations(range(len(cases)), 2) if outcomes[i] != outcomes[j]}
    split = {k: {(i, j) for i, j in pairs if v[i] != v[j]} for k, v in columns.items()}
    remaining = pairs.copy()
    chosen = []
    while remaining:
        best = min(split, key=lambda k: (-len(remaining & split[k]), k))
        if not remaining & split[best]:
            break
        chosen.append(best)
        remaining -= split[best]
    prior = len(pairs) if previous is None else previous["remaining"]
    need(previous is None or len(remaining) < prior, "no new opposite-outcome pair separated")
    return dict(cases=cases, outcomes=outcomes, columns=columns, remaining=len(remaining),
                summary=dict(joint_observable=chosen, newly_separated=prior - len(remaining),
                             unresolved_pairs=len(remaining),
                             collision=[cases[i] for i in min(remaining)] if remaining else [],
                             scope="host observations only"))


def _family(test):
    # A deliberately coarse scheduling feature. Never used to share proofs.
    kind = test.get("kind", "structural")
    if kind == "structural" and type(test.get("target")) is dict:
        return "structural/" + str(test["target"].get("type"))[:64]
    return kind


def _prediction(p):
    return digest([" ".join(p[x].casefold().split()) for x in ("bridge", "discriminator")])


def signature(st, route):
    p, k, _ = st.routes[route]
    if k is None:
        return _prediction(p)
    return st.audits[k].get("effective_key", k)


def schedule(st):
    """Rank central discriminators by disagreement and underexplored family."""
    seen, used, blocked = {}, Counter(), {}
    candidates = []
    # A new empirical distinction can justify revisiting a family with a
    # *different* question. It never erases past tests or reopens a losing bet.
    start = st.last_split
    recent = {e["key"] for e in st.cp["events"][start+1:] if e["action"] in ("evidence", "search_note")}
    for k in set(st.results) | set(st.attempts):
        seen[st.audits[k].get("effective_key", k)] = k
        if k == st.goal_key or st.audits[k].get("control"):
            continue
        if k in recent and any(st.routes[i][0]["gap"] == st.central for i in st.by_target[k]):
            used[_family(st.targets[k])] += 1
    for i, (p, k, expected) in st.routes.items():
        if p["gap"] != st.central:
            blocked[i] = "outside_central_gap"
        elif k is None:
            sig = signature(st, i)
            if sig in seen:
                blocked[i] = "repeated_bridge_and_prediction"
            seen[sig] = None
        elif st.audits[k].get("control"):
            blocked[i] = st.audits[k]["control"]
        elif k in st.results:
            blocked[i] = ("prediction_refuted" if st.state(k, expected) == "blocked_on_declared_test"
                          else "already_checked")
        elif k in st.attempts:
            blocked[i] = "exhausted_test"
        elif k != st.goal_key:
            sig = signature(st, i)
            family = _family(p["test"])
            if sig in seen:
                blocked[i] = "shared_test" if seen[sig] == k else "same_effective_input"
                continue
            seen[sig] = k
            votes = Counter(st.routes[j][2] for j in st.by_target[k] if st.routes[j][0]["gap"] == st.central)
            opposed = len(votes) > 1
            if used[family] >= 2:
                blocked[i] = "stalled_family"
                continue
            candidates.append((not opposed, used[family], i))
    return [i for _, _, i in sorted(candidates)], blocked, used


PROMPTS = {
    "construct": "Work backwards from the central quantifiers. Construct the witness or reduction and name a falsifier.",
    "challenge": "Start independently from the negation. Seek a minimal obstruction or a family escaping every proposed bound.",
    "invent": "Build two cases the current representation cannot distinguish but the target separates. Define a new observable or operation and derive a falsifiable consequence.",
    "extend": "Separate the indicated opposite cases with an observable defined without using their outcomes.",
    "lift": "Try to break the joint observable on unseen cases. Prove a uniform lifting lemma or identify its missing hypothesis.",
    "review": "Replay the typed result and audit its quantifiers and assumptions against the original wording.",
    "repair": "The target is a control. Restore the actual hypotheses and quantifiers in a separate inquiry.",
}


def direction(st):
    goal = st.goal_key
    available, blocked, used = schedule(st)
    panel = st.panels.get(st.central)
    audit = st.audits.get(goal, {})
    # Count distinct stalled predictions, never descriptions or file names.
    stalled = {signature(st, i) for i, (p, k, _) in st.routes.items()
               if p["gap"] == st.central and (k is None or k in st.attempts or k in st.results
                                               or st.audits[k].get("control"))}
    if st.results.get(goal) in ("partial", "inconsistent_premises") or (goal in st.attempts and goal not in st.results):
        stalled.add(audit.get("effective_key", goal))
    if audit.get("control"):
        stage = "repair"
    elif st.results.get(goal) in ("proof", "refutation"):
        stage = "review"
    elif panel:
        stage = "extend" if panel["remaining"] else "lift"
    elif (any(a.get("control") for a in st.audits.values()) or len(stalled) >= 2
          or "stalled_family" in blocked.values()):
        stage = "invent"
    else:
        stage = "challenge" if stalled or st.routes else "construct"
    result = dict(central=st.central, obstacle=st.gaps[st.central]["question"],
                  stage=stage, task=PROMPTS[stage], distinct_stalls=len(stalled),
                  suspended_families=sorted(k for k, n in used.items() if n >= 2),
                  blocked=dict(Counter(blocked.values())))
    if available and stage not in ("repair", "review"):
        result["next_test"] = available[0]
    if stage == "invent":
        # Show the mathematical obstacle without replaying the entire journal.
        result["predictions"] = [
            dict(test=p["discriminator"][:200], state=st.state(k, e))
            for p, k, e in st.routes.values() if p["gap"] == st.central
        ][-2:]
    if panel:
        result["contrast"] = dict(panel["summary"], cases=panel["cases"])
    if audit:
        result["goal_relevance"] = audit
    if stage == "review" and goal in st.certs:
        receipt = st.certs[goal].get("receipt")
        kind = st.targets[goal].get("kind")
        if kind == "first_order_consequence" and "steps" in receipt:
            result["intermediate_claims"] = [s["claim"][:256] for s in receipt["steps"][:-1]][:4]
        if kind == "uniform_reachability":
            result["strategy"] = receipt
    return result


def _duplicate(st, p):
    from .inquiry54 import _approach
    from .relevance import assess
    _approach(p, st.gaps)
    target = p.get("test")
    if target is None:
        key = _prediction(p)
    else:
        key = (assess(target) or {}).get("effective_key") or digest(target)
    return any(q["gap"] == p["gap"] and expected == p.get("expect", "proof")
               and signature(st, i) == key for i, (q, _, expected) in st.routes.items())


def _return_paths(st):
    """Only compose replayed, compatible premises. Never use prose as a lemma."""
    from .compose54 import LEAVES, _frame
    target = st.targets[st.goal_key]
    if target.get("kind") not in LEAVES:
        return
    family = _frame(target)[0]
    keys = [k for k in st.certs if k != st.goal_key and st.results[k] in ("proof", "refutation")
            and st.targets[k].get("kind") in LEAVES and _frame(st.targets[k])[0] == family][-32:]
    if keys and tuple(keys) not in st.tried_bridges:
        yield [st.by_target[k][0] for k in keys]
    if target["kind"] in ("observable_comparison", "finite_term_equivalence") and () not in st.tried_bridges:
        yield []


def brief(st, stage):
    """A projection for a fresh context. No theories, logs, answers or rankings."""
    return dict(statement=st.s["statement"], gap=st.gaps[st.central], task=PROMPTS[stage])


def run(spec, proposals=None, checkpoint=None, *, budget=10000, inspect=False, blind=False):
    """One bounded round. Restore once, then direct search without a model call."""
    from .inquiry54 import _budget, _copy, _one, _restore, _ERRORS
    _budget(budget)
    st = _restore(spec, checkpoint)
    need(len(st.gaps) == 1 or "central" in spec, "identify the central gap when several gaps are supplied")
    if blind:
        return brief(st, "challenge")
    queue = [] if proposals is None else _copy(proposals)
    need(type(queue) is list and len(queue) <= 64, "supply up to 64 proposals")
    work = duplicates = 0
    steps = []
    status = "open"

    def apply(p, grant):
        nonlocal work, status
        result = _one(st, p, grant, directed=True)
        work += result["work"]
        if result["status"] in ("rejected", "budget_exhausted"):
            status = result["status"]
        if result["status"] not in ("recorded_conjectural_approach", "recorded_empirical_contrast"):
            steps.append({k: p[k] for k in ("action", "route") if k in p} | result)

    for p in queue:
        if work >= budget:
            status = "budget_exhausted"
            break
        try:
            need(type(p) is dict and (p.get("action") in ("approach", "formalize", "contrast")
                 or (p.get("action") in ("test", "check_goal") and "certificate" in p)),
                 "supply ideas or fresh evidence; the controller schedules searches")
            if p["action"] == "approach" and _duplicate(st, p):
                duplicates += 1
                work += 1
                continue
        except _ERRORS as exc:
            steps.append(dict(status="rejected", reason=str(exc)[:240], work=1))
            work += 1
            status = "rejected"
            break
        apply(p, budget - work)
        if status != "open":
            break

    goal = st.goal_key
    can_search = not inspect and status == "open" and not st.audits.get(goal, {}).get("control")

    def unresolved():
        return st.results.get(goal) not in ("proof", "refutation")

    if can_search and unresolved():
        if goal and goal not in st.results and goal not in st.attempts and budget - work >= 2:
            apply({"action": "check_goal"}, budget - work)
        # Re-rank after each observation. Do not spend the whole allowance on
        # the first local prediction while a different family is available.
        while status == "open" and unresolved() and budget - work >= 2:
            choices = schedule(st)[0]
            if not choices:
                break
            grant = max(2, (budget - work) // min(3, len(choices)))
            apply({"action": "test", "route": choices[0]}, grant)
        if goal and goal not in st.results and status == "open" and budget - work >= 2:
            for ids in _return_paths(st):
                if budget - work < 2 or goal in st.results or status != "open":
                    break
                apply({"action": "compose_goal", "routes": ids}, budget - work)
    plan = direction(st)
    if plan["stage"] == "review" and status == "open":
        status = "typed_" + st.results[goal]
    if can_search and status == "open" and budget - work < 2 and (plan.get("next_test") or
            (goal and goal not in st.attempts and goal not in st.results)):
        status = "budget_exhausted"
    return dict(status=status, text_status="open", typed_goal_source=st.goal_source,
                typed_goal_status=st.results.get(goal, "open") if goal else "not_supplied",
                direction=plan, duplicates=duplicates, steps=steps, work=work,
                host_calls=0, host_tokens=None, checkpoint=st.cp)
