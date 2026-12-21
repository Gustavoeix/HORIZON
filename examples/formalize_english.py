"""Recreate controlled formalization and independently check the Lean examples."""
import json
from frontier.harness import invoke


def audit():
    samples=[
        ("For every integer x, if x >= 3 then x > 2.",None,"certified"),
        ("For every integer x, x + 0 = x.",None,"certified"),
        ("For every positive real x, x + x > x.","linarith","certified"),
        ("For every integer x, x is positive.",None,"unverified"),
    ]
    rows=[]
    for source,tactic,expected in samples:
        f=invoke("FORMALIZE",{"source":source})
        assert f["status"]=="formalized",f
        c=invoke("FORMALIZE",{"source":source,"candidate":f["mir"]})
        assert c["status"]=="corresponds",c
        request=f["lean_request"]
        if tactic:
            request=dict(request,tactic=tactic)
        r=invoke("FORMAL",request)
        assert r["status"]==expected,r
        rows.append(dict(source=source,mir=f["mir"],correspondence=c["status"],
                         kernel={k:r[k] for k in ("status","axioms","profile","backend","statement_sha256") if k in r}))
    source=("For every real a, for every real b, for every real c, "
            "if a * c = b * c then cancelling c gives a = b.")
    missing=invoke("FORMALIZE",{"source":source})
    assert missing["code"]=="hidden_hypothesis" and "mir" not in missing,missing
    return {"cases":rows,"unresolved_source":{"source":source,**missing}}


if __name__=="__main__":
    print(json.dumps(audit(),indent=2))
