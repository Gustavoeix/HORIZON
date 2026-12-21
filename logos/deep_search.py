"""Budgeted scoped AND/OR search. A standalone replay checks every claim."""
from collections import defaultdict, deque
from itertools import islice

from .goal_distance import scorer
from .morphe import key, wire
from .mixed_search import _children, _frame, _one_step, _proposals, _read_frame, _state

_LIMIT_NODES = 768
_LIMIT_OPTIONS = 48
_LIMIT_FRAME_BYTES = 1000000
_HORN_COST = 16


def _id(frame):
    return key(frame)


def _unique(frames):
    return tuple(dict.fromkeys(frames))


def verify(s, certificate):
    """Reconstruct each typed sequent from the original goal and replay its rule.

    The proof table has no user-provided premises. Dependencies must point
    strictly backward, and unused entries, truncation, or cycles are rejected.
    """
    try:
        root = _frame(s)
        rid = _id(root)
        if (not isinstance(certificate, dict) or type(certificate.get("schema")) is not int
            or certificate["schema"] != 1 or certificate.get("root") != rid):
            return False
        rows = certificate.get("steps")
        if not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= _LIMIT_NODES:
            return False
        table, positions = {}, {}
        for i,row in enumerate(rows):
            if not isinstance(row,dict) or set(row) != {"id","rule","requires"}:
                return False
            h=row["id"]; deps=row["requires"]
            if (type(h) is not str or len(h)!=64 or h in table
                or not isinstance(deps,(tuple,list)) or len(deps)>24
                or any(type(x) is not str or x not in table for x in deps)):
                return False
            table[h]=row
            positions[h]=i
        if rid not in table or rows[-1]["id"]!=rid:
            return False
        done = set()
        stack=[root]
        while stack:
            f=stack.pop()
            h=_id(f)
            if h in done:
                continue
            row=table.get(h)
            if row is None:
                return False
            children=_one_step(f,row["rule"])
            if children is None:
                return False
            children=_unique(children)
            deps=tuple(map(_id,children))
            if deps!=tuple(row["requires"]) or any(positions[x]>=positions[h] for x in deps):
                return False
            done.add(h)
            stack.extend(children)
        return len(done)==len(table)
    except (TypeError, ValueError, KeyError, IndexError, RecursionError):
        return False


def _new(frame,birth):
    return dict(frame=frame,birth=birth,status="new",alternatives=[],selected=None,solved=None)


def _revise(z,parents,changed):
    """Mark only forward-certified AND edges or search-blocked alternatives."""
    nodes=z["nodes"]
    pending=deque(changed)
    queued=set(changed)
    while pending:
        x=pending.popleft()
        queued.remove(x)
        n=nodes[x]
        if n["status"]!="active":
            continue
        live=0
        for i,a in enumerate(n["alternatives"]):
            statuses=[nodes[y]["status"] for y in a["children"]]
            if "blocked" in statuses:
                if not a.get("disabled"):
                    a["disabled"]=True
                    z["backtracks"]+=1
                continue
            live+=1
            if all(v=="proved" for v in statuses):
                n["selected"]=i
                n["status"]="proved"
                z["serial"]+=1
                n["solved"]=z["serial"]
                break
        if n["status"]=="active" and not live:
            n["status"]="blocked"
        if n["status"] in ("proved","blocked"):
            for par in sorted(parents[x]):
                if par not in queued:
                    queued.add(par)
                    pending.append(par)


def _pending(z):
    """Reach new obligations via viable alternatives, ignoring stalled cycles."""
    nodes=z["nodes"]
    q=deque([(z["root"],0)])
    visited=set()
    frontier={}
    while q:
        h,depth=q.popleft()
        if h in visited:
            continue
        visited.add(h)
        n=nodes[h]
        if n["status"]=="new":
            frontier[h]=depth
        elif n["status"]=="active":
            for a in n["alternatives"]:
                if not a.get("disabled"):
                    q.extend((v,depth+1) for v in a["children"]
                             if nodes[v]["status"] not in ("proved","blocked"))
    return frontier


def _extract(z):
    nodes=z["nodes"]
    root=z["root"]
    ready=[]
    seen=set()
    todo=[root]
    while todo:
        h=todo.pop()
        if h in seen:
            continue
        seen.add(h)
        n=nodes[h]
        a=n["alternatives"][n["selected"]]
        ready.append((n["solved"],dict(id=h,rule=a["rule"],requires=a["children"])))
        todo.extend(a["children"])
    return dict(schema=1,root=root,steps=[a for _,a in sorted(ready)])


