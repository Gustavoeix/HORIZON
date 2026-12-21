"""Build a finite ranked-algebra contract: matching versus cover on rooted trees.

Run from repository root: python -B examples/term53_tree_duality.py > task.json
Output is a FRONTIER RESEARCH payload. No third-party imports.
"""
from itertools import product
import json


def tree_duality(cap=3):
    if type(cap) is not int or not (1 <= cap <= 3):
        raise ValueError("threshold must be 1, 2 or 3")
    side=cap+1
    n=side*side
    def build(matching):
        def add(children):
            values=[divmod(i,side) for i in children]
            if matching:
                # (free root, barred root) counts in maximum matchings.
                barred=sum(free for free,b in values)
                free=max([barred]+[1+b+sum(f for j,(f,_) in enumerate(values) if i!=j)
                                   for i,(f,b) in enumerate(values)])
                x,y=free,barred
            else:
                # (root covered, root excluded) sizes in a minimum cover.
                x=1+sum(min(pair) for pair in values)
                y=sum(inc for inc,exc in values)
            return min(cap,x)*side+min(cap,y)
        ops={s:{"arity":k,"table":[add(c) for c in product(range(n),repeat=k)]}
             for s,k in (("leaf",0),("branch",1),("fork",2))}
        obs=[str(i//side if matching else min(divmod(i,side))) for i in range(n)]
        return {"states":n,"operations":ops,"observe":obs}
    return {"kind":"finite_term_equivalence","left":build(True),"right":build(False)}


if __name__=="__main__":
    print(json.dumps({"forge":tree_duality()}))
