"""Exact global signs via rational Sturm partitions and discrete antidifferences."""
from fractions import Fraction as Q
from math import comb, floor, ceil
from .logic import Fuel, need
from .ir import digest

KIND = "global_polynomial_sign"


def trim(p):
    while len(p)>1 and not p[-1]:
        p.pop()
    return p


def value(p,x):
    y = 0
    for a in reversed(p):
        y = y*x+a
    return y


def reduce_problem(problem):
    need(problem["kind"]==KIND and set(problem)-{"summand"}=={"kind","domain","coefficients"})
    domain = problem["domain"]
    need(domain in ("R","Z","N"))
    def coefficients(key):
        row = problem[key]
        need(type(row) is list and 1<=len(row)<=25 and all(type(a) is int and abs(a)<=10**15 for a in row))
        return trim(list(map(Q,row)))
    p = coefficients("coefficients")
    if "summand" in problem:
        need(domain=="N")
        f = coefficients("summand")
        # Recover S(0)=0 and S(x+1)-S(x)=f(x), highest coefficient first.
        s = [Q(0)]*(len(f)+1)
        for j in reversed(range(len(f))):
            s[j+1] = (f[j]-sum(s[k]*comb(k,j) for k in range(j+2,len(s))))/(j+1)
        p = [a+b for a,b in zip(p+[0]*len(s),s+[0]*len(p))]
    return trim(p),domain


def sturm(p,fuel):
    rows = [p,[i*p[i] for i in range(1,len(p))]]
    while len(rows[-1])>1:
        r,b = rows[-2][:],rows[-1]
        while len(r)>=len(b):
            fuel.take(len(b))
            q = r[-1]/b[-1]
            offset = len(r)-len(b)
            for i,t in enumerate(b):
                r[offset+i] -= q*t
            trim(r)
        if not any(r):
            break
        rows.append([-x/abs(r[-1]) for x in r])
    return rows


def decide(p,domain,fuel):
    fuel.take(len(p))
    if len(p)==1:
        return (0 if p[0]<0 else None),[]
    # Both endpoints lie strictly beyond the Cauchy root bound.
    bound = 2+ceil(max(abs(x/p[-1]) for x in p[:-1]))
    for x in (0,bound,-bound):
        if x<0 and domain=="N":
            continue
        if value(p,x)<0:
            return x,[]
    if all(a>=0 for a in p) and (
            domain=="N" or all(not a for a in p[1::2])):
        return None,[]
    rows = sturm(p,fuel)
    def variations(x):
        fuel.take(sum(map(len,rows)))
        signs = [y>0 for row in rows if (y:=value(row,x))]
        return sum(a!=b for a,b in zip(signs,signs[1:]))
    # For N the negative endpoint is outside the domain. Clip integer samples.
    lo,hi = Q(-bound),Q(bound)
    stack = [(lo,hi,variations(lo),variations(hi))]
    cuts = []
    while stack:
        a,b,left,right = stack.pop()
        if domain=="R":
            first,last = a,b
        else:
            first,last = ceil(a),floor(b)
            if domain=="N":
                first = max(first,0)
            if first>last:
                continue
        fuel.take(2*len(p))
        for x in (first,last):
            if value(p,x)<0:
                return x,[]
        if left-right<=1 or first==last:
            continue
        # Sturm endpoints must be nonroots. At most degree many failed splits.
        for k in range(2,len(p)+2):
            mid = a+(b-a)/k
            fuel.take(len(p))
            if value(p,mid):
                break
        if domain=="R" and value(p,mid)<0:
            return mid,[]
        v = variations(mid)
        cuts.append(str(mid))
        stack.extend([(a,mid,left,v),(mid,b,v,right)])
    return None,cuts


def discover(problem,*,budget):
    fuel = Fuel(budget)
    try:
        p,domain = reduce_problem(problem)
        witness,cuts = decide(p,domain,fuel)
        receipt = dict(contract=digest(problem),normal=list(map(str,p)))
        if witness is None:
            receipt["cuts"] = cuts
        else:
            receipt["negative"] = str(witness)
        return dict(work=fuel.used,certificate=receipt)
    except (ValueError,TypeError,KeyError,ArithmeticError) as exc:
        return dict(work=fuel.used,certificate=None,reason=str(exc))


def verify(problem,c):
    try:
        p,domain = reduce_problem(problem)
        need(c["contract"]==digest(problem) and c["normal"]==list(map(str,p)))
        fuel = Fuel(2000000)
        if "summand" in problem:
            # Independent identity check by interpolation at degree+1 nodes.
            running = 0
            for n in range(max(len(problem["coefficients"]),len(problem["summand"])+1)):
                fuel.take()
                need(value(p,n)==running+value(problem["coefficients"],n))
                running += value(problem["summand"],n)
        if "negative" in c:
            need(set(c)=={"contract","normal","negative"} and type(c["negative"]) is str)
            x = Q(c["negative"])
            need(domain=="R" or (x.denominator==1 and (domain=="Z" or x>=0)))
            fuel.take(len(p))
            need(value(p,x)<0)
            return dict(accepted=True,polarity="refutation",work=fuel.used,scope=domain)
        need(set(c)=={"contract","normal","cuts"} and type(c["cuts"]) is list)
        need(p[-1]>=0 and (domain=="N" or len(p)%2==1))
        if len(p)>1:
            bound = 2+ceil(max(abs(x/p[-1]) for x in p[:-1]))
            rows = sturm(p,fuel)
            points = [Q(-bound),*sorted(Q(x) for x in c["cuts"] if type(x) is str),Q(bound)]
            need(len(points)==len(c["cuts"])+2)
            previous = None
            for x in points:
                fuel.take(sum(map(len,rows)))
                need(value(p,x)!=0)
                signs = [v>0 for row in rows if (v:=value(row,x))]
                changes = sum(u!=v for u,v in zip(signs,signs[1:]))
                if previous is not None:
                    need(previous<x)
                    a,b = (previous,x) if domain=="R" else (ceil(previous),floor(x))
                    if domain=="N":
                        a = max(0,a)
                    if a<=b:
                        need(value(p,a)>=0 and value(p,b)>=0)
                        need(a==b or count-changes<=1 or
                             (all(t>=0 for t in p) and (domain=="N" or not any(p[1::2]))))
                previous,count = x,changes
        else:
            need(not c["cuts"])
        return dict(accepted=True,polarity="proof",scope=domain,work=fuel.used)
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return dict(accepted=False)
