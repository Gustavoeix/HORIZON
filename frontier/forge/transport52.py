"""Learn a minimal observable state space over Q, with independently replayed proofs.

Column convention: x' = Tx and output = Hx. This is *not* a coordinate
partition: a discovered coordinate may be any signed rational linear form.
The rank lower bound is over every linear quotient valid for all source
states, not the generally smaller minimal realization for one initial state.
"""
from fractions import Fraction as F
from collections import deque
import re
from .ir import digest

MAX_N = 32
MAX_M = 16
MAX_BITS = 2048
TAG = "observable_quotient.v1"
DIFF = "observable_equivalence.v1"


class Limit(ValueError):
    pass


def need(x, why):
    if not x:
        raise ValueError(why)


def bounded(x):
    if max(x.numerator.bit_length(), x.denominator.bit_length()) > MAX_BITS:
        raise Limit("exact intermediate exceeds rational width")
    return x


def q(x):
    if type(x) is int:
        return bounded(F(x))
    need(type(x) is str and len(x) <= 1240 and
         re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?", x), "expected an exact rational")
    return bounded(F(x))


def vector(x, n):
    need(type(x) is list and len(x) == n, "vector shape mismatch")
    return [q(a) for a in x]


def mat(x, r, c):
    need(type(x) is list and len(x) == r, "matrix shape mismatch")
    return [vector(a, c) for a in x]


def source(T,x,H):
    need(type(T) is list and 0 < len(T) <= MAX_N, "state dimension outside 1..32")
    need(type(H) is list and 0 < len(H) <= MAX_M, "observation count outside 1..16")
    n = len(T)
    return mat(T,n,n),vector(x,n),mat(H,len(H),n)


def enc(x):
    return [enc(a) for a in x] if isinstance(x,(tuple,list)) else str(x)


def dot(u, v):
    a=F(0)
    for x,y in zip(u,v,strict=True):
        a=bounded(a+bounded(x*y))
    return a


def advance(row,T):
    return [dot(row,col) for col in zip(*T)]


class Meter:
    def __init__(self,n):
        need(type(n) is int and 0 <= n <= 1_000_000, "invalid discovery budget")
        self.left=n; self.used=0
    def pay(self,n):
        if self.left < n: raise Limit("search work budget exhausted")
        self.used+=n; self.left-=n


def _build(T,x,H,budget,actions=None):
    """Streaming row closure. Rows are retained only when rank really grows."""
    n=len(T)
    piv={}; P=[]; origins=[]; todo=deque()
    def reduce(v):
        rem=v.copy(); c=[F(0)]*len(P)
        for j in sorted(piv):
            f=rem[j]
            if not f: continue
            row,a=piv[j]; budget.pay(n+len(a))
            rem=[bounded(s-bounded(f*t)) for s,t in zip(rem,row)]
            for i,ai in enumerate(a): c[i]=bounded(c[i]+bounded(f*ai))
        return rem,c
    def offer(v,origin):
        budget.pay(n)
        rem,c=reduce(v)
        jj=next((j for j,a in enumerate(rem) if a),None)
        if jj is None: return
        f=rem[jj]; idx=len(P)
        piv[jj]=([bounded(a/f) for a in rem],[bounded(-a/f) for a in c]+[bounded(1/f)])
        P.append(v);origins.append(origin);todo.append(idx)
    for j,h in enumerate(H): offer(h,["observable",j])
    ops = [(None,T)] if actions is None else sorted(actions.items())
    steps={k:[] for k,_ in ops}
    while todo:
        i=todo.popleft()
        for k,A in ops:
            budget.pay(n*n)
            nx=advance(P[i],A);steps[k].append(nx)
            offer(nx,["advance",i] if k is None else ["advance",i,k])
    def coordinates(v):
        rem,c=reduce(v)
        if any(rem): raise AssertionError("row closure incomplete")
        return c
    U={k:enc([coordinates(v) for v in vv]) for k,vv in steps.items()}
    C=[coordinates(v) for v in H]
    budget.pay(len(P)*n)
    c={"P":enc(P),"C":enc(C),"y0":enc([dot(row,x) for row in P]),"origins":origins}
    if actions is not None:
        return dict(c,kind=FAMILY,contract=_action_digest(actions,x,H),U=U)
    return dict(c,kind=TAG,contract=digest(enc([T,x,H])),U=U[None])



def _independent(A):
    """Independent fraction elimination, with column selection by left-to-right scan."""
    rows=[r.copy() for r in A]; pos=0
    if not rows:return True
    for j in range(len(rows[0])):
        pivot=next((k for k in range(pos,len(rows)) if rows[k][j]),None)
        if pivot is None:continue
        rows[pos],rows[pivot]=rows[pivot],rows[pos]; r=rows[pos]
        for k in range(pos+1,len(rows)):
            f=bounded(rows[k][j]/r[j]); rows[k]=[bounded(a-bounded(f*b)) for a,b in zip(rows[k],r)]
        pos+=1
        if pos==len(rows):return True
    return False


def verify_transport(matrix, initial, observables, certificate):
    """Independent arithmetic replay, never calls _build or runs discovery."""
    try:
        T,x,H=source(matrix,initial,observables);n=len(T);m=len(H); c=certificate
        need(type(c) is dict and set(c)=={"kind","contract","P","U","y0","C","origins"} and
             c["kind"]==TAG and c["contract"]==digest(enc([T,x,H])),"wrong goal")
        need(type(c["P"]) is list and len(c["P"])<=n,"bad quotient dimension")
        d=len(c["P"]);P=mat(c["P"],d,n);U=mat(c["U"],d,d);C=mat(c["C"],m,d)
        y=vector(c["y0"],d); o=c["origins"]
        need(type(o) is list and len(o)==d and _independent(P),"dependent coordinates")
        # Lower bound: every coordinate must be an actual row of H*T^j.
        for i,v in enumerate(P):
            origin=o[i]
            need(type(origin) is list and len(origin)==2 and type(origin[1]) is int,"bad origin")
            name,j=origin
            if name=="observable":need(0<=j<m and v==H[j],"not an original observable")
            else:need(name=="advance" and 0<=j<i and v==advance(P[j],T),"unfounded recurrence")
            need(y[i]==dot(v,x),"initial point not preserved")
        # Upper bound: each identity is checked against the original columns.
        for j in range(n):
            col=[row[j] for row in P];tc=[row[j] for row in T]
            need(all(dot(U[i],col)==dot(v,tc) for i,v in enumerate(P)),"PT != UP")
            need(all(dot(crow,col)==h[j] for crow,h in zip(C,H)),"H != CP")
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):
        return False


