"""Typed operator invention on finite rational linear models.

A source contains actual linear actions, not a preselected theorem name.
A single action yields a synthesized monic polynomial instruction. Multiple
possibly noncommuting actions give an output-equivalent, *minimal* linear
machine for arbitrary future words. No source manuscripts, host calls, fitted
values or evaluations of generated Python. Search is incomplete outside this
language. Matrix A acts on a column by (Ax)[i] = sum_j A[i,j] x[j].
"""
from collections import deque
from fractions import Fraction as Q
from hashlib import sha256
import json
import re

MAX_N, MAX_ACTIONS, MAX_BITS = 24, 12, 4096
ZERO = Q(0)
ONE = Q(1)
ERR = (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError)

def need(condition,msg):
    if not condition: raise ValueError(msg)

def rat(x):
    if type(x) is str:
        need(len(x)<=1300 and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?",x), "exact rational required")
    else: need(type(x) in (Q,int), "floats and booleans are not exact inputs")
    v=x if type(x) is Q else Q(x)
    return bound(v)

def bound(v):
    need(max(v.numerator.bit_length(),v.denominator.bit_length())<=MAX_BITS,"rational width limit")
    return v

def vec(x,n):
    need(type(x) in (tuple,list) and len(x)==n, "dimension mismatch")
    return tuple(rat(a) for a in x)

def mat(x,n,m):
    need(type(x) in (tuple,list) and len(x)==n,"matrix row count")
    return tuple(vec(row,m) for row in x)

def src(A):
    need(type(A) in (tuple,list) and 1<=len(A)<=MAX_N,"bounded nonempty square matrix required")
    return mat(A,len(A),len(A))

def dump(x):
    if type(x) in (tuple,list): return [dump(a) for a in x]
    if type(x) is dict:return {k:dump(v) for k,v in x.items()}
    return str(x) if type(x) is Q else x

def dig(x):
    return sha256(json.dumps(dump(x),sort_keys=True,separators=(',',':')).encode()).hexdigest()

class Meter:
    def __init__(self,budget):
        need(type(budget) is int and 0<=budget<=1000000,"invalid logical budget")
        self.work=0;self.budget=budget
    def pay(self,n):
        if self.work+n>self.budget:raise ValueError("work budget exhausted")
        self.work+=n

def dot(a,b):
    """Exact sparse dot; retain the legacy product and final-sum bit bounds.

    Integer products use Python integers (not floats or machine words).
    Fractions are reduced before their bit bound is tested. As in v1, partial
    sums may cancel: the sum bound applies only to the final exact value.
    """
    integral=0
    fractional=None
    for x,y in zip(a,b):
        xn=x.numerator; yn=y.numerator
        if not xn or not yn:continue
        if x.denominator==1 and y.denominator==1:
            p=xn*yn
            if p.bit_length()>MAX_BITS:raise ValueError("rational width limit")
            integral+=p
        else:
            p=bound(x*y)
            fractional=p if fractional is None else fractional+p
    if fractional is None:
        if integral.bit_length()>MAX_BITS:raise ValueError("rational width limit")
        return Q(integral) if integral else ZERO
    return bound(fractional+integral if integral else fractional)

def mv(A,x,m):
    m.pay(len(A)*max(1,len(x)))
    return tuple(dot(row,x) for row in A)

def trans(A,n):
    return tuple(tuple(row[i] for row in A) for i in range(n))

def eye(n):return tuple(tuple(ONE if i==j else ZERO for j in range(n)) for i in range(n))

class Basis:
    """On insertion retain original vector, pivot echelon and origin coordinates."""
    def __init__(self,m):
        self.orig=[];self.piv=[];self.echelon=[];self.coords=[];self.m=m
    def insert(self,x):
        v=list(x);k=len(self.orig); coeff=[ZERO]*k
        for p,u,t in zip(self.piv,self.echelon,self.coords):
            y=v[p]
            if y:
                self.m.pay(len(v)+len(t))
                v=[bound(a-y*b) for a,b in zip(v,u)]
                for i,b in enumerate(t):coeff[i]=bound(coeff[i]+y*b)
        p=next((i for i,a in enumerate(v) if a),None)
        if p is None:return tuple(coeff)
        self.m.pay(len(v)+k+1)
        pivot=v[p];self.piv.append(p);self.echelon.append(tuple(bound(a/pivot) for a in v))
        self.coords.append(tuple(bound(-a/pivot) for a in coeff)+(bound(ONE/pivot),))
        self.orig.append(x)
        return None

def full_step(A,x,m):
    """x flattens a row-major matrix. Compute its left product by A."""
    n=len(A); S=tuple(x[i*n:(i+1)*n] for i in range(n));cols=trans(S,n)
    result=tuple(mv(A,c,m) for c in cols)
    return tuple(t for row in trans(result,n) for t in row)

def orbit_seed(A,seed):
    n=len(A)
    return (tuple(t for row in eye(n) for t in row),full_step) if seed is None else (vec(seed,n),mv)

def instruction(c):
    return {"op":"linear_recurrence","ordering":"oldest_first",
            "body":{"op":"sum","terms":[{"op":"scale","coefficient":str(q),"argument":{"op":"lag","index":i}}
                for i,q in enumerate(c) if q]},"order":len(c)}

def independent_minor(rows):
    n=len(rows)
    if not n:return True
    M=[list(r) for r in rows]
    for j in range(n):
        i=next((i for i in range(j,n) if M[i][j]),None)
        if i is None:return False
        M[j],M[i]=M[i],M[j]
        for i in range(j+1,n):
            if not M[i][j]:continue
            k=bound(M[i][j]/M[j][j])
            for h in range(j,n):M[i][h]=bound(M[i][h]-k*M[j][h])
    return True

def discover(matrix,seed=None,*,budget=100000):
    m=None
    try:
        m=Meter(budget);A=src(matrix); x,step=orbit_seed(A,seed); b=Basis(m)
        for k in range(len(A)+1):
            c=b.insert(x)
            if c is not None:break
            x=step(A,x,m)
        else:raise ValueError("no relation in bounded orbit")
        cert={"kind":"orbit_relation.v1","source":dig([A,None if seed is None else vec(seed,len(A))]),
              "coefficients":dump(c),"independence_rows":b.piv,"program":instruction(c)}
        need(verify(matrix,seed,cert),"independent replay rejected candidate")
        return {"status":"verified","work":m.work,"certificate":cert,"program":cert["program"],
                "scope":"all iterates of the supplied linear action" if seed is None else "all iterates on the declared seed"}
    except ERR as exc:return {"status":"open","work":m.work if m else 0,"reason":str(exc)[:150]}

def verify(matrix,seed,cert):
    try:
        A=src(matrix);x,step=orbit_seed(A,seed);m=Meter(1000000)
        need(type(cert) is dict and set(cert)=={"kind","source","coefficients","independence_rows","program"}
             and cert["kind"]=="orbit_relation.v1" and cert["source"]==dig([A,None if seed is None else vec(seed,len(A))]),"scope mismatch")
        c=cert["coefficients"];need(type(c) is list and len(c)<=len(A),"degree");c=vec(c,len(c))
        need(json.dumps(cert["program"],sort_keys=True)==json.dumps(instruction(c),sort_keys=True),"program mismatch")
        p=cert["independence_rows"]
        need(type(p) is list and len(p)==len(c) and all(type(i) is int and 0<=i<len(x) for i in p)
             and len(set(p))==len(p),"bad independence witness")
        basis=[]
        for _ in c:basis.append(x);x=step(A,x,m)
        need(all(x[j]==dot(c,[v[j] for v in basis]) for j in range(len(x))),"failed polynomial identity")
        return independent_minor([[v[i] for v in basis] for i in p])
    except ERR:return False

def term(matrix,seed,certificate,index,*,budget=100000):
    """Execute a checked recurrence by reducing X^index modulo its monic relation."""
    need(type(index) is int and 0<=index<2**32 and verify(matrix,seed,certificate),"invalid term or receipt")
    A=src(matrix);x,step=orbit_seed(A,seed);c=vec(certificate["coefficients"],len(certificate["coefficients"]))
    n=len(c);m=Meter(budget)
    if not n:return dump(x)
    def product(a,b):
        m.pay(2*n*n)
        t=[ZERO]*(2*n-1)
        for i,u in enumerate(a):
            for j,v in enumerate(b):t[i+j]=bound(t[i+j]+u*v)
        for i in range(2*n-2,n-1,-1):
            for j,q in enumerate(c):t[i-n+j]=bound(t[i-n+j]+t[i]*q)
        return t[:n]
    y=[ONE]+[ZERO]*(n-1); z=[ZERO,ONE]+[ZERO]*(n-2) if n>1 else [c[0]]
    while index:
        if index&1:y=product(y,z)
        index//=2
        if index:z=product(z,z)
    basis=[x]
    for _ in range(n-1):basis.append(step(A,basis[-1],m))
    m.pay(n*len(x));v=tuple(dot(y,[w[j] for w in basis]) for j in range(len(x)))
    if seed is None:return dump([v[i*len(A):(i+1)*len(A)] for i in range(len(A))])
    return dump(v)

def action_input(actions,seed,observation):
    need(type(actions) is dict and 1<=len(actions)<=MAX_ACTIONS and
         all(type(k) is str and 0<len(k)<=96 for k in actions),"action vocabulary")
    M={k:src(actions[k]) for k in sorted(actions)}
    n=len(next(iter(M.values())))
    need(all(len(A)==n for A in M.values()),"inconsistent action dimension")
    return M,vec(seed,n),vec(observation,n)

def orbit(M,start,m,dual=False):
    """BFS closes under all actions; coordinates propagate to arbitrary words."""
    B=Basis(m); words=[]; edges={k:[] for k in M}
    if B.insert(start) is not None:return B,words,{k:() for k in M}
    words.append(())
    cursor=0
    while cursor<len(B.orig):
        x=B.orig[cursor];w=words[cursor];cursor+=1
        for k,A in M.items():
            y=mv(A,x,m);row=B.insert(y)
            if row is None:
                words.append((k,)+w if dual else w+(k,))
                row=tuple([ZERO]*(len(words)-1)+[ONE])
            edges[k].append(row)
    r=len(B.orig)
    return B,words,{k:trans(tuple(v+(ZERO,)*(r-len(v)) for v in V),r) for k,V in edges.items()}

def fold_program(C,z,l):
    return {"op":"iterate_named_linear","model":"column","actions":dump(C),
            "initial":dump(z),"observe":dump(l)}

def discover_actions(actions,seed,observation,*,budget=100000):
    m=None
    try:
        m=Meter(budget);M,x,y=action_input(actions,seed,observation)
        R,paths,B=orbit(M,x,m);r=len(R.orig)
        yR=tuple(dot(y,v) for v in R.orig)
        O,suffix,dual=orbit({k:trans(A,r) for k,A in B.items()},yR,m,True);d=len(O.orig)
        T={k:trans(A,d) for k,A in dual.items()}
        z=tuple(v[0] for v in O.orig); l=tuple([ONE]+[ZERO]*(d-1)) if d else ()
        prog=fold_program(T,z,l)
        cert={"kind":"observable_machine.v1","source":dig([M,x,y]),"program":prog,
              "reachable_words":dump(paths),"reachable_actions":dump(B),
              "independent_prefixes":[list(paths[i]) for i in O.piv],"independent_suffixes":dump(suffix)}
        need(verify_actions(M,x,y,cert),"original-action replay rejected candidate")
        return {"status":"verified","certificate":cert,"program":prog,"work":m.work,
                "source_dimension":len(x),"reachable_dimension":r,"minimal_dimension":d,
                "scope":"all finite words over the declared action alphabet, exact rational linear realizations"}
    except ERR as exc:return {"status":"open","reason":str(exc)[:150],"work":m.work if m else 0}

def _path(M,x,w,m,maxlen):
    need(type(w) in (list,tuple) and len(w)<=maxlen,"word length")
    for k in w:
        need(type(k) is str and k in M,"unknown action")
        x=mv(M[k],x,m)
    return x

class _ReplayPaths:
    """Prefix sharing restricted to one locally parsed model and one seed.

    Each cache hit is still charged dense logical work, exactly as _path.
    Use only for the bounded certificate witnesses, not arbitrary user words.
    """
    def __init__(self,M,x,m):
        self.M,self.m,self.cache=M,m,{():x}
        self.n=len(x)

    def read(self,w,maxlen):
        need(type(w) in (list,tuple) and len(w)<=maxlen,"word length")
        prefix=()
        for k in w:
            need(type(k) is str and k in self.M,"unknown action")
            nxt=prefix+(k,)
            if nxt in self.cache:
                self.m.pay(self.n*max(1,self.n))
            else:
                self.cache[nxt]=mv(self.M[k],self.cache[prefix],self.m)
            prefix=nxt
        return self.cache[prefix]

def _program(prog,keys,n):
    need(type(prog) is dict and set(prog)=={"op","model","actions","initial","observe"}
         and prog["op"]=="iterate_named_linear" and prog["model"]=="column","wrong typed program")
    d=len(prog["initial"]);need(0<=d<=n and type(prog["actions"]) is dict and set(prog["actions"])==set(keys),"actions/width")
    return {k:mat(v,d,d) for k,v in prog["actions"].items()},vec(prog["initial"],d),vec(prog["observe"],d)

def verify_actions(actions,seed,observation,cert):
    """Check an intertwining simulation and an independently nonsingular Hankel minor."""
    try:
        M,x,y=action_input(actions,seed,observation);n=len(x);m=Meter(1000000)
        need(type(cert) is dict and set(cert)=={"kind","source","program","reachable_words","reachable_actions",
            "independent_prefixes","independent_suffixes"} and cert["kind"]=="observable_machine.v1"
            and cert["source"]==dig([M,x,y]),"source mismatch")
        T,z,l=_program(cert["program"],M,n);d=len(z)
        paths=cert["reachable_words"];need(type(paths) is list and len(paths)<=n,"reachability witness size")
        source_paths=_ReplayPaths(M,x,m); target_paths=_ReplayPaths(T,z,m)
        R=[source_paths.read(w,n) for w in paths]
        Z=[target_paths.read(w,n) for w in paths];r=len(R)
        need(r>0 and paths[0]==[] or r==0 and not any(x) and not d,"invalid seed witness")
        need(type(cert["reachable_actions"]) is dict and set(cert["reachable_actions"])==set(M),"transition witnesses")
        for j in range(r):need(dot(y,R[j])==dot(l,Z[j]),"observable mismatch")
        for k in M:
            B=mat(cert["reachable_actions"][k],r,r)
            for j in range(r):
                coeff=[row[j] for row in B]
                for V,S in ((R,M),(Z,T)):
                    v=mv(S[k],V[j],m)
                    need(all(v[h]==dot(coeff,[u[h] for u in V]) for h in range(len(v))),"intertwining failed")
        pre,suf=cert["independent_prefixes"],cert["independent_suffixes"]
        need(type(pre) is list and type(suf) is list and len(pre)==d==len(suf),"invalid lower bound dimension")
        columns=[source_paths.read(w,n) for w in pre]
        dual={k:trans(A,n) for k,A in M.items()}
        dual_paths=_ReplayPaths(dual,y,m)
        rows=[dual_paths.read(list(reversed(w)),n) for w in suf if type(w) is list]
        need(len(rows)==d,"invalid suffix declaration")
        return independent_minor([[dot(row,col) for col in columns] for row in rows])
    except ERR:return False

def execute_word(program,word,*,budget=100000):
    """Interpret a bounded declarative fold, independent of its proof of provenance."""
    M,x,y=_program(program,program["actions"],MAX_N)
    return str(dot(y,_path(M,x,word,Meter(budget),65536)))

def _pair(actions,seed,observation,program):
    M,x,y=action_input(actions,seed,observation); T,z,l=_program(program,M,MAX_N)
    n,d=len(x),len(z)
    S={k:tuple(row+(ZERO,)*d for row in M[k])+tuple((ZERO,)*n+row for row in T[k]) for k in M}
    return S,x+z,y+tuple(-a for a in l),dig([M,x,y,program])


def transport_program(actions,seed,observation,program,*,budget=100000):
    """All-word equivalence or an *actual* separating word; no minimum claim.

    Works across different dimensions/presentations and does not need the
    original solver or prior source. A failed program is not evidence against
    its source theory. Search closes independent reachable prefixes only.
    """
    m=None
    try:
        m=Meter(budget);S,x,y,source=_pair(actions,seed,observation,program)
        R=Basis(m); paths=[]; edges={k:[] for k in S}; queue=deque([((),x)])
        def finish(cert,matched):
            need(verify_transport(actions,seed,observation,program,cert),"candidate transfer rejected")
            return {"status":"verified" if matched else "refuted", "work":m.work,"certificate":cert,
                    "scope":"equivalence of outputs on every word" if matched else "inequivalence on one checked word"}
        if R.insert(x) is not None:queue.clear()
        while queue:
            w,v=queue.popleft();paths.append(w)
            m.pay(len(y))
            if dot(y,v):
                return finish({"kind":"word_transfer.counterexample.v1","source":source,"word":list(w)},False)
            for k,A in S.items():
                u=mv(A,v,m); c=R.insert(u)
                if c is None:
                    queue.append((w+(k,),u))
                    c=(ZERO,)*(len(R.orig)-1)+(ONE,)
                edges[k].append(c)
        r=len(R.orig)
        transitions={k:trans(tuple(u+(ZERO,)*(r-len(u)) for u in cols),r) for k,cols in edges.items()}
        return finish({"kind":"word_transfer.identity.v1","source":source,"prefixes":dump(paths),
                       "actions_on_joint_span":dump(transitions)},True)
    except ERR as exc:return {"status":"open","work":m.work if m else 0,"reason":str(exc)[:150]}


def verify_transport(actions,seed,observation,program,certificate):
    try:
        S,x,y,key=_pair(actions,seed,observation,program); m=Meter(1000000);n=len(x)
        need(type(certificate) is dict and certificate.get("source")==key,"source/candidate mismatch")
        if certificate.get("kind")=="word_transfer.counterexample.v1":
            return set(certificate)=={"kind","source","word"} and bool(dot(y,_path(S,x,certificate["word"],m,n)))
        need(set(certificate)=={"kind","source","prefixes","actions_on_joint_span"}
             and certificate["kind"]=="word_transfer.identity.v1","bad proof type")
        paths=certificate["prefixes"]
        need(type(paths) is list and len(paths)<=n,"bad subspace size")
        joint_paths=_ReplayPaths(S,x,m)
        R=[joint_paths.read(w,n) for w in paths];r=len(R)
        need((r==0 and not any(x)) or (r and paths[0]==[]),"initial state not covered")
        need(all(dot(y,b)==0 for b in R),"distinguishing observable")
        B=certificate["actions_on_joint_span"]
        need(type(B) is dict and set(B)==set(S),"missing generator")
        for k,A in S.items():
            C=mat(B[k],r,r)
            for j,v in enumerate(R):
                u=mv(A,v,m)
                need(all(u[i]==dot([col[i] for col in R],[row[j] for row in C]) for i in range(n)),
                     "joint span is not invariant")
        return True
    except ERR:return False
