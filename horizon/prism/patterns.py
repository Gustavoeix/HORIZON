"""Compile quantified progression problems and minimize forcing families."""
import re
from frontier.forge import engine
from frontier.forge.infinite import KIND, parse
from frontier.forge.logic import need


def translate_progression(text):
    match = re.fullmatch(
        r"(?:Theorem: )?Does a ([2-8])-coloring of N avoid all monochromatic "
        r"([2-9]|[1-9][0-9])-term arithmetic progressions with differences ([1-9][0-9]?(?:, *[1-9][0-9]?)*)\?",
        text.strip(), re.I)
    if not match:
        match = re.fullmatch(
            r"(?:Teorema: )?Existe uma coloração de N com ([2-8]) cores que evita todas as "
            r"progressões aritméticas monocromáticas de ([2-9]|[1-9][0-9]) termos com razões "
            r"([1-9][0-9]?(?:, *[1-9][0-9]?)*)\?", text.strip(), re.I)
    if not match:
        return None
    colors, length = map(int, match.groups()[:2])
    steps = sorted(set(map(int,match[3].split(","))))
    if len(steps)*colors>128 or max(steps)*(length-1)>=128:
        return None
    patterns = [("?"*(step-1)).join(str(color)*length)
                for step in steps for color in range(colors)]
    if sum(map(len,patterns))>2048:
        return None
    return dict(kind=KIND,colors=colors,patterns=patterns)


def study(q):
    need(set(q)<={"conjecture","target","budget","attempts","lemma_limit"})
    target = q["target"]
    _, patterns = parse(target)
    balance = budget = q.get("budget",100000)
    limit = q.get("attempts",q.get("lemma_limit",32))
    need(type(limit) is int and 0<=limit<=129 and type(budget) is int and 0<=budget<=1000000)
    trials = []
    core = list(dict.fromkeys(patterns))
    necessary = {}

    def test(words):
        nonlocal balance
        if len(trials)>=limit or not balance:
            return None
        problem = dict(target,patterns=words)
        result = engine.research(problem,budget=balance,evaluation=True)
        balance -= result["work"]
        trials.append(dict(problem=problem,certificate=result["certificate"],status=result["status"],
                           search=result["work"],replay=(result.get("replay") or {}).get("work",0)))
        return result

    initial = test(patterns)
    report = dict(conjecture=q.get("conjecture"),trials=trials,
                  status=initial["status"] if initial else "open")
    if initial and initial["status"]=="refuted":
        # Removing a constraint weakens the system. An earlier periodic
        # counterexample remains valid after subsequent successful deletions.
        for word in sorted(core,key=len,reverse=True):
            subset = [s for s in core if s!=word]
            result = test(subset)
            if not result:
                break
            if result["status"]=="refuted":
                core = subset
            elif result["status"]=="verified":
                necessary[word] = len(trials)-1
        forcing_trial = next(i for i,t in enumerate(trials)
                             if t["status"]=="refuted" and set(t["problem"]["patterns"])==set(core))
        report.update(forcing_trial=forcing_trial,forcing_patterns=core,necessity_trials=necessary,
                      inclusion_minimal=set(core)==set(necessary),
                      transfer="For every positive stride, restrict the coloring to a residue class. The same family is forced at that stride.")
    report.update(search_work=budget-balance,replay_work=sum(t["replay"] for t in trials))
    return report


def density_study(q):
    """A relaxed upper bound and the original witness certify redundancy."""
    from frontier.forge.density import patterns
    need(set(q)<={"conjecture","target","budget","attempts"})
    target = q["target"]
    patterns(target)
    budget = remaining = q.get("budget",100000)
    cap = q.get("attempts",16)
    need(type(cap) is int and 0<=cap<=129 and type(budget) is int and 0<=budget<=1000000)
    trials = []
    core = target["shapes"]
    best = extension = None
    necessary = []
    for removed in [None]+sorted(core,key=lambda s:s[-1],reverse=True):
        if len(trials)>=cap or not remaining:
            break
        subset = core if removed is None else [s for s in core if s!=removed]
        problem = dict(target,shapes=subset)
        result = engine.research(problem,budget=remaining,evaluation=True)
        remaining -= result["work"]
        trials.append(dict(problem=problem,certificate=result["certificate"],status=result["status"],
                           work=result["work"],removed=removed))
        if result["status"]!="verified":
            if removed is None:
                break
            continue
        rate = result["replay"]["density"]
        if best is None:
            best = rate
            extension = result["replay"].get("additional_forbidden_triples")
        elif rate==best:
            core = subset
        else:
            necessary.append(removed)
    return dict(status="verified" if best else "open",density=best,trials=trials,additional_forbidden_triples=extension,
                reduced_shapes=core if best else None,work=budget-remaining,
                inclusion_minimal=bool(best) and all(s in necessary for s in core))
