"""Bounded polynomial circuit superoptimization. Search is heuristic, proof is not.

Operator cost counts internal nodes in the *tree*, i.e. no free DAG sharing.
An e-graph shares enodes, applies ring identities and closes congruence before
extracting a minimum-cost tree from a root e-class. The separate CEGIS route
proposes smaller programs against an expanding exact rational sample set.
Independent VERIFY uses unisolvent interpolation, not a search derivation.
"""
from fractions import Fraction as Q
from itertools import product
from math import prod
import re

OPS=("add","sub","mul")
RX=re.compile(r"-?[0-9]+(?:/[1-9][0-9]*)?\Z")

def _atom(x):
    if type(x) is int and x.bit_length()<=64: return str(x)
    if type(x) is str and len(x)<=48 and RX.fullmatch(x):
        q=Q(x)
        if max(q.denominator.bit_length(),q.numerator.bit_length())<=64: return str(q)
    raise ValueError("not a bounded rational")

def _clean(t,vs):
    n=0
    def rec(v,depth):
        nonlocal n
        n+=1
        if n>127 or depth>22: raise ValueError("expression size bound")
        if type(v) is list and len(v)==3 and v[0] in OPS:
            return (v[0],rec(v[1],depth+1),rec(v[2],depth+1))
        if type(v) is str and v in vs: return v
        return _atom(v)
    return rec(t,0)

def _obj(p):
    t=p["target"]; k=t["on"]; o=p["objects"][k]; limit=t["max_ops"]; vs=o["variables"]
    if (set(t)!={"type","on","max_ops"} or t["type"]!="equivalent_within_cost" or type(limit) is not int
        or not 0<=limit<=63 or set(p["objects"])!={k} or set(o)!={"type","variables","expression"}
        or o["type"]!="polynomial_expression" or p["relations"]!=[{"type":"rational_ring","on":k}]
        or p.get("assumptions",[])!=[] or type(vs) is not list or not 1<=len(vs)<=3
        or not all(type(v) is str and v.isidentifier() and 1<=len(v)<=64 for v in vs)
        or len(set(vs))!=len(vs)):
        raise ValueError("unsupported rational polynomial circuit")
    src=_clean(o["expression"],vs)
    _degrees(src,vs) # enforce finite interpolation domain
    return src,vs,limit

def _degrees(t,vs):
    if type(t) is str: return tuple(int(t==v) for v in vs)
    a,b=_degrees(t[1],vs),_degrees(t[2],vs)
    d=tuple(i+j if t[0]=="mul" else max(i,j) for i,j in zip(a,b))
    if sum(d)>12 or max(d)>8 or prod(i+1 for i in d)>384: raise ValueError("interpolation grid limit")
    return d

def _cost(t):
    return 0 if type(t) is str else 1+_cost(t[1])+_cost(t[2])

def _show(t):
    return t if type(t) is str else [t[0],_show(t[1]),_show(t[2])]

def _at(t,values):
    if type(t) is str:
        return values[t] if t in values else Q(t)
    a,b=_at(t[1],values),_at(t[2],values)
    return a+b if t[0]=="add" else a-b if t[0]=="sub" else a*b

def check(p,c):
    try:
        src,vs,limit=_obj(p)
        if type(c) is not dict or set(c)!={"kind","expression","operations"} or c["kind"]!="rational_circuit_identity_v1":
            return False
        f=_clean(c["expression"],vs)
        if type(c["operations"]) is not int or c["operations"]!=_cost(f) or c["operations"]>limit:
            return False
        deg=tuple(max(i,j) for i,j in zip(_degrees(src,vs),_degrees(f,vs)))
        if prod(d+1 for d in deg)>384: return False
        return all(_at(src,dict(zip(vs,x)))==_at(f,dict(zip(vs,x)))
                   for x in product(*(range(d+1) for d in deg)))
    except (KeyError,TypeError,IndexError,ValueError,ArithmeticError,RecursionError,AttributeError): return False

