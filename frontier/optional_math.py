"""Backend adapters for bounded mathematical data; check answers independently.

Integers, finite simple graphs and Q[x] coefficient vectors only. There is no
generic interpreter or user-supplied command. Installed backends are trusted
binaries. A missing backend and an unproved negative claim stay distinct.
"""
from collections import deque
from fractions import Fraction as Q
from itertools import combinations
from math import lcm
import json, os, re, shutil, sys, tempfile
from pathlib import Path
from .limited import run

MATRIX={
  "sympy":{"polynomial_gcd"}, "flint":{"polynomial_gcd"},
  "sage":{"polynomial_gcd"}, "gp":{"polynomial_gcd"}, "singular":{"polynomial_gcd"},
  "gap":{"permutation_order"}, "networkx":{"graph_distance"},
  "scipy":{"independent_set"}, "z3":{"bounded_linear_witness"}, "cvc5":{"bounded_linear_witness"},
}
ALIASES={"sageMath":"sage","pari-gp":"gp","python-flint":"flint","z3-solver":"z3","Singular":"singular","NetworkX":"networkx"}

def integer(i,a,b):
    if type(i) is not int or not a<=i<=b:
        raise ValueError("integer parameter out of scope")
    return i
def vec(v,a,b,limit):
    if type(v) is not list or not 1<=len(v)<=limit:
        raise ValueError("integer vector length")
    return [integer(x,a,b) for x in v]

def request_for(d,op):
    q={"operation":op}
    if op=="polynomial_gcd":
        q["a"],q["b"]=(vec(d[k],-(2**32),2**32,25) for k in ("a","b"))
    elif op=="permutation_order":
        p=vec(d["permutation"],1,64,64)
        if sorted(p)!=list(range(1,len(p)+1)): raise ValueError("not a permutation")
        q["permutation"]=p
    elif op in ("graph_distance","independent_set"):
        n=q["vertices"]=integer(d["vertices"],1,12 if op=="independent_set" else 128)
        E=set()
        if type(d["edges"]) is not list or len(d["edges"])>4096: raise ValueError("graph edges")
        for edge in d["edges"]:
            p=vec(edge,0,n-1,2)
            if len(p)!=2 or p[0]==p[1]: raise ValueError("simple graph edge")
            E.add(tuple(sorted(p)))
        q["edges"]=[list(e) for e in sorted(E)]
        if op=="graph_distance":
            q["source"]=integer(d["source"],0,n-1);q["target"]=integer(d["target"],0,n-1)
    elif op=="bounded_linear_witness":
        l,h=(vec(d[k],-1000000,1000000,12) for k in ("lower","upper"))
        if len(l)!=len(h) or any(a>b for a,b in zip(l,h)): raise ValueError("variable bounds")
        rows=d["rows"]
        if type(rows) is not list or len(rows)>64: raise ValueError("linear constraints")
        q.update(lower=l,upper=h,rows=[])
        for row in rows:
            if type(row) is not list or len(row)!=3 or row[0] not in ("eq","le"):
                raise ValueError("linear row")
            c=vec(row[1],-1000000,1000000,12)
            if len(c)!=len(l): raise ValueError("linear row dimension")
            q["rows"].append([row[0],c,integer(row[2],-10**12,10**12)])
    return q

def trim(a):
    a=list(a)
    while a and not a[-1]: a.pop()
    return a

def gcd_exact(a,b):
    a,b=trim(map(Q,a)),trim(map(Q,b))
    while b:
        p=a[:]
        while len(p)>=len(b):
            k=len(p)-len(b);c=p[-1]/b[-1]
            for j,v in enumerate(b): p[k+j]-=c*v
            p=trim(p)
        a,b=b,p
    return [x/a[-1] for x in a] if a else []

def qparse(x):
    if type(x) is str and len(x)<=1024 and re.fullmatch(r"[+-]?[0-9]+(/[0-9]+)?",x):
        return Q(x)
    if type(x) is int and x.bit_length()<=4096:
        return Q(x)
    raise ValueError("rational coefficient")

