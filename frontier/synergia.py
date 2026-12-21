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