class EGraph:
    def __init__(self):
        self.nodes=[]; self.parent=[]; self.memo={}
    def root(self,i):
        while self.parent[i]!=i:
            nxt=self.parent[i]; self.parent[i]=self.parent[nxt]; i=nxt
        return i
    def canonical(self,e):
        if len(e)==1: return e
        op=e[0]; a,b=map(self.root,e[1:])
        if op!="sub" and a>b: a,b=b,a
        return (op,a,b)
    def node(self,e):
        e=self.canonical(e)
        if e in self.memo: return self.root(self.memo[e])
        if len(self.nodes)>=256: raise ValueError("bounded e-graph is full")
        i=len(self.nodes); self.nodes.append(e); self.parent.append(i); self.memo[e]=i
        return i
    def build(self,t):
        return self.node((t,)) if type(t) is str else self.node((t[0],self.build(t[1]),self.build(t[2])))
    def union(self,i,j):
        i,j=self.root(i),self.root(j)
        if i==j: return False
        self.parent[max(i,j)]=min(i,j); return True
    def rebuild(self):
        while True:
            self.memo={}; change=False
            for i,e in enumerate(self.nodes):
                k=self.canonical(e)
                if k in self.memo: change=self.union(i,self.memo[k]) or change
                else: self.memo[k]=i
            if not change: return
    def extract(self,root):
        opt={}
        for _ in range(len(self.nodes)+1):
            change=False
            for i,e in enumerate(self.nodes):
                r=self.root(i); e=self.canonical(e)
                if len(e)==1: cost,t=0,e[0]
                elif e[1] in opt and e[2] in opt:
                    a,x=opt[e[1]]; b,y=opt[e[2]]; cost=1+a+b
                    if cost>63: continue
                    t=(e[0],x,y)
                else: continue
                if r not in opt or cost<opt[r][0]:
                    opt[r]=(cost,t); change=True
            if not change: break
        return opt.get(self.root(root),(None,None))
    def saturate(self,root,vs,limit,allow):
        used=0
        for it in range(5): # partial saturation only
            changed=False; members={}
            for i,e in enumerate(self.nodes): members.setdefault(self.root(i),[]).append(self.canonical(e))
            for i,e in enumerate(tuple(self.nodes)):
                if used>=allow: return (*self.extract(root),used)
                e=self.canonical(e)
                if len(e)==1: continue
                op,u,v=e; a,b=members.get(u,[]),members.get(v,[])
                used+=1
                # Rationals are a total commutative ring; no variable division.
                def merge(j):
                    nonlocal changed
                    changed=self.union(i,j) or changed
                def atom(t): return self.node((t,))
                try:
                    za=("0",) in a; zb=("0",) in b; ua=("1",) in a; ub=("1",) in b
                    if op=="add" and (za or zb): merge(v if za else u)
                    if op=="mul":
                        if za or zb: merge(atom("0"))
                        if ua or ub: merge(v if ua else u)
                    if op=="sub" and u==v: merge(atom("0"))
                    if op=="sub" and zb: merge(u)
                    ca=next((Q(x[0]) for x in a if len(x)==1 and x[0] not in vs),None)
                    cb=next((Q(x[0]) for x in b if len(x)==1 and x[0] not in vs),None)
                    if ca is not None and cb is not None:
                        val=ca+cb if op=="add" else ca-cb if op=="sub" else ca*cb
                        if max(val.numerator.bit_length(),val.denominator.bit_length())<=64: merge(atom(str(val)))
                    if op in ("add","sub"):
                        for l in a[:12]:
                            if len(l)!=3 or l[0]!="mul": continue
                            for r in b[:12]:
                                if len(r)!=3 or r[0]!="mul": continue
                                pairs=[(l[1],l[2]),(l[2],l[1])]
                                for common,other in pairs:
                                    if common==r[1] or common==r[2]:
                                        rest=r[2] if common==r[1] else r[1]
                                        merge(self.node(("mul",common,self.node((op,other,rest)))))
                except ValueError: break
            self.rebuild()
            cost,t=self.extract(root)
            if cost is not None and cost<=limit or not changed: break
        return (*self.extract(root),used)

def _symbol(t,vs,memo):
    if t in memo: return memo[t]
    n=len(vs); zero=(0,)*n
    if type(t) is str:
        if t in vs: r={tuple(int(s==t) for s in vs):Q(1)}
        else: r={zero:Q(t)} if Q(t) else {}
    else:
        a=_symbol(t[1],vs,memo); b=_symbol(t[2],vs,memo)
        if t[0]=="mul":
            r={}
            for i,c in a.items():
                for j,d in b.items():
                    k=tuple(u+v for u,v in zip(i,j)); r[k]=r.get(k,0)+c*d
        else:
            sg=1 if t[0]=="add" else -1; r=dict(a)
            for e,c in b.items(): r[e]=r.get(e,0)+sg*c
        r={e:c for e,c in r.items() if c}
    memo[t]=r
    return r

