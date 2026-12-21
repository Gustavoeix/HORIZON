"""External host capability, never inferred from problem data."""


def schedule(host, tasks, consent, limit):
    n = len(tasks)
    if not n:
        return []
    if (
        n not in (4, 6)
        or n != consent
        or host is None
        or host.capacity < n
        or not host.no_delegation
    ):
        raise PermissionError("native authorization and capacity required")
    handles = []
    try:
        for task in tasks:
            handles.append(host.spawn(task, budget=limit // n, delegate=False))
        from logos.morphe import key

        answers = {}
        for h in handles:
            a = host.receive(h)
            answers[key(a)] = a
        return list(answers.values())
    finally:
        for h in handles:
            host.close(h)


def coordinate(host, state, consent, limit, audit):
    """Share only an immutable request. Contradictory accepted results require review."""
    from logos.morphe import wire, key

    if consent not in (0, 4, 6):
        raise PermissionError("agent count")
    roles = [
        "deduction",
        "counterexample",
        "algebra",
        "review",
        "abstraction",
        "construction",
    ]
    tasks = [dict(role=r, request=wire(state)) for r in roles[:consent]]
    answers = schedule(host, tasks, consent, limit)
    checked = [a for a in answers if audit(state, a)]
    verdicts = {a["status"] for a in checked}
    return dict(
        status="conflict" if {"proved", "refuted"} <= verdicts else "review",
        evidence=checked,
        discarded=len(answers) - len(checked),
    )


def _forge_scopes(problem):
    """Only original obligations or literal conjuncts/operands (with original ambient hypotheses)."""
    from .forge.ir import digest
    scopes, work = {}, [problem]
    while work:
        p = work.pop()
        k = digest(p)
        if k in scopes:
            continue
        if type(p) is not dict or len(scopes) >= 128:
            raise ValueError("too many scopes or invalid problem")
        scopes[k] = p
        if p.get("kind") == "all_of" and type(p.get("goals")) is list:
            work.extend(p["goals"])
        elif isinstance(p.get("target"), dict) and "objects" in p:
            t = p["target"]
            if t.get("type") == "all_of" and type(t.get("targets")) is list:
                work.extend(dict(p, target=g) for g in t["targets"])
            elif t.get("type") == "compare_exact":
                for s in ("left", "right"):
                    if type(t.get(s)) is dict and isinstance(t[s].get("query"),dict):
                        work.append(dict(p, target=t[s]["query"]))
    return scopes


def _admit_delta(scopes, root_scope, proposals, known, verify):
    from .forge.ir import digest
    added, seen, failed = {}, set(), 0
    for p in proposals:
        if (type(p) is not dict or set(p) != {"scope","certificate"} or
                type(p["scope"]) is not str or p["scope"] not in scopes or
                type(p["certificate"]) is not dict):
            failed += 1
            continue
        sig = digest(p)
        if sig in seen:
            continue
        seen.add(sig)
        v = verify(scopes[p["scope"]], p["certificate"])
        if not isinstance(v,dict) or v.get("accepted") is not True:
            failed += 1
            continue
        row = {"mission_scope":root_scope, **p, "polarity":v.get("polarity", "certificate")}
        ref = digest(row)
        if ref not in known:
            added[ref] = row
    return {"new_evidence":added, "rejected":failed}


def _input(d):
    from .forge.ir import wire
    if len(wire(d)) > 256000:
        raise ValueError("evidence exchange exceeds packet boundary")
    if type(d.get("forge")) is not dict:
        raise ValueError("expected the original structured problem")


def forge_delta(d, root):
    """Manual host transport: verify packet and transmit content not already known.
    'known' only suppresses duplicate delivery; it cannot assert a premise.
    Neither this command nor any user-supplied JSON launches a subagent.
    """
    from .harness import invoke
    from .forge.ir import digest
    import re
    _input(d)
    if set(d) - {"forge","known","proposals","seconds"}:
        raise ValueError("unexpected evidence field")
    ps = d.get("proposals", [])
    known = d.get("known", [])
    if (type(ps) is not list or len(ps)>12 or type(known) is not list or len(known)>128 or
        any(type(k) is not str or re.fullmatch("[0-9a-f]{64}", k) is None for k in known)):
        raise ValueError("provide bounded candidate evidence and known references")
    # One bounded verification *per unique proposal*, capped independently of the host.
    seconds=d.get("seconds",3)
    if type(seconds) is not int or not 1<=seconds<=5:
        raise ValueError("per-replay seconds must be 1..5")
    scopes = _forge_scopes(d["forge"])
    k = digest(d["forge"])
    return {"scope":k, "admissible_scopes":list(scopes), "agents":0, "host_calls":0,
            **_admit_delta(scopes,k,ps,set(known),lambda goal,c:
                invoke("FRONTIER VERIFY", {"forge":goal,"certificate":c,"seconds":seconds},root))}


def native_forge(host, problem, consent, work, *, root=".frontier"):
    """Trusted host API only. JSON never supplies callbacks or permissions.
    The host grants read access to immutable mathematical blobs by digest.
    It enforces inference budgets; this method does not manufacture receipts.
    """
    from .forge.ir import digest
    from .harness import invoke
    _input({"forge":problem})
    if type(consent) is not int or consent not in (0,4,6) or type(work) is not int or not 1<=work<=100000:
        raise ValueError("explicit zero/four/six consent and bounded work required")
    scopes = _forge_scopes(problem)
    key = digest(problem)
    if not consent:
        return {"status":"local","agents":0,"scope":key}
    if (work<consent or host is None or getattr(host,"capacity",0)<consent or
        getattr(host,"no_delegation",False) is not True or
        tuple(getattr(host,"model_profile",())) != ("gpt-6.2-astra","ultra") or
        not all(callable(getattr(host,k,None)) for k in ("put_math_blob","share_delta","spawn","receive","close"))):
        raise PermissionError("a trusted, authorized host with the selected profile and shared immutable blobs is required")
    roles=("direct construction","counterexample","reformulation","independent audit","analogy","auxiliary lemma")
    host.put_math_blob(key, problem)
    handles, known, checked = [], set(), set()
    rejected=0
    try:
        for i in range(consent):
            q,r=divmod(work,consent)
            handles.append(host.spawn({"role":roles[i],"scope":key},
                                      budget=q+int(i<r),delegate=False))
        pending=list(handles)
        while pending:
            h=pending.pop(0)
            reply=host.receive(h)
            try:
                if type(reply) is not dict or set(reply)!={"scope","certificate"}:
                    raise ValueError("candidate only")
                _input({"forge":problem,"proposal":reply})
                fingerprint=digest(reply)
            except (ValueError, TypeError, RecursionError, OverflowError):
                rejected+=1
                continue
            if fingerprint in checked:
                continue
            checked.add(fingerprint)
            batch=_admit_delta(scopes,key,[reply],known,lambda goal,c:
                invoke("FRONTIER VERIFY", {"forge":goal,"certificate":c,"seconds":3},root))
            rejected += batch["rejected"]
            for ref,row in batch["new_evidence"].items():
                host.put_math_blob(ref,row); known.add(ref)
                for waiting in pending:
                    host.share_delta(waiting,ref)
    finally:
        for h in handles:
            host.close(h)
    return {"status":"review","agents":consent,"scope":key,"verified_evidence":sorted(known),
            "rejected":rejected,"assigned_work":work,"host_tokens":None}
