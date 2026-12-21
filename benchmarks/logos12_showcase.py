"""Deterministic examples through the public API; never an open-problem benchmark."""
import json
from tempfile import TemporaryDirectory
from frontier.harness import invoke


def run():
    out={}
    with TemporaryDirectory() as root:
        group=dict(carriers={"G":["one","other"]},
            operations={"mul2":{"args":["G","G"],"result":"G","values":["one","other","other","one"]}},
            query={"kind":"commutative_group","operation":"mul2","identity":"one"})
        r=invoke("STRUCTURE",dict(structure_spec=group),root)
        assert r["status"]=="proved"
        assert invoke("STRUCTURE",dict(structure_spec=group,certificate=r["certificate"]),root)["status"]=="proved"
        out["finite_group"]=r["status"]

        spec={"dimension":3,"rules":[{"consume":[1,0,0],"produce":[0,2,0]},
                  {"consume":[0,2,0],"produce":[0,0,1]}, {"consume":[1,0,0],"produce":[0,0,1]}]}
        r=invoke("HEURESIS",{"rewrite_spec":spec},root)
        a=invoke("VERIFY",{"rewrite_spec":spec,"certificate":r["certificate"]},root)
        assert a["valid"] and a["confluence"]=="proved"
        out["rewrite"]=a

        g=dict(kind="finite_graph_reachability",vertices=4,edges=[[0,1],[2,3]],
               observation=[0,1,1,2],start=0,target=3)
        r=invoke("TRANSFER",dict(reachability_spec=g),root)
        assert r["status"]=="refuted" and r["obstructions"]
        assert invoke("TRANSFER",dict(reachability_spec=g,certificate=r["certificate"]),root)["status"]=="refuted"
        out["reachability"]={k:r[k] for k in ("status","work","obstructions")}

        t={"objects":{"x":"Z"},"context":[["le",3,"x"]],"goal":["lt",2,"x"],"tactic":"omega"}
        a=invoke("FORMAL",t,root)
        out["lean"]={k:a[k] for k in ("status","profile","axioms","reason","diagnostics") if k in a}
        claims=[
            (name,dict(operation="polynomial_gcd",a=[-1,0,1],b=[-1,1]))
            for name in ("sympy","flint","sage","gp","singular")
        ]+[
            ("gap",dict(operation="permutation_order",permutation=[2,1,3])),
            ("networkx",dict(operation="graph_distance",vertices=4,
             edges=[[0,1],[1,2],[2,3]],source=0,target=3)),
            ("scipy",dict(operation="independent_set",vertices=4,
             edges=[[0,1],[1,2],[2,3],[3,0]]))
        ]+[(name,dict(operation="bounded_linear_witness",lower=[0,0],upper=[3,3],
                        rows=[["eq",[1,1],3],["le",[1,0],1]]))
             for name in ("z3","cvc5")]
        out["praxis"]={backend:invoke("PRAXIS",dict(q,backend=backend),root)
                       for backend,q in claims}
    return out


if __name__=="__main__":
    print(json.dumps(run(),indent=2,ensure_ascii=False))
