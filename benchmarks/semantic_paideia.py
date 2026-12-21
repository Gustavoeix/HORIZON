"""Exact synthetic semantic-routing diagnostics (no historical provenance claimed)."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from logos.semantic_paideia import ROLE, compare, dispatch_semantic, audit


def fixture(split,n,goal,structure,edges,move,evidence,tagset,left=None):
    instance=dict(n=n,edges=[list(e) for e in edges])
    if left is not None:
        instance["left"]=left
    statement={
      "acyclic":"Decide whether this directed graph admits a topological ordering.",
      "bipartite":"Decide whether this simple graph admits a valid two-coloring.",
      "connected":"Decide whether this simple graph is connected.",
      "matching_number":"Certify the maximum cardinality of a matching in this bipartite graph.",
    }[goal]
    return dict(id=f"{split}-{n}-{move}",family=f"{split}-{goal}",domain="graph",
                statement=statement,assumptions=["Finite simple graph given by its submitted edge list."],
                goal=goal,structure=structure,tags=tagset,mechanism=move,role=ROLE[move],
                scope=f"Exact submitted instance on {n} vertices.",
                provenance=dict(origin="synthetic_exact",source="semantic_paideia.py synthetic controls",
                                revision="semantic-paideia-control-1",locator=f"{split}/{n}/{goal}",
                                review="independent typed certificate checker"),
                evidence=evidence,instance=instance)


def cases(split, sizes):
    for n in sizes:
        vs=list(range(n))
        path=[(i,i+1) for i in range(n-1)]
        if split!="base":
            dag=path+[(i,i+2) for i in range(0,n-2,2)]
            ring=[(i,(i+1)%n) for i in range(n)]
        else:
            dag=path+[(0,i) for i in range(2,n,2)]
            ring=path+[(2,0)]
        tags=["finite","directed","edges","vertices"]
        yield fixture(split,n,"acyclic","digraph",dag,"rank_function",{"order":vs},tags)
        yield fixture(split,n,"acyclic","digraph",ring,"cycle_obstruction",
                      {"cycle":vs if split!="base" else [0,1,2]},tags)
        tags=["finite","undirected","vertices","edges"]
        colors=[i%2 for i in vs]
        col=path+[(i,i+3) for i in range(0,n-3,3)]
        odd=path+[(0,2)]
        yield fixture(split,n,"bipartite","graph",col,"partition_coloring",{"colors":colors},tags)
        yield fixture(split,n,"bipartite","graph",odd,"odd_cycle",{"cycle":[0,1,2]},tags)
        middle=n//2
        connected=path+[(0,i) for i in range(2,n,3)]
        cut=[e for e in path if e!=(middle-1,middle)]
        yield fixture(split,n,"connected","graph",connected,"spanning_tree",
                      {"tree":[list(e) for e in path]},tags)
        yield fixture(split,n,"connected","graph",cut,"component_cut",{"side":vs[:middle]},tags)
        L=vs[:middle]
        match=[(i,middle+i) for i in L]
        edges=match+[(i,n-1) for i in L if (i,n-1) not in match]
        yield fixture(split,n,"matching_number","bipartite_graph",edges,"cover_duality",
                      {"matching":[list(e) for e in match],"cover":L},tags+["bipartition"],left=L)


def report():
    base=list(cases("base",(4,5,6)))
    support=list(cases("support",(7,8)))
    holdout=list(cases("holdout",(9,10,11,12)))
    return compare(base,support,holdout)


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
