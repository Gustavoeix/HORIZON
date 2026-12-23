"""Extremal upper density of subsets of N avoiding translated finite shapes."""
from fractions import Fraction
from .infinite import machine, parse
from .logic import Fuel, Limit, need
from .ir import digest

KIND = "avoidance_density"


def patterns(p):
    need(set(p)=={"kind","shapes"} and p["kind"]==KIND)
    need(type(p["shapes"]) is list and len(p["shapes"])<=128)
    words = []
    for offsets in p["shapes"]:
        need(type(offsets) is list and 1<=len(offsets)<=128)
        need(all(type(x) is int and 0<=x<128 for x in offsets))
        need(offsets==sorted(set(offsets)) and offsets[0]==0)
        words.append("".join("1" if i in offsets else "?" for i in range(offsets[-1]+1)))
    return parse(dict(kind="infinite_avoidance",colors=2,patterns=words))[1]


def graph(words,fuel):
    transitions = machine("01",words,fuel)
    ids = {0:0}
    queue = [0]
    edges = []
    for state in queue:
        for digit,target in transitions(state):
            if target not in ids:
                if len(queue)>=4096:
                    raise Limit("density state cap")
                ids[target] = len(queue)
                queue.append(target)
            edges.append((ids[state],ids[target],int(digit)))
    return len(queue),edges


def improve(n,edges,rate,fuel):
    """Find a better cycle or a feasible telescoping potential."""
    height = [0]*n
    parent = [None]*n
    for _ in range(n):
        changed = None
        for u,v,d in edges:
            fuel.take()
            candidate = height[u]+rate.denominator*d-rate.numerator
            if height[v]<candidate:
                height[v] = candidate
                parent[v] = (u,str(d))
                changed = v
        if changed is None:
            return height,None
    v = changed
    for _ in range(n):
        v = parent[v][0]
    start = v
    digits = []
    while True:
        v,d = parent[v]
        digits.append(d)
        if v==start:
            return None,"".join(reversed(digits))


def discover(p,*,budget):
    fuel = Fuel(budget)
    try:
        n,edges = graph(patterns(p),fuel)
        period = "0"
        rate = Fraction(0)
        while True:
            heights,better = improve(n,edges,rate,fuel)
            if heights is not None:
                return dict(work=fuel.used,certificate=dict(contract=digest(p),period=period,
                            density=str(rate),potential=heights))
            new = Fraction(better.count("1"),len(better))
            need(new>rate)
            rate,period = new,better
    except (ValueError,KeyError,TypeError) as exc:
        return dict(work=fuel.used,certificate=None,reason=str(exc))


def verify(p,c):
    try:
        words = patterns(p)
        need(set(c)=={"contract","density","period","potential"} and c["contract"]==digest(p))
        period,h = c["period"],c["potential"]
        need(type(period) is str and 1<=len(period)<=4096 and set(period)<=set("01"))
        need(type(h) is list and 1<=len(h)<=4096 and all(type(x) is int for x in h))
        rate = Fraction(period.count("1"),len(period))
        need(c["density"]==str(rate))
        fuel = Fuel(2000000)
        for shape in p["shapes"]:
            for i in range(len(period)):
                fuel.take(len(shape))
                need(any(period[(i+j)%len(period)]=="0" for j in shape))
        # Reconstruct suffix transitions independently in breadth-first order.
        start = frozenset((i,0) for i in range(len(words)))
        ids = {start:0}
        queue = [start]
        for u,state in enumerate(queue):
            for d in "01":
                following = set()
                fuel.take(len(state)+1)
                for i,j in state:
                    if words[i][j] in ("?",d):
                        if j+1==len(words[i]):
                            break
                        following.add((i,j+1))
                else:
                    target = start | following
                    if target not in ids:
                        need(len(queue)<len(h))
                        ids[target] = len(queue)
                        queue.append(target)
                    need(h[ids[target]]-h[u]>=rate.denominator*int(d)-rate.numerator)
        need(len(h)==len(queue))
        # The same optimizer can satisfy infinitely many extra prohibitions.
        # Each safe residue describes every positive step in that class.
        extension = {}
        size = len(period)
        if size<=128 and fuel.used+size*size<=fuel.limit:
            safe = []
            for d in range(size):
                fuel.take(size)
                if all("0" in (period[i],period[(i+d)%size],period[(i+2*d)%size])
                       for i in range(size)):
                    safe.append(d)
            extension = dict(additional_forbidden_triples=dict(modulus=size,step_residues=safe))
        return dict(accepted=True,polarity="proof",scope="maximum upper asymptotic density on N",
                    work=fuel.used,density=str(rate),**extension)
    except (ValueError,KeyError,TypeError,IndexError):
        return dict(accepted=False)
