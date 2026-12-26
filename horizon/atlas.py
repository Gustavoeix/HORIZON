"""Conjecture-specific AND/OR research plans with replayed native evidence."""
from itertools import combinations
from time import perf_counter

from frontier.forge import engine, schedule54
from frontier.forge.ir import digest
from frontier.forge.potential import KIND, parse
from .lens import FACETS, match, reading_plan


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bounded(value, lo, hi):
    require(type(value) is int and lo <= value <= hi, f"expected integer in [{lo}, {hi}]")
    return value


def line(value):
    require(type(value) is str and 0 < len(value.strip()) <= 4000, "expected nonempty text")
    return value


def family(target):
    """Try cheap restrictions first. A transferred witness must survive full replay."""
    n, degree, branches = parse(target)
    # deg(P∘T−P) ≤ d max(1,deg T). A smaller trial degree cannot
    # yield a positive transfer. Always retain the original degree for refutations.
    from frontier.forge.potential import sparse
    # One coordinate and a small basis rarely amortize a second verification.
    if n == 1 or len(branches) == 1:
        return
    floor = 1
    for branch in branches:
        growth = max([1]+[sum(a) for f in branch["next"] for a in sparse(f)])
        required = max((sum(a) for a in sparse(branch["cost"])), default=0)
        floor = max(floor, (required+growth-1)//growth)
    for size in range(1, len(branches)+1):
        for ids in combinations(range(len(branches)), size):
            for d in range(min(floor, degree), degree+1):
                p = dict(kind=KIND, degree=d, branches=[branches[i] for i in ids])
                if p != target:
                    yield dict(id="slice_"+"_".join(map(str, ids))+f"_d{d}",
                               problem=p, cost=size*d, indices=ids,
                               statement=f"Common potential for branches {ids} through degree {d}")


def conflict(target):
    """Two identical transitions with unequal costs give a two-row dual witness."""
    from frontier.forge.potential import sparse
    branches = target["branches"]
    for i,j in combinations(range(len(branches)), 2):
        left,right = branches[i],branches[j]
        if list(map(sparse,left["next"])) != list(map(sparse,right["next"])):
            continue
        a,b = sparse(left["cost"]),sparse(right["cost"])
        for e in sorted(a.keys() | b.keys()):
            if a.get(e,0) != b.get(e,0):
                sig = digest(target)
                return dict(kind=engine.EXPLORE_TAG, problem=sig, receipt=dict(
                    contract=sig, obstruction=[[i,1,1,*e],[j,-1,1,*e]]))


def transfer(target, ids, cert):
    inner = dict(cert["receipt"], contract=digest(target))
    if "obstruction" in inner:
        inner["obstruction"] = [[ids[i], *row] for i, *row in inner["obstruction"]]
    proposed = dict(cert, receipt=inner, problem=digest(target))
    verdict = engine.verify(target, proposed)
    if verdict.get("accepted") is True:
        return proposed, verdict
    return None, verdict


def plan(q):
    line(q.get("conjecture"))
    nodes, closure, records = {}, {}, {}
    routes = q.get("routes", [])
    require(type(routes) is list and len(routes) <= 256, "invalid routes")
    hypotheses = q.get("hypotheses", [])
    require(type(hypotheses) is list and len(hypotheses) <= 512, "invalid hypotheses")
    target = q.get("target")
    require(target is None or type(target) is dict and "kind" in target, "invalid target")
    # A conjunction has a native return bridge. Preserve duplicate children
    # in the target but schedule each distinct contract only once.
    if target and target.get("kind") == "all_of" and q.get("policy") != "direct":
        parts = engine._parts(target)
        unique = {digest(part):part for part in parts}
        children = [dict(id=f"child_{i}", problem=part) for i,part in enumerate(unique.values())]
        routes = routes + [[h["id"] for h in children]]
        hypotheses = hypotheses + children
    generated = []
    if target and target.get("kind") == KIND:
        parse(target)
        if q.get("policy") != "direct":
            generated = list(family(target))
    for i, h in enumerate(hypotheses + generated):
        require(type(h) is dict and not set(h)-{"id","problem","requires","statement","cost",
                "chance","experiment","facet","indices"}, "invalid hypothesis fields")
        key = line(h.get("id"))
        require(key not in nodes and len(key) <= 96 and key != "target", "duplicate or reserved id")
        require(i >= len(hypotheses) or "indices" not in h, "reserved slice metadata")
        needs = h.get("requires", [])
        require(type(needs) is list and all(x in nodes for x in needs), "requires must reference earlier IDs")
        require(h.get("facet", "literature") in FACETS, "unknown facet")
        bounded(h.get("cost", 1), 1, 100000)
        bounded(h.get("chance", 50), 1, 100)
        if "problem" in h:
            require(type(h["problem"]) is dict and "kind" in h["problem"], "typed problem required")
        else:
            line(h.get("statement"))
        exp = h.get("experiment")
        if exp is not None:
            require(type(exp) is dict and set(exp) == {"protocol","observations"}, "expected experiment record")
            line(exp["protocol"])
            line(exp["observations"])
        closure[key] = {key}.union(*(closure[x] for x in needs))
        nodes[key] = h
        records[key] = dict(status="experimental" if exp else "conjectural",
                            basis="reported only" if exp else "unverified")
    paths = []
    for route in routes:
        require(type(route) is list and route and all(k in nodes for k in route), "invalid route")
        path = frozenset().union(*(closure[k] for k in route))
        if path not in paths:
            paths.append(path)
    for h in generated:
        paths.append(frozenset([h["id"]]))
    if target:
        nodes["target"] = dict(id="target", problem=target, cost=q.get("direct_cost", 10))
        bounded(nodes["target"]["cost"], 1, 100000)
        paths.append(frozenset(["target"]))
        records["target"] = dict(status="conjectural", basis="unverified")
    return nodes, paths, records, len(generated)


def dossier(q, nodes, paths):
    sources = q.get("sources", [])
    require(type(sources) is list and len(sources) <= 500, "invalid sources")
    seen, linked = set(), []
    relevant = set().union(*paths)
    for s in sources:
        require(type(s) is dict and s.get("facet") in FACETS, "source needs a research facet")
        url = line(s.get("url"))
        line(s.get("note"))
        ids = s.get("links")
        require(type(ids) is list and ids and all(x in nodes for x in ids), "source needs valid links")
        tag = url, s["facet"], tuple(sorted(ids)), s["note"]
        if tag not in seen and relevant.intersection(ids):
            linked.append(s)
            seen.add(tag)
    return dict(leads=match(q.get("catalog", []), nodes, relevant, q["conjecture"]),
                sources=linked, omitted=len(sources)-len(linked),
                uncovered=[f for f in FACETS if not any(s["facet"] == f for s in linked)])


def run(q):
    if isinstance(q.get("target"),dict) and q["target"].get("kind")=="avoidance_density":
        from .prism.patterns import density_study
        return density_study(q)
    if isinstance(q.get("target"),dict) and q["target"].get("kind")=="infinite_avoidance":
        from .prism.patterns import study
        return study(q)
    start = perf_counter()
    require(not set(q)-{"documents","articles","papers","lemma_limit","reading_budget","catalog","conjecture","target","routes","hypotheses","sources","budget","policy",
                        "attempts","patience","direct_cost","per_check","evidence"}, "unknown ATLAS field")
    nodes, paths, records, generated = plan(q)
    literature = dossier(q, nodes, paths)
    remaining = budget = bounded(q.get("budget", 10000), 0, 1000000)
    cap = bounded(q.get("per_check", 1000), 1, 100000)
    patience = bounded(q.get("patience", 3), 1, 512)
    attempts = bounded(q.get("attempts", 12), 0, 512)
    policy = q.get("policy", "gain")
    require(policy in ("gain","declared","direct"), "invalid policy")
    evidence = q.get("evidence", {})
    require(type(evidence) is dict, "expected certificate map")
    tested_directions = 0
    if attempts and policy != "direct" and ("papers" in q or
            (q.get("target") or {}).get("kind") in ("quadratic_nonnegative","quadratic_sharp")):
        from .reading import read
        allowance = min(remaining//2, bounded(q.get("reading_budget", 2000), 0, 100000))
        study = read(q.get("papers", []), q.get("target"), allowance,
                     bounded(q.get("lemma_limit",4),0,16))
        literature["study"] = study
        tested_directions = study.get("directions_tested", 0)
        study["summary"] = dict(
            distinct_operators=sum(o["status"]=="proved" for o in study["operators"].values()),
            negative_examples=sum(o["status"]=="refuted" for o in study["operators"].values()),
            generated_directions=study.get("directions_tested",0),
            sharp_positive_bounds=len(study["lemmas"]),
            obstacles=len(study["obstacles"]),
            verified_composition="composed" in study)
        remaining -= study["spent"]
        if (q.get("target") or {}).get("kind") == "quadratic_nonnegative":
            candidate = study.get("compressed") or study.get("composed")
            if candidate:
                evidence = {**evidence, digest(q["target"]):candidate}
    if attempts and policy != "direct" and (q.get("target") or {}).get("kind")=="relational_consequence":
        from .prism.theory import investigate
        allowance = min(remaining//2, bounded(q.get("reading_budget",50000),0,100000))
        if allowance:
            theory = investigate(q["target"], articles=q.get("articles"), budget=allowance,
                                 limit=bounded(q.get("lemma_limit",6),0,16))
            literature["theory"] = theory
            remaining -= theory["spent"]
            tested_directions += len(theory["generated"])
            if theory["certificate"]:
                evidence = {**evidence,digest(q["target"]):theory["certificate"]}
    if attempts and policy!="direct" and (q.get("target") or {}).get("kind")=="first_order_consequence":
        from .prism.bridges import investigate
        allowance = min(remaining-2,bounded(q.get("reading_budget",100000),0,500000))
        if allowance>0:
            inquiry = investigate(q["target"],documents=q.get("documents"),budget=allowance,
                                  limit=bounded(q.get("lemma_limit",12),0,256))
            literature["bridges"] = inquiry
            remaining -= inquiry["work"]
            tested_directions += len(inquiry["invented"])
            if inquiry["certificate"]:
                evidence = {**evidence,digest(q["target"]):inquiry["certificate"]}
    trace, tried, cache = [], set(), {}
    stale = 0
    costs = {k: h.get("cost", 1) for k,h in nodes.items()}
    hashes = {k:digest(h["problem"]) for k,h in nodes.items() if "problem" in h}
    aliases = {}
    for k, sig in hashes.items():
        aliases.setdefault(sig, set()).add(k)
    # Slice certificates help only through successful replay on the original target.
    original = paths[:len(paths)-generated-int("target" in nodes)]

    def frontier():
        proved = {k for k,v in records.items() if v["status"] == "proved"}
        dead = {k for k,v in records.items() if v["status"] == "refuted"}
        viable = [path-proved for path in original if not path & dead]
        # A superset cannot win while a subset is live. Recompute after each step.
        minimal = []
        for path in sorted(viable, key=len):
            if not any(other <= path for other in minimal):
                minimal.append(path)
        return minimal

    def measure(live):
        return min((sum(costs[k] for k in path) for path in live), default=None)

    shortcut = None
    if policy == "gain" and q.get("target", {}).get("kind") == KIND:
        shortcut = conflict(q["target"])
    children = set()
    if "target" in nodes and q["target"].get("kind") == "all_of" and policy != "direct":
        children = {digest(p) for p in engine._parts(q["target"])}
    failed_transfer = False
    reason = "attempt_limit"
    for _ in range(attempts):
        live = frontier()
        if records.get("target", {}).get("status") in ("proved","refuted"):
            reason = "target_replayed"
            break
        if children and any(records[k]["status"] == "refuted" for k in nodes
                            if hashes.get(k) in children):
            reason = "refuted_child"
            break
        if not live and "target" not in nodes:
            reason = "no_live_route"
            break
        if any(not path for path in live) and "target" not in nodes:
            reason = "conditional_route_ready"
            break
        if remaining < 2:
            reason = "budget"
            break
        best = measure(live)
        candidates = []
        for k,h in nodes.items():
            if k not in hashes or hashes[k] in tried or records[k]["status"] in ("proved","refuted"):
                continue
            if children and k == "target" and not children <= cache.keys():
                continue
            if remaining < 3 and hashes[k] not in evidence:
                continue
            if failed_transfer and "indices" in h:
                continue
            if policy == "direct" and k != "target":
                continue
            if any(records[x]["status"] != "proved" for x in h.get("requires", [])):
                continue
            related = [p for p in live if p & aliases[hashes[k]]]
            if not related and k != "target" and "indices" not in h:
                continue
            if stale >= patience and k != "target":
                continue
            chance = h.get("chance", 50)
            if related:
                after = measure([p-aliases[hashes[k]] for p in live])
                value = chance*(best-after) + (100-chance)*len(related)/len(live)
            else:
                value = chance
            score = value / costs[k]
            if k == "target" and shortcut:
                score += 1e10
            if hashes[k] in evidence:
                score += 1e12
            candidates.append((score,k))
        if not candidates and remaining < 3:
            reason = "budget"
            break
        if not candidates:
            reason = "plateau" if stale >= patience else "no_executable_step"
            break
        score,k = candidates[0] if policy == "declared" else max(candidates,key=lambda pair:pair[0])
        sig, h = hashes[k], nodes[k]
        tried.add(sig)
        job = dict(id="check", problem=h["problem"], budget=cap)
        if children and k == "target":
            job["certificate"] = dict(kind="conjunction", children={s:cache[s] for s in children})
        elif sig in evidence:
            job["certificate"] = evidence[sig]
        constructed = k == "target" and bool(shortcut) and sig not in evidence
        if constructed:
            job["certificate"] = shortcut
            remaining -= 1
        report = schedule54.run(dict(jobs=[job], budget=remaining))
        charged = report["metrics"]["logical_charged"]
        remaining -= charged
        result = report["results"]["check"]
        status = result["status"]
        item = dict(id=k, outcome=status, charged=charged+int(constructed), prior_cost=best,
                    score=round(score, 4), replay=sig in evidence, conflict=constructed)
        if status in ("proved","refuted"):
            cert = cache[sig] = result["certificate"]
            for alias in aliases[sig]:
                records[alias] = dict(status=status, basis=sig)
            if "indices" in h and remaining:
                remaining -= 1
                item["charged"] += 1
                proof, verdict = transfer(q["target"], h["indices"], cert)
                item["transfer"] = proof is not None
                failed_transfer = not proof
                if proof:
                    target_sig = hashes["target"]
                    cache[target_sig] = proof
                    records["target"] = dict(status="proved" if verdict["polarity"]=="proof" else "refuted",
                                             basis=target_sig)
        new = frontier()
        now = measure(new)
        decrease = best-now if best is not None and now is not None else None
        item.update(remaining_cost=now, cost_drop=decrease, routes_pruned=len(live)-len(new))
        trace.append(item)
        stale = 0 if (decrease or 0)>0 or len(new)<len(live) else stale+1
    live = frontier()
    target_status = records.get("target", {}).get("status", "conjectural")
    if target_status in ("proved","refuted"):
        reason = "target_replayed"
    required = sorted(set.intersection(*(set(p) for p in live))) if live else []
    literature["agenda"] = reading_plan(q["conjecture"],literature["uncovered"],required)
    return dict(conjecture=q["conjecture"], target_status=target_status, records=records,
                hypotheses=nodes, evidence=cache, trace=trace, stop=reason,
                literature=literature, generated=generated+len(children)+tested_directions, spent=budget-remaining,
                conditional_ready=any(not p for p in live), remaining_cost=measure(live),
                open_routes=[sorted(p) for p in live],
                unavoidable=required,
                elapsed_ms=int(1000*(perf_counter()-start)),
                scope="Only exact typed contracts are certified. Routes, experiment reports, literature and cost estimates are advisory.")


def dispatch(request, root):
    """Store optional private snapshots by conjecture, rechecking every reused witness."""
    import json
    import sqlite3
    from pathlib import Path
    from frontier.forge_runtime import _call, _bounded

    q = dict(request)
    learn, evaluation = q.pop("learn", False), q.pop("evaluation", False)
    require(type(learn) is bool and type(evaluation) is bool and not (learn and evaluation),
            "learning and evaluation are exclusive")
    seconds = bounded(q.pop("seconds", 20), 1, 120)
    _bounded(q)
    key = digest([line(q.get("conjecture")), q.get("target")])
    if not learn:
        return _call("atlas", q, seconds)
    folder = Path(root)
    folder.mkdir(exist_ok=True, parents=True)
    from contextlib import closing
    with closing(sqlite3.connect(folder/"atlas.sqlite")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, topic TEXT, data TEXT)")
        row = db.execute("SELECT data FROM snapshots WHERE topic=? ORDER BY rowid DESC LIMIT 1", (key,)).fetchone()
        if row:
            earlier = json.loads(row[0])["report"]["evidence"]
            q["evidence"] = {**earlier, **q.get("evidence", {})}
        _bounded(q)
        result = _call("atlas", q, seconds)
        if "evidence" in result:
            packet = {"request": {k:v for k,v in q.items() if k!="evidence"}, "report": result}
            encoded = json.dumps(packet, sort_keys=True)
            from hashlib import sha256
            identity = sha256(encoded.encode()).hexdigest()
            db.execute("INSERT OR IGNORE INTO snapshots VALUES (?,?,?)", (identity,key,encoded))
            result["snapshot"] = identity
        return result


def show(request, root):
    """Historical snapshots are for inspection only. Admission requires a fresh replay."""
    import json
    import sqlite3
    from pathlib import Path
    from contextlib import closing
    require(set(request) == {"snapshot"}, "expected snapshot")
    key = line(request["snapshot"])
    path = (Path(root)/"atlas.sqlite").resolve()
    if path.is_file():
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
            row = db.execute("SELECT data FROM snapshots WHERE id=?", (key,)).fetchone()
            if row:
                from hashlib import sha256
                require(sha256(row[0].encode()).hexdigest() == key, "snapshot digest mismatch")
                return {"historical":True, **json.loads(row[0])}
    raise ValueError("unknown snapshot")


def transfer_plan(source, certificate, target):
    """Explicit opt-in reuse of an ordered rule set. Return a proposal only."""
    from .prism import verify
    from .prism.structural import parse as parse_structural
    if (source.get("kind")!="shared_horn_proof" or target.get("kind")!="shared_horn_proof"
            or not verify(source,certificate)["accepted"]):
        raise ValueError("a checked source derivation is required")
    old=parse_structural(source)[2]
    new=parse_structural(target)[2]
    steps=certificate["receipt"]["steps"]
    if any(old[i]!=new.get(i) for i in steps):
        raise ValueError("event definition changed")
    return {**target,"proposal":list(steps)}


class PartitionSeries:
    """Opt-in, in-memory ATLAS series. Only checked publications advance it."""

    def __init__(self, budget=10000):
        self._budget = bounded(budget, 1, engine.MAX_BUDGET)
        self._state = None

    def advance(self, problem):
        """Replay a full original packet. Extend the previous term prefix only."""
        from .prism.structural import compile_proof
        require(problem.get("kind") == "factor_product", "expected a partition product")
        return compile_proof(problem, self._budget, series=self)

    @property
    def revisions(self):
        return () if self._state is None else tuple(e.key for e in self._state.library)
