"""Replayable mixed proof search with branch-local typed declarations."""

import heapq
import json
from functools import lru_cache
from itertools import islice

from .goal_distance import scorer
from .morphe import State, free, key, sort, subst, term, wire

_MAX_NODES = 1024
_MAX_FRAMES = 24
_MAX_BRIDGES = 6
_MAX_CONDITIONS = 6
_MAX_CHECK_STEPS = 1024
_HORN_LIMIT = 12

def _frame(s):
    return s.O, s.gamma, s.G[0]

def _state(f):
    return State(f[0], f[1], (f[2],))

def _read_frame(x):
    o, c, g = x
    return o, tuple(map(term, c)), term(g)

@lru_cache(maxsize=128)
def _decls(o):
    env, sig, domains = json.loads(o)
    return env, sig, domains

def _formula(o, x):
    env, sig, _ = _decls(o)
    t = term(x)
    if sort(t, env, sig) != "Bool":
        raise ValueError("mixed proposal: proposition expected")
    return t

def _scope(f, binder, tag):
    o, c, g = f
    env, sig, domains = _decls(o)
    _, x, typ, body = binder
    # Every externally free name is excluded, as are current local names.
    # Role-specific content hashing and a deterministic numeric suffix avoid
    # collisions without inventing fresh object names in another branch.
    used = set(env) | set().union(*(free(t) for t in c + (g,)))
    stem = "scoped_" + key([tag, f, binder])[:20]
    fresh = stem
    count = 0
    while fresh in used:
        count += 1
        fresh = stem + "_" + str(count)
    return wire([{**env, fresh: typ}, sig, domains]), subst(body, x, fresh)

def _ordinary(f, lemmas=()):
    from .search import moves
    o, c, g = f
    env, sig, _ = _decls(o)
    # Local edges may have the same name (e.g. disjunction introduction).
    # Bind their exact output as part of the ordinary action identifier.
    for why, children in moves(((c, g),), (env, sig), lemmas):
        yield ("step", why, key(children)), tuple((o, a, b) for a,b in children)

def _bridge(f, label):
    o, c, g = f
    if len(label) != 3 or not isinstance(label[2], (tuple, list)):
        return None
    if not 1 <= len(label[2]) <= _MAX_CONDITIONS:
        return None
    lemma = _formula(o, label[1])
    conditions = tuple(_formula(o, b) for b in label[2])
    if (lemma == g or lemma in c or lemma in conditions or g in conditions
        or len(conditions) != len(set(conditions))):
        return None
    # Derived sequent rule: in the original context prove each condition;
    # prove the transported lemma under those conditions; prove the original
    # goal under the lemma. No condition can justify itself or its peers.
    needed = tuple((o, c, b) for b in conditions if b not in c)
    augmented = tuple(dict.fromkeys(c + conditions))
    return needed + ((o, augmented, lemma), (o, c + (lemma,), g))

def _macro(f, label):
    from .search_routes import induction_goals
    o, c, g = f
    tag = label[0]
    if tag == "induction" and len(label) == 1:
        goals = induction_goals(_state(f))
        return tuple(map(_frame, goals)) if goals else None
    if tag == "forall_intro" and len(label) == 1 and isinstance(g,tuple) and g[0]=="forall":
        decl, body = _scope(f, g, tag)
        return ((decl, c, body),)
    if tag == "exists_elim" and len(label) == 2 and type(label[1]) is int and 0 <= label[1] < len(c):
        i = label[1]
        if isinstance(c[i], tuple) and c[i][0] == "exists":
            decl, body = _scope(f, c[i], tag)
            # Removing this copy of the existential prevents repeated openings;
            # its single scoped witness instance suffices by exists-elimination.
            context = tuple(dict.fromkeys(c[:i] + c[i+1:] + (body,)))
            return ((decl, context, g),)
    if tag == "bridge":
        return _bridge(f, label)
    if tag == "horn" and len(label) == 2:
        from .search import check
        return () if check(_state(f), {"path": label[1]}) else None
    return None

def _one_step(f, label):
    if not isinstance(label, (list,tuple)) or not label:
        return None
    if label[0] == "step":
        if len(label) != 3:
            return None
        why = label[1]
        lemmas = ((_formula(f[0], why[1]),) if isinstance(why, (list,tuple))
                  and len(why) == 2 and why[0] == "cut" else ())
        want = wire(label)
        return next((t for a,t in _ordinary(f,lemmas) if wire(a)==want), None)
    return _macro(f, label)

def _replace(front, i, children):
    return tuple(dict.fromkeys(children + front[:i] + front[i+1:]))

