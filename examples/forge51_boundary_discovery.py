"""Two constructive, non-neural finite controls with certificates; run from repo root."""
from itertools import combinations
from frontier.forge.separator_lemmas import solve,verify


def obstruction():
    return {"kind":"separator_marginal","mode":"sum_product","domains":dict.fromkeys("abcdex",2),
            "retain":[],"factors":[{"scope":["x","a","b"],"values":[0,1,5,0,2,2,1,9]}]+
            [{"scope":[a,b],"values":[1,2,3,1]} for a,b in combinations("abcde",2) if (a,b)!=("a","b")]}


def frustrated_ring(n):
    if n<3: raise ValueError("a cycle needs at least three sites")
    v=["s"+str(i) for i in range(n)]
    return {"kind":"partition_leading_term","domains":dict.fromkeys(v,2),"retain":[],
            "factors":[{"scope":[a,v[(i+1)%n]],"costs":[1,0,0,1],"weights":[1]*4}
                       for i,a in enumerate(v)]}


if __name__=="__main__":
    import json
    p=obstruction()
    for label,q,options in [("split",p,{}),("no_split",p,{"factorize":False}),
                             ("odd_ring",frustrated_ring(9),{})]:
        r=solve(q,**options); c=r.pop("certificate",None)
        print(json.dumps({"control":label,**r,"replayed":verify(q,c) if c else None},sort_keys=True))
