"""Six-method portfolio over one locked lemma; the host launches real workers."""
from .. import hive
from ..store import dump, require, sha
from . import contents, named, namespace
from .graph import live_review
from .schema import fields, ident, ids, normalize, statement, text

MODEL = "gpt-6.2-astra"
EFFORT = "ultra"
METHODS = {
    "THEORIA": ("direct", "Derive the conclusion directly. Write numbered inferences, retaining every hypothesis."),
    "GENESIS": ("construction", "Produce a witness or transformation, prove its invariant and termination, and show it meets the exact conclusion."),
    "ANALYSIS": ("descent", "Use a minimal counterexample or induction. State a well-founded measure, class preservation, and the strict decrease."),
    "COMPUTATIO": ("exact_refutation", "Seek an exact counterexample to the locked lemma. Give a witness, every premise check and the exact failed conclusion. A bounded miss is not a proof."),
    "EPISTEME": ("transfer", "Build a new proof via a pinned, relevant theorem. Show each mapped hypothesis and the lift to the exact conclusion."),
    "ELEGCHOS": ("obstruction_dual", "Attack the hardest inference using a tight configuration, obstruction or dual bound. Give a constructive repair or exact blocker; do not assume the old approach."),
}
WRITES = {"attack-open", "attack-submit", "attack-review"}
QUERIES = {"attack-view"}
OUTCOMES = {"proof_draft", "counterexample_draft", "blocked", "inapplicable", "budget_exhausted"}
MAX_ROUNDS = 12


def prefix(s):
    return namespace(s).replace("disc:", "attack:", 1)


def rows(s):
    return {v["id"]: v for k, v in s.items() if k.startswith(prefix(s))}


def get(s, id_, kind):
    v = rows(s).get(ident(id_), {})
    require(v.get("type") == kind, "unknown attack " + kind)
    return v


def text_list(x, n=12):
    require(isinstance(x, list) and len(x) <= n, "too many items")
    return [text(z, 1400) for z in x]


def begin(s, d, id_):
    fields(d, ("id", "expected_head", "lemma", "cost_each", "domain", "approval"),
           ("notes", "previous", "handoff","tractability","admission_receipt"))
    require(s.get("authorized") == 6 and s.get("limit") == 6 and not hive.active(s),
            "six native slots must be explicitly authorized and free")
    require(not any(j["state"] == "CREATED" for j in hive.jobs(s).values()),
            "lead must handle existing queued work before this portfolio")
    approval = fields(d["approval"], ("agents", "model", "effort", "host_can_pin"))
    require(approval == {"agents": 6, "model": MODEL, "effort": EFFORT, "host_can_pin": True},
            "Astra 6.2 Ultra must be explicitly available on all six workers")
    lemma = named(contents(s), d["lemma"], "goal")
    cost = d["cost_each"]
    require(type(cost) is int and 1 <= cost <= 1000 and s["budget"] - s["spent"] >= 6 * cost,
            "insufficient reserved HIVE units for six methods")
    domain = ident(d["domain"])
    portfolios = [r for r in rows(s).values() if r["type"] == "portfolio"]
    require(len(portfolios) < MAX_ROUNDS, "portfolio cap reached")
    before = [r for r in portfolios if r["lemma"] == lemma["id"]]
    notes = text(d.get("notes", "Use only the locked hypotheses."))
    if before:
        previous = get(s, d.get("previous"), "portfolio")
        require(previous["lemma"] == lemma["id"] and "notes" in d and
                all(normalize(r["notes"]) != normalize(notes) for r in before),
                "renewal needs prior same-lemma portfolio and a declared new mathematical change")
        require(all(s["j:" + j]["state"] in {"COMPLETED", "TERMINATED"} for r in before for j in r["jobs"].values()),
                "finish the preceding same-lemma portfolio")
    spec = {k: lemma[k] for k in ("digest", "claim", "quantifiers", "hypotheses", "scope")}
    queue, jobs = {}, {}
    for role, (method, instruction) in METHODS.items():
        job = hive.create(s, {
            "role": role, "goal": lemma["claim"], "domain": domain, "cost": cost,
            "tools": [], "strategy": method + ":" + id_,
            "success": "Return a proof draft, exact counterexample draft, or first unclosed step; no claims by consensus.",
            "stop": "Stop at your host budget or first irreparable blocker; never delegate.",
            "attack": {"portfolio": id_, "method": method, "lemma_lock": spec, "model": MODEL,
                       "effort": EFFORT, "instruction": instruction, "notes": notes,
                       "blind": "Do not give this worker the other workers' reports."}})
        j = hive.transition(s, job, "READY", {})
        queue[role] = {"job": job, "brief": j["brief"]["spec"]["attack"],
                       "budget_units": j["allocation"], "no_delegation": True}
        jobs[role] = job
    return {"type": "portfolio", "lemma": lemma["id"], "lemma_digest": lemma["digest"],
            "notes": notes, "previous": d.get("previous"), "origin_handoff": d.get("handoff"), "admission_receipt": d.get("admission_receipt"), "jobs": jobs, "model": MODEL,
            "effort": EFFORT, "dispatch": queue, "status": "awaiting_native_dispatch"}


