"""Strengthen a rank-indexed induction from a finite sample of recursive restrictions.
Input: states [size, rank], 0 <= rank <= size. A transition records one recursive dependency.
The least closure below is computed in the projected *sample* relation, not in mathematics.
"""
from collections import defaultdict, deque
import re

MAX_EDGES = 10000
EXAMPLE = {"predicate":"P", "initial_ranks":[2],
           "transitions":[{"before":[6,2], "after":[4,1]}, {"before":[4,1], "after":[2,0]}]}

def nat(x):
    if type(x) is not int or x < 0:
        raise ValueError("size and rank must be nonnegative integers")
    return x

def state(x):
    if not isinstance(x, (list,tuple)) or len(x) != 2:
        raise ValueError("state = [size, rank]")
    n,r = map(nat, x)
    if r > n:
        raise ValueError("rank cannot exceed size for this operator")
    return n,r

def solve(data):
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    p=data.get("predicate", "P")
    if not isinstance(p, str) or not re.fullmatch(r'[A-Za-z][A-Za-z_0-9]{0,47}',p):
        raise ValueError("predicate must be a simple identifier")
    init = data.get("initial_ranks")
    edges = data.get("transitions")
    if not isinstance(init,list) or not 1<=len(init)<=MAX_EDGES:
        raise ValueError("supply initial_ranks")
    target = {nat(x) for x in init}
    if not isinstance(edges,list) or not 1<=len(edges)<=MAX_EDGES:
        raise ValueError("supply between 1 and 10000 observed transitions")
    parsed = set()
    for edge in edges:
        if not isinstance(edge,dict) or "before" not in edge or "after" not in edge:
            raise ValueError("each transition needs before and after")
        parsed.add((state(edge["before"]), state(edge["after"])))
    all_edges = sorted(parsed)
    adj=defaultdict(list)
    for e in all_edges:
        adj[e[0][1]].append(e)
    todo=deque(sorted(target))
    closure=set(target)
    parent={}
    while todo:
        r=todo.popleft()
        for before,after in adj.get(r,()):
            j=after[1]
            if j not in closure:
                parent[j]=(before,after)
                closure.add(j)
                todo.append(j)
    def dump(e):
        return {"before":list(e[0]),"after":list(e[1])}
    escape=next((e for e in all_edges if e[0][1] in target and e[1][1] not in target),None)
    nondesc=next((e for e in all_edges if e[0][1] in closure and e[1][0]>=e[0][0]),None)
    upper=f"forall n, forall r: 0 <= r <= n, {p}(n,r)"
    obligations=[
        {"id":"base","need":f"Prove {p}(n,r) for every admissible rank in each base size."},
        {"id":"closure","need":"For every actual recursive restriction, prove its child rank is admissible in the strengthened domain."},
        {"id":"descent","need":"Prove strict decrease in the induction measure for every actual child, not just sampled children."},
        {"id":"reconstruction","need":f"For each non-base parent, derive {p}(n,r) from the child claims and the original hypotheses; all claimed constants must be uniform in r."},
        {"id":"specialization","need":"Show all target instances have admissible rank; specialize the strengthened claim to those instances."}
    ]
    return {"operator":"strengthen_rank_induction","source_card":"oai-rank-induction",
            "status":"sample_refutes_size_descent" if nondesc else "scope_escape" if escape else "no_observed_escape",
            "proof_credit":False,"launches":False,"initial_ranks":sorted(target),
            "least_projected_sample_closure":sorted(closure),
            "closure_witnesses":[{"new_rank":j,**dump(e)} for j,e in sorted(parent.items())],
            "smallest_direct_escape":dump(escape) if escape else None,
            "smallest_non_descending_sample":dump(nondesc) if nondesc else None,
            "smallest_means":"ordered by (parent size, parent rank, child size, child rank)",
            "candidate_strengthening":upper if escape else None,
            "next_move":"find a different well-founded measure" if nondesc else "try strong induction on size with rank quantified" if escape else "check transition coverage before generalizing",
            "obligations":obligations,
            "scope":"Observed rank projection only. Projected edges need not compose as actual states. No claim about unobserved restrictions, validity of samples, or the predicate."}