def _cursor(s,d,checkpoint):
    root=_frame(s)
    rid=_id(root)
    lemmas, bridges=_proposals(root,d)
    ablation=d.get("ablate",[])
    if not isinstance(ablation,(tuple,list)) or any(type(x) is not str for x in ablation):
        raise ValueError("ablate must list names")
    ablation=tuple(sorted(ablation))
    abduct=d.get("search_abduction",False)
    bidirectional=d.get("deep_bidirectional",False)
    mode=d.get("deep_policy","adaptive")
    if type(abduct) is not bool or type(bidirectional) is not bool or mode not in ("adaptive","chronological"):
        raise ValueError("deep search options")
    bind=key([rid,lemmas,bridges,abduct,bidirectional,mode,ablation])
    if checkpoint:
        if (not isinstance(checkpoint,dict) or checkpoint.get("route")!="deep_andor"
            or checkpoint.get("binding")!=bind or checkpoint.get("root")!=rid
            or not isinstance(checkpoint.get("nodes"),dict) or len(checkpoint["nodes"])>_LIMIT_NODES):
            raise ValueError("deep search cursor bound to another request")
        z=checkpoint
    else:
        z=dict(route="deep_andor",root=rid,binding=bind,nodes={rid:_new(root,0)},
               serial=0,expansions=0,backtracks=0,shared_hits=0,horn_work=0,
               overlap_priorities=0,bytes=len(wire(root)),truncated=False)
    return z,(lemmas,bridges,abduct,ablation),bidirectional,mode


def run(s,d,budget,checkpoint=None):
    """Try a proof, keeping search exhaustion distinct from mathematical falsity.

    Units count expansions, and (when requested) the actual bounded Horn
    subsearch. Node, candidate and payload caps are independent of unit budget.
    """
    from .search_routes import bidirectional
    if type(budget) is not int or not 1<=budget<=100000:
        raise ValueError("deep search budget")
    z,hints,horn,mode=_cursor(s,d,checkpoint)
    nodes=z["nodes"]
    parents=defaultdict(set)
    for h,n in nodes.items():
        for opt in n["alternatives"]:
            for child in opt["children"]:
                if child not in nodes:
                    raise ValueError("deep cursor has a missing dependency")
                parents[child].add(h)
    used=0
    score=scorer()
    while used < budget and nodes[z["root"]]["status"] in ("new", "active"):
        active=_pending(z)
        if not active: break

        def business(h):
            n=nodes[h]
            o,c,g=_read_frame(n["frame"])
            # Fan-in is a deterministic information proxy, not a posterior.
            # One proof can resolve several routes that share the sequent.
            risk,distance=score(((c,g),))
            return risk,-len(parents[h]),distance,active[h],n["birth"],h

        if mode=="chronological" or z["expansions"]%8==7:
            h=min(active,key=lambda a:(nodes[a]["birth"],a))
        else:
            h=min(active,key=business)
            z["overlap_priorities"]+=int(len(parents[h])>1)
        n=nodes[h]
        f=_read_frame(n["frame"])
        n["status"]="active"
        z["expansions"]+=1
        used+=1
        choices=[]
        if horn and budget>used and len(f[1])>=4:
            b=bidirectional(_state(f),min(_HORN_COST,budget-used))
            used+=b["spent"]; z["horn_work"]+=b["spent"]
            if "path" in b:
                a=("horn",b["path"])
                if _one_step(f,a)==():
                    choices.append((a,()))
        choices.extend(islice(_children(f,*hints),_LIMIT_OPTIONS+1))
        if len(choices)>_LIMIT_OPTIONS:
            z["truncated"]=True
        # A direct verified closure makes alternatives unnecessary.
        immediate=next(((rule,out) for rule,out in choices if not out),None)
        if immediate is not None:
            choices=[immediate]
        for rule,out in choices[:_LIMIT_OPTIONS]:
            frames=_unique(out)
            children=tuple(map(_id,frames))
            if h in children:
                continue
            if any(tuple(a["children"])==children for a in n["alternatives"]):
                continue
            new=[(k,g) for k,g in zip(children,frames,strict=True) if k not in nodes]
            amount=sum(len(wire(g)) for _,g in new)+len(wire(rule))
            if len(frames)>24 or len(nodes)+len(new)>_LIMIT_NODES or z["bytes"]+amount>_LIMIT_FRAME_BYTES:
                z["truncated"]=True
                continue
            z["bytes"]+=amount
            for k,g in new:
                z["serial"]+=1
                nodes[k]=_new(g,z["serial"])
            for child in children:
                if parents[child] and h not in parents[child]:
                    z["shared_hits"]+=1
                parents[child].add(h)
            n["alternatives"].append(dict(rule=rule,children=children))
        _revise(z,parents,[h])
    verdict=nodes[z["root"]]["status"]
    out=dict(status="open",spent=used,scope="exact typed sequent",
             metrics={k:z[k] for k in ("expansions","backtracks","shared_hits","horn_work",
                                       "overlap_priorities","truncated")})
    out["metrics"]["distinct_nodes"]=len(nodes)
    if verdict=="proved":
        proof=_extract(z)
        if not verify(s,proof):
            raise ValueError("deep proof failed independent replay")
        out.update(status="proved",certificate=proof)
    elif verdict=="active" and _pending(z):
        out.update(status="suspended",cursor=z,reason="budget")
    else:
        out.update(reason="state or candidate cap" if z["truncated"] else
                   "local search graph exhausted or cyclic")
    return out
