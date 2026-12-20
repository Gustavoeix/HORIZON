"""Exact adapter for finite boundary matchings. No graph theorem is inferred."""
from collections import defaultdict

from ..store import require
from .schema import fields, ids


def matching(rows, ports):
    require(isinstance(rows, list) and len(rows) <= len(ports)//2, "bad matching")
    used, edges = set(), []
    for row in rows:
        v = ids(row, 2)
        require(len(v) == 2 and set(v) <= ports and not set(v) & used, "not a partial matching")
        used.update(v)
        edges.append(sorted(v))
    return sorted(edges)


def compose(inside, exterior):
    # Edges have separate identities: equal pairs are parallel edges, a cycle.
    adj = defaultdict(list)
    for j, (a, b) in enumerate(inside + exterior):
        adj[a].append((b, j))
        adj[b].append((a, j))
    unseen = set(adj)
    cycles, paths = [], []
    while unseen:
        q, component = [min(unseen)], set()
        while q:
            a = q.pop()
            if a in component:
                continue
            component.add(a)
            q.extend(b for b, _ in adj[a])
        unseen -= component
        ends = sorted(a for a in component if len(adj[a]) == 1)
        if ends:
            require(len(ends) == 2, "expected path component")
            paths.append(ends)
        else:
            cycles.append(sorted(component))
    return {"cycle_components": sorted(cycles), "path_endpoints": sorted(paths),
            "outcome": "closed_component" if cycles else "no_closed_component"}


def boundary_matchings(x):
    fields(x, ("ports", "control", "failure", "exterior"))
    ports = set(ids(x["ports"], 48))
    require(len(ports) >= 2, "need at least two ports")
    good, bad, ext = (matching(x[k], ports) for k in ("control", "failure", "exterior"))
    require({z for e in good for z in e} == {z for e in bad for z in e}, "exposed support differs")
    a, b = compose(good, ext), compose(bad, ext)
    require(a["outcome"] == "no_closed_component" and b["outcome"] == "closed_component", "no declared contrast")
    return {"adapter": "boundary-matchings/1", "same_exterior": "exact_in_representation",
            "coverage": "point", "minimality": "not_checked",
            "invariant": "same labeled exposed ports and fixed exterior matching",
            "witnesses": {"control": {"matching": good, **a}, "failure": {"matching": bad, **b}},
            "exterior": ext, "ports": sorted(ports),
            "difference": "which labeled ports are paired before the attachment",
            "loss": ["The abstraction does not encode interior vertex collisions or global path budget."],
            "checks_only": "Cycle components of two partial matchings on shared labeled ports."}


def audited_pair(state, ref, goal, live_review):
    """Consume a host-reviewed trace without claiming exact replay."""
    row = state.get("m:" + ref, {})
    require(live_review(state, ref) and row.get("kind") == "discovery-contrast" and
            row.get("status") == "audited" and
            row.get("scope") == {"goal": goal["digest"], "coverage": "point"},
            "need reviewed finite contrast bound to this obligation")
    body = fields(row["claim"], ("exterior", "invariant", "control", "failure", "difference", "loss", "gluing"))
    from .schema import text
    out = {k: text(v, 2200) for k, v in body.items() if k != "loss"}
    require(out["control"] != out["failure"], "both trace outcomes are required")
    require(isinstance(body["loss"], list) and len(body["loss"]) <= 12, "loss ledger required")
    out["loss"] = [text(z, 500) for z in body["loss"]]
    return {**out, "adapter": "reviewed-traces/1", "coverage": "point", "minimality": "not_checked",
            "same_exterior": "host_review_only", "checks_only": "Receipt validation; traces are not replayed."}
