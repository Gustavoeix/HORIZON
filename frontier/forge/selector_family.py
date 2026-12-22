"""Sufficient polynomial certificate for an infinite family of optimal selectors.

The trusted diameter and constant-coefficient arguments are in docs/SELECTOR-THEOREM.md.
Only programs over a single binary operation, no constants, no extra symbols.
"""
from math import comb

from .ir import digest
from .logic import need

KIND = "selector_family"


def program(p):
    need(type(p) is dict and set(p)=={"kind","program","operation"} and p["kind"]==KIND)
    op = p["operation"]
    code = p["program"]
    need(type(op) is str and op and type(code) is list and 3<=len(code)<=34)
    for i,node in enumerate(code):
        need(type(node) is list and node)
        if node==["x"] or node==["y"]:
            continue
        need(len(node)==3 and node[0]==op and all(type(j) is int and 0<=j<i for j in node[1:]))
    d = sum(len(node)==3 for node in code)
    need(1<=d<=32)
    return code,d


def discover(problem, *, budget):
    try:
        code,d = program(problem)
        need(budget>=len(code),"program budget")
        polys = []
        for node in code:
            if len(node)==1:
                polys.append([int(node[0]=="x")]+[0]*d)
            else:
                a,b = (polys[j] for j in node[1:])
                polys.append([b[0]]+[b[i]+a[i-1]-b[i-1] for i in range(1,d+1)])
        p = polys[-1]
        for complement in (False,True):
            r = ([1-p[0]]+[-v for v in p[1:]]) if complement else p
            q = r.copy()
            q[d-1] -= 1
            q[0] -= 1
            shift = [sum(q[j]*comb(j,i)*2**(j-i) for j in range(i,d+1)) for i in range(d+1)]
            if min(shift)>=0 and shift[0]>0:
                return dict(work=len(code),certificate=dict(contract=digest(problem),cost=d,
                    swap_inputs=complement,polynomial=r,shift=shift))
        return dict(work=len(code),certificate=None,reason="sufficient coefficient test inconclusive")
    except (ValueError,TypeError,KeyError) as exc:
        return dict(work=0,certificate=None,reason=str(exc))


def verify(problem,c):
    try:
        code,d = program(problem)
        need(type(c) is dict and set(c)=={"contract","cost","swap_inputs","polynomial","shift"})
        need(c["contract"]==digest(problem) and type(c["cost"]) is int and c["cost"]==d)
        need(type(c["swap_inputs"]) is bool)
        p,q = c["polynomial"],c["shift"]
        need(all(type(a) is list and len(a)==d+1 and all(type(x) is int and x.bit_length()<=160
                                                       for x in a) for a in (p,q)))
        need(min(q)>=0 and q[0]>0)
        # A degree <= d identity follows from d+1 distinct evaluations.
        for t in range(2,d+3):
            values = []
            for node in code:
                if len(node)==1:
                    values.append(int((node[0]=="x")!=c["swap_inputs"]))
                else:
                    values.append(t*values[node[1]]+(1-t)*values[node[2]])
            need(values[-1]==sum(a*t**i for i,a in enumerate(p)))
            need(values[-1]-t**(d-1)-1==sum(a*(t-2)**i for i,a in enumerate(q)))
        return dict(accepted=True,polarity="proof",work=(d+1)*len(code),
                    scope="selector-family theorem for all integers u,v >= 2 and k >= cost, under the stated affine operation and binary straight-line cost")
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return dict(accepted=False)