def _separate(a,b,n):
    """Reduce a nonzero Q-polynomial one variable at a time; degree+1 exact
    integer choices suffice to preserve nonzeroness by the root-count bound."""
    diff=dict(a)
    for e,w in b.items(): diff[e]=diff.get(e,0)-w
    diff={e:w for e,w in diff.items() if w}
    if not diff: return None
    x=[]
    for _ in range(n):
        for u in range(max(e[0] for e in diff)+1):
            small={}
            for e,w in diff.items(): small[e[1:]]=small.get(e[1:],0)+w*u**e[0]
            small={e:w for e,w in small.items() if w}
            if small:
                x.append(u); diff=small; break
    return tuple(x)

def _cegis(src,vs,limit,cap):
    seen=set(); symbols={}; points=[(0,)*len(vs),(1,)*len(vs)]
    truth=_symbol(src,vs,symbols)
    def val(t,x): return _at(t,dict(zip(vs,x)))
    def leaves(t):
        if type(t) is str: yield t
        else: yield from leaves(t[1]); yield from leaves(t[2])
    atoms=tuple(dict.fromkeys(("0","1",*vs,*leaves(src))))
    levels=[]; used=0; steps=[]
    def examine(t):
        nonlocal used
        if t in seen: return False
        used+=1; seen.add(t)
        if any(val(t,x)!=val(src,x) for x in points): return False
        diff=_separate(truth,_symbol(t,vs,symbols),len(vs))
        if diff is not None:
            points.append(diff); steps.append(list(diff)); return False
        return True
    for cost in range(min(limit,5)+1):
        pool=[]
        if cost==0: it=iter(atoms)
        else:
            def candidates():
                for i in range(cost):
                    j=cost-1-i
                    for a in levels[i]:
                        for b in levels[j]:
                            for op in OPS:
                                if op!="sub" and (i>j or (i==j and repr(a)>repr(b))): continue
                                yield op,a,b
            it=candidates()
        for t in it:
            if used>=cap: return None,used,steps
            if examine(t): return t,used,steps
            pool.append(t)
        levels.append(pool)
    return None,used,steps

def discover(p,*,budget,ablate=()):
    used=0; trace=[]; counter=[]
    def result(t=None,reason="work or closure limit"):
        cert=None if t is None else {"kind":"rational_circuit_identity_v1","expression":_show(t),"operations":_cost(t)}
        checked=cert is not None and check(p,cert)
        return {"status":"verified" if checked else "open","verified":checked,"certificate":cert if checked else None,
                "result":{"equivalent":True,"operations":_cost(t)} if checked else None,"work_used":used,"reason":reason,
                "attribution":"FORGE bounded rational circuit synthesis","search":trace,"refinements":counter}
    try: src,vs,limit=_obj(p)
    except (ValueError,KeyError,TypeError,IndexError,ArithmeticError,AttributeError): return result(reason="unsupported expression")
    if type(budget) is not int or budget<1: return result(reason="no work units")
    cap=min(4096,budget); used=1
    if _cost(src)<=limit: return result(src,"source already satisfies the requested bound")
    if "equality_saturation" not in ablate and used<cap:
        eg=EGraph(); root=eg.build(src); allowance=cap-used if "cegis" in ablate else min(256,max(1,(cap-used)//2))
        cost,t,work=eg.saturate(root,vs,limit,allowance); used+=work
        trace.append({"method":"equality_saturation","nodes":len(eg.nodes),"work":work,"extracted_ops":cost})
        if t is not None and cost<=limit: return result(t,"extracted from bounded ring e-class")
    if "cegis" not in ablate and used<cap:
        t,work,counter=_cegis(src,vs,limit,cap-used); used+=work
        trace.append({"method":"cegis","work":work,"counterexamples":len(counter)})
        if t is not None: return result(t,"synthesized under CEGIS and replayed on the complete determining grid")
    return result()
