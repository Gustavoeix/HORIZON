"""Certified shortcut discovery in constant-coefficient rational recurrences.

(C(E)a=0) + (C=(E-r)Q) + (Q(E)t=Q(E)a[0]*r^n)
+ (first deg Q seeds agree) entails a=t at every nonnegative index.
The verifier uses coefficient reconstruction and degree-bounded interpolation;
it does not replay discovery's polynomial-coefficient expansion. No lattice,
modular, unrestricted program-synthesis, or arbitrary-sequence contract.
"""
from fractions import Fraction as F
from math import comb
import re

from .ir import digest

KIND = "recurrence_shortcut"
TAG = "mra.rational_shift.v1"
WIDTH = 4096
Q_RE = re.compile(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z")


def need(cond, msg):
    if not cond:
        raise ValueError(msg)


class Meter:
    def __init__(self, budget):
        need(type(budget) is int and 0 <= budget <= 2_000_000, "invalid work limit")
        self.limit, self.used = budget, 0

    def tick(self, n=1):
        need(self.used + n <= self.limit, "logical work limit")
        self.used += n


def narrow(v):
    need(max(v.numerator.bit_length(), v.denominator.bit_length()) <= WIDTH,
         "exact arithmetic width limit")
    return v


def rat(x, width=128):
    need(type(x) is int or (type(x) is str and len(x) <= width * 2 + 3 and Q_RE.fullmatch(x)),
         "use signed rational strings or integers; no floating point or booleans")
    q = F(x)
    need(max(q.numerator.bit_length(), q.denominator.bit_length()) <= width, "coefficient width limit")
    return q


def parse(p):
    need(type(p) is dict and set(p) == {"kind","coefficients","initial","target"} and p["kind"] == KIND,
         "expected closed recurrence_shortcut contract")
    c, seed, target = p["coefficients"], p["initial"], p["target"]
    need(type(c) is list and 1 <= len(c) <= 8 and type(seed) is list and len(seed) == len(c),
         "supply 1..8 lag coefficients and their corresponding initial values")
    need(type(target) is list and len(target) <= 6, "expected <=6 exponential-polynomial terms")
    terms = {}
    for term in target:
        need(type(term) is dict and set(term) == {"base","polynomial"}, "invalid target term")
        q, poly = rat(term["base"]), term["polynomial"]
        need(q and q not in terms and type(poly) is list and 1 <= len(poly) <= 5,
             "distinct nonzero rational bases and polynomial degree <=4 required")
        terms[q] = tuple(map(rat,poly))
        need(terms[q][-1], "target needs nonzero leading coefficients; use [] for zero")
    return tuple(map(rat,c)), tuple(map(rat,seed)), terms


def ev(poly,n,m):
    s = F(0)
    for v in reversed(poly):
        m.tick()
        s = narrow(s*n + v)
    return s


def at(terms,n,m):
    s = F(0)
    for q,p in terms.items():
        m.tick()
        s = narrow(s + ev(p,n,m) * narrow(q**n))
    return s


def dot(u,v,m):
    acc = F(0)
    for a,b in zip(u,v):
        m.tick()
        acc = narrow(acc + a*b)
    return acc


def transformed(q,poly,op,m):
    """Coefficients of sum_i op_i q^i P(n+i), using the binomial theorem."""
    d=len(poly)-1
    coeffs=[F(0)]*(d+1)
    for i,w in enumerate(op):
        if w:
            z = narrow(w*q**i)
            for a,u in enumerate(poly):
                if u:
                    for j in range(a+1):
                        m.tick()
                        coeffs[j] = narrow(coeffs[j]+z*u*comb(a,j)*i**(a-j))
    return coeffs


def quotient(C,r,m):
    # Synthetic division in ascending-powers convention.
    Q=[F(0)]*(len(C)-1)
    Q[-1]=C[-1]
    for j in range(len(Q)-1,0,-1):
        m.tick()
        Q[j-1]=narrow(C[j]+r*Q[j])
    m.tick()
    return Q if C[0]==-r*Q[0] else None


def complexity(Q):
    # Prefer sparse filters and small integer coefficients, e.g. E-1 to E-2.
    return (len([w for w in Q if w]),
            sum(abs(w.numerator).bit_length()+w.denominator.bit_length() for w in Q if w),
            tuple((abs(w),w) for w in Q))


def fits(terms,op,r,b0,m):
    """Check Q(E)t=b0*r^n (or op(E)t=0) exactly, not by fitting indices."""
    if r is not None and r not in terms and b0:
        return False
    for q,P in terms.items():
        coeffs=transformed(q,P,op,m)
        if coeffs[0] != (b0 if r==q else 0) or any(coeffs[1:]):
            return False
    return True


def cert_base(p,mode):
    return {"kind":TAG,"contract":digest(p),"mode":mode}


def verify(problem,certificate,*,budget=2_000_000):
    """Independent checker. 'accepted' may certify a proof OR a counterexample."""
    try:
        m=Meter(budget)
        c,seed,ts=parse(problem)
        v=certificate
        need(type(v) is dict and v.get("kind")==TAG and v.get("contract")==digest(problem),
             "certificate belongs to another obligation")
        k=len(c)
        C=tuple(-x for x in c)+(F(1),)
        mode=v["mode"]
        keys={"kind","mode","contract"}
        if mode=="counterexample":
            need(set(v)==keys|{"index","actual","claimed"}, "invalid witness shape")
            n=v["index"]
            D=sum(len(P) for P in ts.values())
            need(type(n) is int and 0<=n<k+D, "witness index outside evidence bound")
            a=list(seed)
            while len(a)<=n:
                a.append(dot(c,a[-k:],m))
            t=at(ts,n,m)
            need(v["actual"]==str(a[n]) and v["claimed"]==str(t) and a[n]!=t,
                 "not a counterexample")
            return {"accepted":True,"polarity":"refutation","work":m.used}
        need(mode in ("projection","direct"),"unknown certificate mode")
        if mode=="direct":
            need(set(v)==keys, "malformed direct certificate")
            op,r,b0=C,None,0
            count=k
        else:
            need(set(v)==keys|{"root","filter","b0"} and type(v["filter"]) is list and len(v["filter"])==k,
                 "malformed filter")
            r=rat(v["root"])
            op=tuple(rat(x,WIDTH) for x in v["filter"])
            b0=rat(v["b0"],WIDTH)
            need(op[-1]==1,"filter must be monic")
            for i,h in enumerate(C):
                m.tick()
                need(h==(op[i-1] if i else 0)-r*(op[i] if i<k else 0), "factor identity fails")
            need(dot(op,seed,m)==b0,"transformed seed fails")
            need(r in ts or not b0, "missing target mode")
            count=k-1
        for i in range(count):
            need(at(ts,i,m)==seed[i],"original initial data mismatch")
        for q,P in ts.items():
            # Residual / q^n is a polynomial of degree <=len(P)-1.
            # Verify its constant value by unisolvence, independently of transformed().
            for n in range(len(P)):
                val=F(0)
                for i,w in enumerate(op):
                    if w:
                        m.tick()
                        val=narrow(val+w*q**i*ev(P,n+i,m))
                need(val==(b0 if q==r else 0), "symbolic target residual nonzero")
        return {"accepted":True,"polarity":"proof","work":m.used}
    except (TypeError,ValueError,KeyError,IndexError,ZeroDivisionError,OverflowError) as e:
        return {"accepted":False,"reason":str(e),"work":m.used if "m" in locals() else 0}


def shorthand(Q):
    ss=[]
    for i in reversed(range(len(Q))):
        w=Q[i]
        if not w:
            continue
        sv='-' if w<0 and not ss else ' - ' if w<0 else '' if not ss else ' + '
        t='a[n]' if i==0 else 'a[n+%d]' % i
        ss.append(sv+('' if abs(w)==1 else str(abs(w))+'*')+t)
    return ''.join(ss)


def discover(problem,budget=10000,*,strategy="auto"):
    """Budget counts candidate trials and bounded rational coefficient/term slots.

    The independent verifier is charged to the same cap and itemized. A policy
    choice, or an exhausted budget, never makes a theorem true or false.
    """
    meter=None
    try:
        meter=Meter(budget)
        need(strategy in ("auto","direct"),"unknown synthesis strategy")
        c,seed,ts=parse(problem)
        k=len(c)
        C=tuple(-x for x in c)+(F(1),)
        checked_seeds=0
        def emit(v,insight):
            search_work=meter.used
            proof=verify(problem,v,budget=meter.limit-search_work)
            meter.tick(proof["work"])
            need(proof["accepted"],proof.get("reason","candidate failed independent replay"))
            return {"status":"verified" if proof["polarity"]=="proof" else "refuted",
                    "polarity":proof["polarity"],"work":meter.used,"search_work":search_work,"replay_work":proof["work"],
                    "certificate":v,"insight":insight}
        def counter(n,a,t):
            return emit(dict(cert_base(problem,"counterexample"),index=n,actual=str(a),claimed=str(t)),
                        {"decisive_step":"The exact source value differs from the proposed formula.",
                         "index":n,"actual":str(a),"claimed":str(t)})
        for i in range(k-1):
            meter.tick()
            t=at(ts,i,meter)
            if t!=seed[i]:
                return counter(i,seed[i],t)
            checked_seeds+=1
        if strategy=="auto" and k>=2:
            candidates=[]
            for r in sorted(ts):
                meter.tick()
                Q=quotient(C,r,meter)
                if Q:
                    candidates.append((complexity(Q),r,Q))
            for _,r,Q in sorted(candidates):
                b0=dot(Q,seed,meter)
                if fits(ts,Q,r,b0,meter):
                    return emit(dict(cert_base(problem,"projection"),root=str(r),filter=list(map(str,Q)),b0=str(b0)),
                                {"substitution":"b[n] = "+shorthand(Q),
                                 "follows":"b[n+1] = "+str(r)+"*b[n]", "b0":str(b0),
                                 "target_image":str(b0)+"*("+str(r)+")^n",
                                 "return_bridge":"The target has the same projection. The filter is monic, so matching the first %d original seeds recovers the entire sequence."%(k-1),
                                 "valid_for":"all integer n >= 0"})
        for i in range(checked_seeds,k):
            meter.tick()
            t=at(ts,i,meter)
            if t!=seed[i]:
                return counter(i,seed[i],t)
        if fits(ts,C,None,0,meter):
            return emit(cert_base(problem,"direct"),
                        {"decisive_step":"Substitute the target in the original recurrence and use uniqueness.",
                         "valid_for":"all integer n >= 0"})
        # The product of the two annihilators kills the difference; if false,
        # a disagreement occurs before its order k + sum(deg(P)+1).
        a=list(seed)
        for n in range(k,k+sum(map(len,ts.values()))):
            actual=dot(c,a[-k:],meter)
            a.append(actual)
            t=at(ts,n,meter)
            if actual!=t:
                return counter(n,actual,t)
        raise ValueError("symbolic residual unresolved")
    except (ValueError,TypeError,IndexError,ZeroDivisionError,OverflowError,KeyError) as e:
        return {"status":"open","work":meter.used if meter else 0,"certificate":None,"reason":str(e)}