def replay(s, certificate):
    """Yield derived transitions; success requires exhausting every branch."""
    if not isinstance(certificate, (tuple,list)) or not 1 <= len(certificate) <= _MAX_CHECK_STEPS:
        raise ValueError("mixed certificate length")
    active = (_frame(s),)
    for step in certificate:
        if not isinstance(step, (tuple,list)) or len(step) != 2:
            raise ValueError("mixed step")
        i, label = step
        if type(i) is not int or not 0 <= i < len(active):
            raise ValueError("mixed branch")
        children = _one_step(active[i], label)
        if children is None:
            raise ValueError("mixed rule")
        after = _replace(active,i,children)
        if len(after) > _MAX_FRAMES:
            raise ValueError("mixed frame limit")
        yield active, i, label, after
        active = after
    if active:
        raise ValueError("mixed certificate has remaining obligations")

def check(s, certificate):
    """Replay all branches from exact input; never trust search state or ranks."""
    try:
        for _ in replay(s, certificate):
            pass
    except (KeyError, TypeError, ValueError, IndexError, RecursionError):
        return False
    return True

def _proposals(root,d):
    o=root[0]
    lemmas=d.get("search_lemmas", [])
    bridges=d.get("search_bridges", [])
    if not isinstance(lemmas,(list,tuple)) or len(lemmas)>8:
        raise ValueError("mixed search_lemmas accepts at most eight proposals")
    if not isinstance(bridges,(list,tuple)) or len(bridges)>_MAX_BRIDGES:
        raise ValueError("mixed search_bridges accepts at most six proposals")
    out=[]
    try:
        for proposal in bridges:
            if (not isinstance(proposal, dict) or set(proposal) != {"target","lemma","conditions"}
                or not isinstance(proposal["conditions"],(tuple,list))
                or not 1<=len(proposal["conditions"])<=_MAX_CONDITIONS):
                raise ValueError("mixed bridge shape")
            out.append((_formula(o,proposal["target"]),_formula(o,proposal["lemma"]),
                        tuple(_formula(o,t) for t in proposal["conditions"])))
        return tuple(dict.fromkeys(_formula(o,t) for t in lemmas)), tuple(out)
    except (TypeError,KeyError):
        raise ValueError("mixed proposal is not well typed") from None

def _children(f,lemmas,bridges,abduce,ablate):
    from .dialektike import propose_cuts
    o,c,g=f
    from .search import moves
    env,sig,_=_decls(o)
    deterministic = next(moves(((c,g),),(env,sig)), None)
    # Focus on invertible introductions before trying expanding premises.
    # Atomic fallback still enumerates ordinary legal branches below.
    if deterministic is not None and deterministic[0] in (
            "given/refl","contradiction","intro","not_intro","split"):
        why, kids=deterministic
        yield ("step",why,key(kids)), tuple((o,a,b) for a,b in kids)
        return
    if abduce and "mixed_abduction" not in ablate:
        lemmas=tuple(dict.fromkeys(lemmas+propose_cuts(c,g)))[:8]
    if "mixed_bridges" not in ablate:
        for target,lemma,requirements in bridges:
            if target==g:
                label=("bridge",lemma,requirements)
                t=_bridge(f,label)
                if t is not None:
                    yield label,t
    if "mixed_induction" not in ablate:
        label=("induction",)
        t=_macro(f,label)
        if t is not None:
            yield label,t
    if "mixed_quantifiers" not in ablate:
        label=("forall_intro",)
        t=_macro(f,label)
        if t is not None:
            yield label,t
        for i in range(min(64,len(c))):
            label=("exists_elim",i)
            t=_macro(f,label)
            if t is not None:
                yield label,t
    yield from _ordinary(f,lemmas)