def binding(s, job, native, receipt):
    """Require the confirmed model/effort before native RUNNING."""
    spec = job["spec"].get("attack")
    if spec:
        r = fields(receipt, ("model", "effort", "host_receipt"))
        require(r["model"] == spec["model"] and r["effort"] == spec["effort"], "wrong model or effort")
        text(r["host_receipt"], 500)
        p = get(s, spec["portfolio"], "portfolio")
        require(all(other is job or other.get("native") != native
                    for key in p["jobs"].values() for other in [s["j:" + key]]),
                "each method needs a separate native run")


def proof_steps(steps):
    require(isinstance(steps, list) and len(steps) <= 24, "too many proof steps")
    seen = set()
    out = []
    for row in steps:
        fields(row, ("id", "claim", "reason", "deps", "local_assumptions"), ("discharges",))
        key = ident(row["id"])
        depends = ids(row["deps"], 12)
        require(key not in seen and set(depends) <= seen, "steps must reference only earlier steps")
        seen.add(key)
        out.append({"id": key, "claim": text(row["claim"]), "reason": text(row["reason"]),
                    "deps": depends, "local_assumptions": text_list(row["local_assumptions"]),
                    "discharges": text_list(row.get("discharges", []))})
    return out


def blocker(v, steps):
    fields(v, ("first_missing", "reason", "established", "next_check"), ("obligation",))
    have = ids(v["established"], 24)
    require(set(have) <= {x["id"] for x in steps}, "blocker references missing proof steps")
    out = {"first_missing": text(v["first_missing"]), "reason": text(v["reason"]),
           "established": have, "next_check": text(v["next_check"])}
    if "obligation" in v:
        out["obligation"] = statement(v["obligation"])
        require(normalize(out["obligation"]["claim"]) == normalize(out["first_missing"]),
                "a typed blocker must state the same first missing claim")
    return out


