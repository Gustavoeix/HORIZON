"""Neural A* and PUCT for the checked sequent graph."""
from itertools import islice
from math import sqrt

from .goal_distance import scorer
from .morphe import key
from .proof_guidance import policy,value

_LIMIT_NODES=2048
_LIMIT_EDGES=256

def run(s,d,limit,checkpoint=None):
    from .search import _domain,_lemma,decode,moves
    algorithm=d["algorithm"]
    if algorithm not in ("neural_astar","neural_mcts"):
        raise ValueError("neural proof search algorithm")
    root=((s.gamma,s.G[0]),)
    domain=_domain(s)
    proposals=d.get("search_lemmas",[])
    if not isinstance(proposals,(tuple,list)) or len(proposals)>8:
        raise ValueError("search_lemmas accepts up to eight typed proposals")
    proposals=tuple(dict.fromkeys(_lemma(x,domain) for x in proposals))
    if type(d.get("search_abduction",False)) is not bool:
        raise ValueError("search_abduction must be bool")
    abduce=d.get("search_abduction",False)
    trained={} if "proof_neural" in d.get("ablate",[]) else d.get("_proof_neural",{})
    root_id=key(root)
    binding=key([algorithm,s.O,s.gamma,s.G,proposals,abduce,trained])
    if checkpoint:
        if checkpoint.get("route")!="neural_proof" or checkpoint.get("binding")!=binding:
            raise ValueError("neural proof cursor binding mismatch")
        z=checkpoint
    else:
        z=dict(route="neural_proof",binding=binding,steps=0,front=[root_id],nodes={
            root_id:dict(state=root,parent=None,edge=None,depth=0,children=[],n=0,q=0.,p=1.,v=.5)})
    nodes=z["nodes"]
    work=0
    calls=0
    predictions=0
    local_rewards=0
    heuristic=scorer()

    def result(k=None):
        out=dict(algorithm=algorithm,spent=work,visited=len(nodes),
                 policy_scores=calls,value_predictions=predictions,
                 local_verified_rewards=local_rewards,proof_neural=bool(trained))
        if k is not None:
            path=[]
            while nodes[k]["parent"] is not None:
                v=nodes[k]
                path.append((v["edge"],v["state"]))
                k=v["parent"]
            out["path"]=path[::-1]
        elif z["front"] and len(nodes)<_LIMIT_NODES:
            out["cursor"]=z
        return out

    def candidates(state):
        nonlocal calls
        hints=proposals
        if abduce and domain and len(hints)<8:
            from .dialektike import propose_cuts
            c,g=state[0]
            hints=tuple(dict.fromkeys(hints+propose_cuts(c,g)))[:8]
        legal=list(islice(moves(state,domain,hints),_LIMIT_EDGES))
        if trained and trained.get("n_policy"):
            calls+=len(legal)
        weights=policy(trained,state,legal)
        return [(r,t,w) for (r,t),w in zip(legal,weights,strict=True)]

    def priority(k):
        n=nodes[k]
        state=decode(n["state"])
        # Obligation count is an admissible unit-cost lower bound. Neither
        # neural head can outrank the primary f-cost in this A* queue.
        return n["depth"]+len(state),-n["v"],-n["p"],heuristic(state),k

    while z["front"] and work<limit and len(nodes)<_LIMIT_NODES:
        if algorithm=="neural_astar":
            k=min(z["front"],key=priority)
            z["front"].remove(k)
            cur=nodes[k]
            before=decode(cur["state"])
            legal=candidates(before)
        else:
            k=root_id
            while k is not None:
                cur=nodes[k]
                before=decode(cur["state"])
                if "todo" not in cur:
                    cur["todo"]=sorted(candidates(before),key=lambda step:-step[2])
                live=[c for c in cur["children"] if not nodes[c].get("dead")]
                # An actual closable child takes precedence in both arms.
                immediate=next((c for c in live if len(nodes[c]["state"])==1
                                and heuristic(decode(nodes[c]["state"]))==(0,0)),None)
                if immediate is not None:
                    k=immediate
                    continue
                if cur["todo"] and (not live or len(cur["children"])<1+int(sqrt(cur["n"]))):
                    break
                if not live:
                    cur["dead"]=True
                    k=cur["parent"]
                    continue
                k=max(live,key=lambda a:(nodes[a]["q"]/max(1,nodes[a]["n"])
                    +1.5*nodes[a]["p"]*sqrt(1+cur["n"])/(1+nodes[a]["n"]),a))
            if k is None:
                z["front"].clear()
                break
            legal=cur["todo"][:1]
            del cur["todo"][:1]
        work+=1
        z["steps"]+=1
        leaf=k
        reward=0.
        for label,t,p in legal:
            t=decode(t)
            nid=key(t)
            if nid in nodes and (algorithm=="neural_mcts" or nodes[nid]["depth"]<=cur["depth"]+1):
                continue
            if len(nodes)>=_LIMIT_NODES:
                break
            if t and trained and trained.get("n_value"):
                predictions+=1
            v=value(trained,t)
            nodes[nid]=dict(state=t,parent=k,edge=label,depth=cur["depth"]+1,
                            children=[],n=0,q=0.,p=p,v=v)
            if not t:
                return result(nid)
            if algorithm=="neural_astar":
                if nid not in z["front"]:
                    z["front"].append(nid)
            else:
                cur["children"].append(nid)
                leaf=nid
                # Only a generated closure rule on a genuine strict subgoal
                # can earn this small shaping bonus. It never marks a theorem
                # proved, and does not generate a training label on failure.
                local=label in ("given/refl","contradiction") and len(t)<len(before)
                local_rewards+=int(local)
                reward=min(1.,v+.05*local)
        if algorithm=="neural_mcts":
            while leaf is not None:
                node=nodes[leaf]
                node["n"]+=1
                node["q"]+=reward
                leaf=node["parent"]
    return result()