def explore(s,d,limit,cursor=None):
    from .search_policy import prior
    from .proof_guidance import logits as proof_logits, value as proof_value
    from .search_routes import bidirectional
    root=_frame(s)
    lemmas,bridges=_proposals(root,d)
    ablate=tuple(sorted(d.get("ablate",[])))
    abduce=d.get("search_abduction",False)
    horn=d.get("mixed_horn",False)
    if type(abduce) is not bool or type(horn) is not bool:
        raise ValueError("mixed search switches must be bool")
    policy=d.get("_search_policy",{})
    neural=d.get("proof_neural",False)
    if type(neural) is not bool:
        raise ValueError("proof_neural must be bool")
    proof_model=d.get("_proof_neural",{}) if neural and "proof_neural" not in ablate else {}
    # Preserve existing mixed checkpoints when the new policy is disabled.
    bindings=[root,lemmas,bridges,ablate,abduce,horn,policy]
    scope=key(bindings+[proof_model] if proof_model else bindings)
    base=key((root,))
    if cursor:
        if cursor.get("route")!="mixed" or cursor.get("scope")!=scope:
            raise ValueError("mixed cursor does not match original request")
        nodes=dict(cursor["nodes"])
        queue=[tuple(row) for row in cursor["queue"]]
    else:
        nodes={base:((root,),None,None,0,0)}
        queue=[(0,0,0,0,0,base)]

    heuristic=scorer()
    spent=0
    expanded=0
    horn_work=0
    learned_queries=0

    def quality(t):
        return heuristic(tuple((f[1],f[2]) for f in t))

    def finish(parent, step):
        trace=[step]
        while parent is not None:
            _, prev, action, _, _=nodes[parent]
            if action is not None:
                trace.append(action)
            parent=prev
        return dict(algorithm="mixed",mixed=trace[::-1],spent=spent,expanded=expanded,
                    visited=len(nodes),horn_work=horn_work,neural_guidance=bool(policy or proof_model),
                    proof_neural_queries=learned_queries)

    while queue and len(nodes)<_MAX_NODES and spent<limit:
        missing, priority, distance, cost, guidance, ident=heapq.heappop(queue)
        encoded, _, _, depth, macros=nodes[ident]
        if cost and cost!=depth+len(encoded):
            continue
        t=tuple(map(_read_frame,encoded))
        # Each pending item owns its declarations; choosing one frame to
        # attack does not export assumptions or symbols to any other frame.
        def focus_score(j):
            nonlocal learned_queries
            guide=0.
            if proof_model:
                learned_queries+=1
                guide=proof_value(proof_model,((t[j][1],t[j][2]),))
            return quality((t[j],)), -guide, j
        i=min(range(len(t)),key=focus_score)
        f=t[i]
        spent+=1
        expanded+=1
        if horn and limit>spent and len(f[1])>=4:
            r=bidirectional(_state(f),min(_HORN_LIMIT,limit-spent))
            spent+=r["spent"]
            horn_work+=r["spent"]
            if "path" in r:
                k=("horn",r["path"])
                children=_macro(f,k)
                if children is not None:
                    t1=_replace(t,i,children)
                    if not t1:
                        return finish(ident,(i,k))
                    candidates=[(k,children)]
                else:
                    candidates=[]
            else:
                candidates=[]
        else:
            candidates=[]
        # Only graph explorations count as expansions; proposed edge handling
        # is bounded separately, so callers must also measure CPU and wall time.
        candidates.extend(islice(_children(f,lemmas,bridges,abduce,ablate),128))
        for action,children in candidates:
            after=_replace(t,i,children)
            if not after:
                return finish(ident,(i,action))
            if len(after)>_MAX_FRAMES or len(nodes)>=_MAX_NODES:
                continue
            nid=key(after)
            if nid in nodes and nodes[nid][3]<=depth+1:
                continue
            plan=macros | (1 if action[0]=="bridge" else 2 if action[0]=="induction" else 0)
            nodes[nid]=(after,ident,(i,action),depth+1,plan)
            unknown, distance=quality(after)
            edge=action[1] if action[0]=="step" else action[0]
            focused=(t[i],)+t[:i]+t[i+1:]
            p=prior(policy,tuple((x[1],x[2]) for x in focused),edge,
                    tuple((x[1],x[2]) for x in after)) if policy else 0.0
            if proof_model:
                here=tuple((x[1],x[2]) for x in focused)
                there=tuple((x[1],x[2]) for x in after)
                p+=proof_logits(proof_model,here,[(edge,there)])[0]+proof_value(proof_model,there)
                learned_queries+=2
            # Prefer an explicitly decomposed route over irrelevant hypothesis
            # expansion at equal unresolved count. Each tactic gets one bit,
            # so repeated uses give no extra priority.
            heapq.heappush(queue,(unknown,-plan.bit_count(),distance,depth+1+len(after),-p,nid))

    pending=bool(queue) and len(nodes)<_MAX_NODES
    stop="budget" if pending else "state limit" if len(nodes)>=_MAX_NODES else "frontier exhausted"
    return dict(algorithm="mixed",spent=spent,expanded=expanded,visited=len(nodes),horn_work=horn_work,
                reason=stop,proof_neural_queries=learned_queries,**({"cursor":dict(route="mixed",scope=scope,nodes=nodes,queue=queue)} if pending else {}))