def submit(s, d, id_):
    fields(d, ("id", "expected_head", "portfolio", "role", "native", "receipt", "lemma_digest",
               "outcome", "mechanism", "steps", "units"), ("blocker", "counterexample", "tokens"))
    p = get(s, d["portfolio"], "portfolio")
    require(d["lemma_digest"] == p["lemma_digest"], "reply targets a different lemma revision")
    role = d["role"]
    require(isinstance(role, str) and role in p["jobs"], "unknown portfolio role")
    key = p["jobs"][role]
    j = s["j:" + key]
    require(j["state"] in {"RUNNING", "WAITING"} and d["native"] == j.get("native"),
            "worker not confirmed or result already recorded")
    text(d["receipt"], 500)
    out = d["outcome"]
    require(isinstance(out, str) and out in OUTCOMES, "unknown result class")
    mechanism = fields(d["mechanism"], ("invariant", "first_inference", "support"))
    m = {k: text(mechanism[k], 750) for k in ("invariant", "first_inference")}
    m["support"] = ids(mechanism["support"], 12)
    require(all(live_review(s, a) for a in m["support"]), "missing or stale cited memory dependency")
    steps = proof_steps(d["steps"])
    report = {"type": "report", "portfolio": p["id"], "role": role, "job": key,
              "lemma_digest": p["lemma_digest"], "native": d["native"], "outcome": out,
              "mechanism": m, "steps": steps, "support_versions": {a: sha(s["m:" + a]) for a in m["support"]},
              "method_key": sha([normalize(m["invariant"]), normalize(m["first_inference"])]),
              "review_status": "unreviewed"}
    if out == "proof_draft":
        require(steps and "blocker" not in d and "counterexample" not in d, "complete draft requires steps only")
    elif out == "counterexample_draft":
        require("blocker" not in d, "counterexample draft must be complete as submitted")
        c = fields(d.get("counterexample"), ("witness", "premise_checks", "failed_conclusion", "replay"))
        report["counterexample"] = {"witness": text(c["witness"]), "premise_checks": text_list(c["premise_checks"]),
                                    "failed_conclusion": text(c["failed_conclusion"]), "replay": text(c["replay"])}
        require(report["counterexample"]["premise_checks"], "include domain and premise checks")
    else:
        require("counterexample" not in d, "incomplete result cannot assert a counterexample")
        report["blocker"] = blocker(d.get("blocker"), steps)
    report_id = "attack-" + sha([p["lemma_digest"], key, id_])
    record = {"kind": "attack-report", "status": "unverified", "source": key,
              "claim": dict(report), "deps": m["support"], "scope": p["lemma_digest"]}
    require("m:" + report_id not in s, "report already exists")
    s["m:" + report_id] = record
    tok = d.get("tokens")
    require(tok is None or (type(tok) is int and tok >= 0), "tokens must be observed or null")
    hive.transition(s, key, "COMPLETED", {"result": report_id, "receipt": d["receipt"],
                                         "units": d["units"], "tokens": tok})
    report["memory"] = report_id
    return report


def current_report(s, report):
    memory = s.get("m:" + report["memory"], {})
    return bool(memory.get("status") == "unverified" and memory.get("source") == report["job"] and
                memory.get("claim") == {k: v for k, v in report.items() if k not in {"id", "memory"}} and
                all(live_review(s, ref) and sha(s["m:" + ref]) == digest
                    for ref, digest in report["support_versions"].items()))


def adjudicate(s, d):
    fields(d, ("id", "expected_head", "report", "reviewer", "artifact_digest", "review_receipt"))
    report = get(s, d["report"], "report")
    require(current_report(s, report) and sha(report) == d["artifact_digest"], "stale or different report")
    reviewer = text(d["reviewer"], 160)
    require(reviewer != report["native"], "self-review not allowed")
    ref = ident(d["review_receipt"])
    r = s.get("m:" + ref, {})
    locked = {"artifact": sha(report), "lemma": report["lemma_digest"], "scope": "exact_locked_lemma"}
    require(live_review(s, ref) and r.get("status") == "audited" and
            r.get("kind") == "attack-audit" and r.get("scope") == locked, "review must bind exact report and lemma")
    claim = fields(r["claim"], ("reviewer", "verdict", "independent_check", "checks", "shared_support", "open"),
                   ("mapped_scope",))
    require(claim["reviewer"] == reviewer, "reviewer does not match receipt")
    text(claim["independent_check"])
    shared = ids(claim["shared_support"], 12)
    opened = text_list(claim["open"])
    verdict = claim["verdict"]
    require(verdict in {"supports_proof", "supports_refutation", "partial", "reject", "hold"}, "unknown verdict")
    checks = fields(claim["checks"], ("statement", "assumptions", "dependencies", "decisive_step", "witness"),
                    ("conclusion_failure",))
    require(all(isinstance(x, str) and x in {"pass", "fail", "not_applicable", "unknown"} for x in checks.values()),
            "invalid review check")
    if verdict in {"supports_proof", "supports_refutation"}:
        require(all(checks[k] == "pass" for k in ("statement", "assumptions", "dependencies", "decisive_step"))
                and not opened and "mapped_scope" not in claim,
                "a completion verdict needs exact scope and no unresolved obligation")
        if verdict == "supports_refutation":
            require(report["outcome"] == "counterexample_draft" and checks["witness"] == "pass" and
                    checks.get("conclusion_failure") == "pass", "refutation must check legal witness and failure")
        else:
            require(report["outcome"] == "proof_draft" and checks["witness"] in {"pass", "not_applicable"},
                    "proof support needs a complete proof draft and applicable witness obligations")
    if verdict == "partial":
        require(opened, "identify the exact remaining obligation")
    require(not any(v.get("receipt") == ref for v in rows(s).values()), "review receipt already consumed")
    return {"type": "review", "report": report["id"], "report_hash": sha(report),
            "lemma_digest": report["lemma_digest"], "reviewer": reviewer, "verdict": verdict,
            "receipt": ref, "review_version": sha(r), "shared_support": shared, "open": opened}