def discover_transport(matrix, initial, observables, *, budget=100000):
    meter=None
    try:
        meter=Meter(budget);T,x,H=source(matrix,initial,observables)
        c=_build(T,x,H,meter)
        if not verify_transport(matrix,initial,observables,c):
            return {"status":"open","work":meter.used,"certificate":None,
                    "reason":"independent replay did not accept within its arithmetic bounds"}
        return {"status":"verified","work":meter.used,"certificate":c,
                "source_dimension":len(T),"quotient_dimension":len(c["P"]),
                "scope":"minimal Q-linear sufficient observations for every state and all times",
                "strict_reduction":len(c["P"])<len(T)}
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError) as exc:
        return {"status":"open","work":meter.used if meter else 0,"certificate":None,"reason":str(exc)}


def _difference(a,b):
    """Compare specified trajectories; permits different dimensions and bases."""
    for s in (a,b):
        need(type(s) is dict and set(s)=={"matrix","initial","observables"},"invalid system packet")
    T,x,H=source(a["matrix"],a["initial"],a["observables"])
    S,y,J=source(b["matrix"],b["initial"],b["observables"])
    n,m=len(T),len(S)
    need(n+m<=MAX_N and len(H)==len(J),"combined shape outside fragment")
    return tuple(enc(z) for z in ([r+[F(0)]*m for r in T]+[[F(0)]*n+r for r in S],
                                   x+y,[r+[-v for v in t] for r,t in zip(H,J)]))


