"""A local research pilot on an open question, not a solution or host benchmark."""
from itertools import combinations, permutations
from pathlib import Path
import json

from frontier.harness import invoke

ROOT = Path(__file__).resolve().parents[1]


def edge(x, y):
    return tuple(sorted((x, y)))


def count_c4(g, n):
    return sum(all(edge(a,b) in g for a,b in zip((v,)+p,p+(v,)))
               for v,*q in combinations(range(n), 4)
               for p in permutations(q) if p[0] < p[-1])


def witnesses(g,n,u,v):
    return {(a,b) for a in range(n) for b in range(n)
            if edge(u,a) in g and edge(a,b) in g and edge(b,v) in g}


def graph_checks():
    u,v = 0,1
    common = {(0,2),(0,3),(1,4),(1,5)}
    low, high = common | {(2,4),(6,7)}, common | {(2,4),(3,5)}
    assert count_c4(low,8) == count_c4(high,8) == 0
    assert [count_c4(g | {(u,v)},8) for g in (low,high)] == [1,2]
    assert all(witnesses(g,8,u,v) for g in (low,high))
    n=5
    edges = list(combinations(range(n),2))
    rows=0
    for mask in range(1<<len(edges)):
        g={e for i,e in enumerate(edges) if mask>>i&1}
        if count_c4(g,n):continue
        for u,v in edges:
            if (u,v) in g:continue
            w=witnesses(g,n,u,v)
            assert len(w) == count_c4(g | {(u,v)},n)
            assert len({x for x,y in w}) == len({y for x,y in w}) == len(w)
            rows+=1
    return rows


def spec_paths():
    base = json.loads((ROOT/"examples/inquiry54_erdos60.json").read_text())["spec"]
    target = {"head":["u","a","b","v"],"body":[["E","u","a"],["E","a","b"],["E","b","v"]]}
    def query(views, cap):
        return {"kind":"relational_view_invention","signature":{"E":2},"views":views,
                "target":target,"max_atoms":cap}
    a=query({"wedge":{"head":["s","t","w"],"body":[["E","s","t"],["E","t","w"]]},
             "link":{"head":["p","q"],"body":[["E","p","q"]]}},2)
    b=query({"walk_exists":{"head":["u","v"],"body":target["body"]}},2)
    routes=[
        {"action":"approach","id":"keep_witnesses","gap":"local",
         "idea":"Construct a relational plan exposing both internal walk vertices.",
         "bridge":"For distinct nonadjacent endpoints, a length-3 walk is simple and yields a unique new cycle.",
         "discriminator":"Find and replay an equivalent query in the proposed vocabulary.",
         "test":a},
        {"action":"approach","id":"endpoints_only","gap":"local",
         "idea":"Try compressing all internal witnesses into a Boolean endpoint relation.",
         "bridge":"The endpoint relation would need to recover witness multiplicities, not only existence.",
         "discriminator":"Search the endpoint-only view for an equivalent witness query.",
         "test":b},
        {"action":"approach","id":"stability","gap":"global",
         "idea":"Use near-extremal structure to force many cross edges of the witness matching.",
         "bridge":"A uniform structural theorem across all sufficiently large n is missing.",
         "discriminator":"Check whether a claimed structural theorem applies outside the known orders."}
    ]
    return base,routes


def main():
    base,routes=spec_paths()
    cp=None
    for p in routes+[{"action":"test","route":"keep_witnesses"},{"action":"test","route":"endpoints_only"}]:
        out=invoke("FORGE INQUIRY",{"spec":base,"checkpoint":cp,"proposal":p,"budget":18000})
        cp=out["checkpoint"]
    replay=invoke("FORGE INQUIRY VERIFY",{"spec":base,"checkpoint":cp})
    assert replay["accepted"] and replay["feedback"]["text_status"]=="open"
    assert replay["feedback"]["routes"]["keep_witnesses"]["status"]=="condition_met"
    print(json.dumps({"scope":"local witness representation, original conjecture open",
            "verified_journal":True,
            "routes":replay["feedback"]["routes"],
            "finite_checks":graph_checks()},indent=2))


if __name__ == "__main__":
    main()
