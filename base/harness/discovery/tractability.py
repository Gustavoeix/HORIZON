"""A bounded admission decision, never a claim of mathematical tractability."""
from ..store import require, sha, dump
from .graph import live_review
from .schema import fields, ident, ids, seal_fields, text, normalize

POSITIVE = frozenset({"strict_descent", "closed_family", "bounded_reduction"})
OTHER = frozenset({"equivalent_only", "pilot_only", "finite_check", "strategy_obstruction"})
SLOTS = 6


def prefix(state):
    return "tractability:" + sha(state["target"]) + ":"


def metric(v):
    require(type(v) is int and 0 <= v <= 10**18, "metric must be an exact bounded nonnegative integer")
    return v


def basis(kind, b):
    if kind == "strict_descent":
        fields(b, ("measure", "well_founded_order", "decrease_argument", "preserved_scope", "example"))
        require(b["well_founded_order"] in ("natural", "lex-natural"),
                "use naturals or finite tuples of naturals")
        ex = fields(b["example"], ("before", "after"))
        a,z = ex["before"],ex["after"]
        if b["well_founded_order"] == "natural":
            require(metric(z) < metric(a), "descent example must strictly decrease")
        else:
            require(isinstance(a,list) and isinstance(z,list) and 1 <= len(a)==len(z) <= 12,
                    "equal nonempty tuple lengths required")
            require(tuple(map(metric,z)) < tuple(map(metric,a)), "lex descent example must strictly decrease")
        for k in ("measure", "decrease_argument", "preserved_scope"):
            text(b[k])
    elif kind == "closed_family":
        fields(b, ("family", "nonempty_witness", "coverage_proof", "residual"))
        for v in b.values(): text(v)
        require(normalize(b["family"]) != normalize(b["residual"]), "family and residual must differ")
    elif kind == "bounded_reduction":
        fields(b, ("fixed_universe", "unit", "before", "after", "covers_obligation", "bound_argument"))
        require(b["unit"] in ("cases", "states", "obligations"), "use a comparable mathematical unit")
        require(metric(b["after"]) < metric(b["before"]), "new bound must beat the fixed baseline")
        for k in ("fixed_universe","covers_obligation","bound_argument"): text(b[k])
    else:
        fields(b, ("explanation",))
        text(b["explanation"])
    return b


def evidence_hashes(state, refs):
    require(all(live_review(state, x) for x in refs), "unreviewed, stale or missing evidence")
    return {x:sha(state["m:"+x]) for x in refs}


def candidate(state, handoff, d, head):
    fields(d, ("id", "expected_head", "handoff", "kind", "reverse", "measure", "evidence",
               "residual", "hazard", "units"))
    require(state["status"]=="active" and d["expected_head"]==head["id"], "stale tractability revision")
    require(len(dump(d))<=24000, "tractability card too large")
    kind=d["kind"]
    require(isinstance(kind,str) and kind in POSITIVE|OTHER,"unknown tractability classification")
    reverse=fields(d["reverse"], ("classification","reason"))
    require(reverse["classification"] in ("no_known_inverse","checked_equivalent","unresolved"),
            "state what the reverse direction does")
    text(reverse["reason"])
    measure=basis(kind,d["measure"])
    refs=ids(d["evidence"],12)
    require(refs or kind in OTHER,"a full-round proposal needs reviewed evidence")
    versions=evidence_hashes(state,refs)
    units=metric(d["units"])
    require((SLOTS<=units<=6000 and units%SLOTS==0) if kind in POSITIVE else units==0,
            "full-round proposal needs a capped six-way budget; classifications reserve zero")
    if reverse["classification"]=="checked_equivalent":
        require(kind in ("equivalent_only","pilot_only","bounded_reduction"),
                "an equivalent formulation requires a separate measured finite reduction or exploratory pilot")
    if kind=="bounded_reduction":
        require(reverse["classification"]!="unresolved","declare the relation of the measured domains")
    record=seal_fields({"id":ident(d["id"]), "anchor":head["id"],"handoff":handoff["id"],
        "handoff_digest":handoff["digest"],"child_digest":handoff["child_digest"],
        "route":handoff["route"],"kind":kind,"reverse":reverse,"measure":measure,
        "dependencies":versions,"residual":text(d["residual"]),"hazard":text(d["hazard"]),
        "units":units,"state":"awaiting_review" if kind in POSITIVE else "not_admitted"})
    rows=[r for key,r in state.items() if key.startswith(prefix(state))]
    require(len(rows)<96,"tractability journal full")
    key=prefix(state)+record["id"]
    require(key not in state,"duplicate tractability id")
    state[key]=record
    return record


def lookup(state,id_):
    k=prefix(state)+ident(id_)
    require(k in state,"unknown tractability card")
    return state[k]


def current(state, handoff, card):
    return handoff["type"]=="committed" and handoff["digest"]==card["handoff_digest"] and all(
        live_review(state,r) and sha(state["m:"+r])==digest for r,digest in card["dependencies"].items())


def approval_status(state,handoff,card,review):
    if not current(state,handoff,card):
        return "stale"
    if card["kind"] not in POSITIVE:
        return "not_admitted"
    if not review:
        return "awaiting_review"
    row=state.get("m:"+ident(review),{})
    expected={"tractability":card["digest"],"handoff":handoff["digest"],"child":card["child_digest"]}
    if (not live_review(state,review) or row.get("kind")!="tractability-review" or
            row.get("status")!="audited" or row.get("scope")!=expected):
        return "awaiting_review"
    decision=row.get("claim")
    if not isinstance(decision,dict) or set(decision)!={"decision","reviewer","independent_of","basis_checked",
        "reverse_checked","scope_checked","limitations"}:
        return "awaiting_review"
    if decision["decision"]=="reject":
        return "rejected"
    if (decision["decision"]!="approve_trial" or
        not all(decision[k] is True for k in ("basis_checked","reverse_checked","scope_checked"))):
        return "awaiting_review"
    if not all(isinstance(decision[k],str) and decision[k].strip() for k in ("reviewer","independent_of","limitations")):
        return "awaiting_review"
    return "eligible_for_bounded_trial"


def ensure_dispatch(state,handoff,d):
    approval=fields(d.get("tractability"),("card","review"))
    card=lookup(state,approval["card"])
    require(approval_status(state,handoff,card,approval["review"])=="eligible_for_bounded_trial",
            "no current tractability approval for this bounded trial")
    cost=d.get("cost_each")
    require(type(cost) is int and 0<SLOTS*cost<=card["units"],"requested run exceeds reviewed HIVE budget")
    return {"card":card["digest"],"review":sha(state["m:"+approval["review"]]),"units":SLOTS*cost,
            "meaning":"admitted for investigation only"}