def _witness(c):
    origins=[]
    for i,(label,j) in enumerate(c["origins"]):
        if label=="observable":
            origins.append((j,0))
        else:
            obs,k=origins[j];origins.append((obs,k+1))
    return next(({"observable":o,"time":k,"difference":str(F(a))}
                 for (o,k),a in zip(origins,c["y0"]) if F(a)),None)


def verify_equal(left,right,certificate):
    if type(certificate) is dict and certificate.get("kind")==EQUAL_FAMILY:
        return _verify_equal_actions(left,right,certificate)
    try:
        T,x,H=_difference(left,right);c=certificate
        need(type(c) is dict and set(c)=={"kind","pair","quotient","witness","conclusion"} and c["kind"]==DIFF and
             c["pair"]==digest([left,right]),
             "invalid comparison")
        need(verify_transport(T,x,H,c["quotient"]),"invalid transport")
        witness=_witness(c["quotient"])
        return (digest(c["witness"])==digest(witness) and c["conclusion"]==
                ("equal_all_times" if witness is None else "separated"))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):
        return False


def transfer_equal(left,right,*,budget=100000):
    if (isinstance(left,dict) and "operators" in left) or (isinstance(right,dict) and "operators" in right):
        return _compare_actions(left,right,budget)
    try:
        T,x,H=_difference(left,right)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError) as exc:
        return {"status":"open","certificate":None,"reason":str(exc),"work":0}
    res=discover_transport(T,x,H,budget=budget)
    if res["status"]!="verified":return res
    sub=res["certificate"];w=_witness(sub)
    cert={"kind":DIFF,"pair":digest([left,right]),"quotient":sub,"witness":w,"conclusion":"equal_all_times" if w is None else "separated"}
    if not verify_equal(left,right,cert):return {"status":"open","work":res["work"],"certificate":None}
    return {"status":"verified" if w is None else "refuted","certificate":cert,"work":res["work"],
            "claim":"equality of the selected outputs at all nonnegative integer times from the given initials"}

# Each label is a mathematical state transformation. We reason about every
# finite word over the arbitrary supplied alphabet, not samples up to a depth.
FAMILY="observable_action_quotient.v1"
EQUAL_FAMILY="observable_action_equivalence.v1"


def _action_source(operators,x,H):
    need(type(operators) is dict and 1<=len(operators)<=16 and
         all(type(k) is str and 0<len(k)<=80 for k in operators),"expected 1..16 named actions")
    k=next(iter(operators))
    T,y,J=source(operators[k],x,H);n=len(T)
    return {s:(T if s==k else mat(v,n,n)) for s,v in operators.items()},y,J


def _action_digest(ops,x,H):
    return digest([{k:enc(A) for k,A in ops.items()},enc(x),enc(H)])


def verify_actions(operators,initial,observables,certificate):
    try:
        ops,x,H=_action_source(operators,initial,observables);n=len(x);m=len(H);c=certificate
        need(type(c) is dict and set(c)=={"kind","contract","P","U","y0","C","origins"} and
             c["kind"]==FAMILY and c["contract"]==_action_digest(ops,x,H),"wrong goal")
        need(type(c["P"]) is list and len(c["P"])<=n,"bad quotient dimension")
        d=len(c["P"]);P=mat(c["P"],d,n);C=mat(c["C"],m,d)
        need(type(c["U"]) is dict and set(c["U"])==set(ops),"missing action")
        U={k:mat(v,d,d) for k,v in c["U"].items()}
        y=vector(c["y0"],d);o=c["origins"]
        need(type(o) is list and len(o)==d and _independent(P),"dependent coordinates")
        for i,v in enumerate(P):
            origin=o[i];need(type(origin) is list and len(origin) in (2,3) and
                              type(origin[1]) is int,"bad origin")
            name,j=origin[:2]
            if name=="observable":
                need(len(origin)==2 and 0<=j<m and v==H[j],"not original observable")
            else:
                need(name=="advance" and len(origin)==3 and 0<=j<i and origin[2] in ops and
                     v==advance(P[j],ops[origin[2]]),"unfounded action composition")
            need(y[i]==dot(v,x),"initial projection mismatch")
        for j in range(n):
            col=[row[j] for row in P]
            need(all(dot(crow,col)==h[j] for crow,h in zip(C,H)),"H != CP")
            for k,A in ops.items():
                tc=[row[j] for row in A]
                need(all(dot(U[k][i],col)==dot(v,tc) for i,v in enumerate(P)),
                     "action fails transport")
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):
        return False