def view(s, d):
    fields(d, ("portfolio",))
    p = get(s, d["portfolio"], "portfolio")
    all_rows = rows(s)
    portfolio_reports = {k: v for k, v in all_rows.items() if v["type"] == "report" and
                         v["portfolio"] == p["id"]}
    valid_reviews, stale = [], []
    for v in all_rows.values():
        if v["type"] != "review" or v["lemma_digest"] != p["lemma_digest"]:
            continue
        r = all_rows[v["report"]]
        if (current_report(s, r) and sha(r) == v["report_hash"] and live_review(s, v["receipt"])
                and sha(s["m:" + v["receipt"]]) == v["review_version"]):
            valid_reviews.append(v)
        else:
            stale.append(v["id"])
    positive = [v["id"] for v in valid_reviews if v["verdict"] == "supports_proof"]
    negative = [v["id"] for v in valid_reviews if v["verdict"] == "supports_refutation"]
    jobs = {role: {"state": s["j:" + key]["state"], "units": s["j:" + key]["spent"],
                   "tokens": s["j:" + key].get("tokens")} for role, key in p["jobs"].items()}
    states = {"COMPLETED", "TERMINATED"}
    method_clusters, blocker_clusters = {}, {}
    for v in sorted(portfolio_reports.values(), key=lambda x: x["id"]):
        method_clusters.setdefault(v["method_key"], []).append(v["id"])
        if "blocker" in v:
            b = normalize(v["blocker"]["first_missing"])
            blocker_clusters.setdefault(b, []).append(v["id"])
    status = ("quarantine_conflict" if positive and negative else
              "reviewed_support_not_promoted" if positive or negative else
              "collecting" if any(j["state"] not in states for j in jobs.values()) else
              "review_needed" if any(v["outcome"] in {"proof_draft", "counterexample_draft"}
                                     for v in portfolio_reports.values()) else
              "open_with_blockers")
    return {"portfolio": p["id"], "lemma": p["lemma"], "lemma_digest": p["lemma_digest"],
            "status": status, "jobs": jobs, "reports": portfolio_reports,
            "method_clusters": method_clusters, "blocker_clusters": blocker_clusters,
            "proof_support": positive, "refutation_support": negative, "stale_reviews": stale,
            "promotion_eligible_for_external_review": bool(positive) != bool(negative),
            "closes_mission": False, "automatic_merge": False}


def execute(s, op, d, head):
    require(s.get("target"), "lock mission target first")
    if op == "attack-view":
        return view(s, d)
    require(s["status"] == "active" and isinstance(d, dict) and len(dump(d).encode()) <= 72_000,
            "active mission and bounded report required")
    require(d.get("expected_head") == head["id"], "stale attack write")
    id_ = ident(d.get("id"))
    current = rows(s)
    require(id_ not in current and len(current) < 192, "duplicate or full attack journal")
    if op == "attack-open":
        obj = begin(s, d, id_)
    elif op == "attack-submit":
        obj = submit(s, d, id_)
    elif op == "attack-review":
        obj = adjudicate(s, d)
    else:
        raise ValueError("unknown attack command")
    s[prefix(s) + id_] = {"id": id_, **obj}
    return s[prefix(s) + id_]