def certify(d,a):
    op=d["operation"]
    if op=="polynomial_gcd":
        if type(a) is not list or len(a)>25: return None
        p=trim(map(qparse,a))
        if p: p=[c/p[-1] for c in p]
        if p==gcd_exact(d["a"],d["b"]): return {"coefficients":[str(c) for c in p] or ["0"]}
    elif op=="permutation_order":
        p=d["permutation"];seen=set();ord_=1
        for i in range(1,len(p)+1):
            k=0
            while i not in seen:
                seen.add(i);k+=1;i=p[i-1]
            if k: ord_=lcm(ord_,k)
        if type(a) is int and a==ord_: return {"order":ord_}
    elif op=="graph_distance":
        n,s,t=d["vertices"],d["source"],d["target"]
        A=[set() for _ in range(n)]
        for u,v in d["edges"]: A[u].add(v);A[v].add(u)
        distance={s:0};queue=deque([s])
        while queue:
            u=queue.popleft()
            for v in A[u]:
                if v not in distance: distance[v]=distance[u]+1;queue.append(v)
        if t not in distance and a is None: return {"distance":None}
        if (t in distance and type(a) is list and len(a)==distance[t]+1 and a[0]==s and a[-1]==t
                and all(type(i) is int and 0<=i<n for i in a)
                and all(v in A[u] for u,v in zip(a,a[1:]))):
            return {"distance":distance[t],"path":a}
    elif op=="independent_set":
        n=d["vertices"]; E={tuple(e) for e in d["edges"]}
        ind=lambda v:not any(p in E for p in combinations(sorted(v),2))
        if (type(a) is list and all(type(i) is int and 0<=i<n for i in a) and len(set(a))==len(a)
                and ind(a) and not any(ind(v) for v in combinations(range(n),len(a)+1))):
            return {"maximum":len(a),"witness":a}
    elif op=="bounded_linear_witness" and type(a) is list and len(a)==len(d["lower"]):
        if not all(type(x) is int and l<=x<=h for x,l,h in zip(a,d["lower"],d["upper"])): return None
        for tag,c,v in d["rows"]:
            z=sum(x*k for x,k in zip(a,c))
            if (z!=v if tag=="eq" else z>v): return None
        return {"assignment":a}
    return None

def _program(backend,d):
    script=str(Path(__file__).resolve().with_name("backend_worker.py"))
    if backend in ("sympy","flint","networkx","scipy","z3","cvc5"):
        flag="-sB" if os.environ.get("FRONTIER_TRUSTED_PYTHONPATH") else "-IB"
        return ([sys.executable,flag,script,backend],json.dumps(d))
    binary=shutil.which("Singular" if backend=="singular" else backend)
    if not binary: return (None,None)
    if backend=="sage": return ([binary,"-python","-IB",script,"sage"],json.dumps(d))
    if backend=="gp":
        a,c=(str(d[k]).replace(" ","") for k in ("a","b"))
        return ([binary,"-fq"],f"print(Vecrev(gcd(Polrev({a}),Polrev({c}))));quit\n")
    if backend=="gap":
        return ([binary,"-q"],"Print(Order(PermList("+str(d["permutation"])+"))); QUIT;\n")
    if backend=="singular":
        poly=lambda a:"+".join(f"({c})*x^{i}" for i,c in enumerate(a))
        inp=f"ring rr=0,x,dp; poly p={poly(d['a'])}; poly q={poly(d['b'])}; poly g=gcd(p,q); while(g!=0){{ print(string(deg(g))+\":\"+string(leadcoef(g)));g=g-lead(g);}} quit;\n"
        return ([binary,"-q"],inp)
    return (None,None)

def _parse(backend,out):
    if backend=="gp":
        line=out.strip()
        if re.fullmatch(r"\[[ 0-9+/,\-]*\]",line):
            return [] if not line[1:-1].strip() else [a.strip() for a in line[1:-1].split(",")]
        raise ValueError("unrecognized PARI output")
    if backend=="gap": return int(out.strip())
    if backend=="singular":
        result=["0"]*25
        for l in out.strip().splitlines():
            m=re.fullmatch(r"([0-9]+):([+\-0-9/]+)",l.strip())
            if m is None: raise ValueError("unrecognized Singular output")
            result[integer(int(m[1]),0,24)]=m[2]
        return result
    row=json.loads(out)
    if row.get("ok") is True: return row["result"]
    return row

def invoke_backend(d):
    backend=d.get("backend"); op=d.get("operation")
    if type(backend) is not str or type(op) is not str: raise ValueError("backend and operation")
    backend=ALIASES.get(backend,backend)
    if op not in MATRIX.get(backend,()): return {"status":"unsupported","backend":backend,"operation":op}
    r={"backend":backend,"operation":op}
    q=request_for(d,op)
    seconds=integer(d.get("seconds",8),1,30)
    argv,stdin=_program(backend,q)
    if argv is None: return dict(r,status="unavailable")
    trusted=os.environ.get("FRONTIER_TRUSTED_PYTHONPATH","")
    env={}
    if trusted:
        if any(not Path(p).is_absolute() or not Path(p).is_dir() for p in trusted.split(os.pathsep)):
            raise ValueError("operator's trusted dependency directories must be absolute")
        env["PYTHONPATH"]=trusted
    try:
        with tempfile.TemporaryDirectory() as p:
            run_result=run(argv,stdin,p,seconds=seconds,memory_mib=2048,trusted_env=env)
    except OSError:
        return dict(r,status="unavailable")
    if run_result["status"]!="finished": return dict(r,status=run_result["status"])
    if run_result.get("code") or run_result.get("stderr","").strip():
        return dict(r,status="unverified")
    try:
        a=_parse(backend,run_result["stdout"])
        if isinstance(a,dict): return dict(r,status=a.get("status","unverified"))
        checked=certify(q,a)
    except (TypeError,ValueError,ZeroDivisionError,KeyError,IndexError):
        return dict(r,status="unverified")
    if checked is not None: return dict(r,status="verified",level="E2",evidence=checked)
    if op=="bounded_linear_witness" and isinstance(a,str) and a.lower()=="unsat":
        return dict(r,status="open",reason="backend unsatisfiability has no independent certificate")
    return dict(r,status="unverified")