def discover_actions(operators,initial,observables,*,budget=100000):
    meter=None
    try:
        meter=Meter(budget);ops,x,H=_action_source(operators,initial,observables)
        c=_build(next(iter(ops.values())),x,H,meter,actions=ops)
        need(verify_actions(operators,initial,observables,c),"independent replay did not accept")
        return {"status":"verified","work":meter.used,"certificate":c,"source_dimension":len(x),
                "quotient_dimension":len(c["P"]),"strict_reduction":len(c["P"])<len(x),
                "scope":"minimal Q-linear quotient for every finite action word and every initial state"}
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError) as exc:
        return {"status":"open","work":meter.used if meter else 0,"certificate":None,"reason":str(exc)}


def _joined(left,right):
    for s in (left,right):
        need(type(s) is dict and set(s)=={"operators","initial","observables"},"expected two action systems")
    A,x,H=_action_source(left["operators"],left["initial"],left["observables"])
    B,y,J=_action_source(right["operators"],right["initial"],right["observables"])
    n,m=len(x),len(y);need(set(A)==set(B) and len(H)==len(J) and n+m<=MAX_N,"incompatible interface")
    ops={k:enc([r+[F(0)]*m for r in A[k]]+[[F(0)]*n+r for r in B[k]]) for k in A}
    return ops,enc(x+y),enc([r+[-v for v in t] for r,t in zip(H,J)])


def _action_witness(c):
    rows=[]
    for i,origin in enumerate(c["origins"]):
        if origin[0]=="observable":rows.append((origin[1],[]))
        else:
            _,j,k=origin;row,word=rows[j]
            # Right multiplication advances the observation backwards; the
            # new label is the first action in chronological execution order.
            rows.append((row,[k]+word))
    return next(({"observable":o,"word":word,"difference":str(F(a))}
                 for (o,word),a in zip(rows,c["y0"]) if F(a)),None)


def _verify_equal_actions(left,right,c):
    try:
        need(set(c)=={"kind","pair","quotient","witness","conclusion"} and
             c["pair"]==digest([left,right]),"comparison changed")
        ops,x,H=_joined(left,right);need(verify_actions(ops,x,H,c["quotient"]),"invalid quotient")
        wi=_action_witness(c["quotient"])
        return (digest(c["witness"])==digest(wi) and c["conclusion"]==
                ("equal_all_words" if wi is None else "separated"))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):
        return False


def _compare_actions(left,right,budget):
    try:
        ops,x,H=_joined(left,right)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError) as exc:
        return {"status":"open","work":0,"reason":str(exc),"certificate":None}
    r=discover_actions(ops,x,H,budget=budget)
    if r["status"]!="verified":return r
    s=r["certificate"];wi=_action_witness(s)
    c={"kind":EQUAL_FAMILY,"pair":digest([left,right]),"quotient":s,"witness":wi,
       "conclusion":"equal_all_words" if wi is None else "separated"}
    if not _verify_equal_actions(left,right,c):return {"status":"open","work":r["work"],"certificate":None}
    return {"status":"verified" if wi is None else "refuted","work":r["work"],"certificate":c,
            "scope":"selected observations on both declared initial states under every finite common action word"}
