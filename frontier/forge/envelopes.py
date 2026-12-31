"""Synthesize decreasing upper bounds and a uniform contradiction threshold.

A profile supplies a monotone implication x <= b => x <= F(b,Q) and
an exclusion predicate, both uniform for q >= Q. Search uses rounded-up
rationals. Only inequalities, never the search or its precision, are replayed.
"""
from fractions import Fraction as Rat
from .logic import need, Limit, Fuel


def _contract(profile, Q, fuel):
    x = profile.start
    chain = []
    while True:
        fuel.take()
        y = profile.step(x,Q)
        if y is None:
            return
        if profile.excludes(x,Q):
            return dict(threshold=Q,chain=chain)
        # Upward rounding keeps coefficients short. A plateau is inconclusive.
        nxt = Rat(-(-y*10000//1),10000)
        if nxt >= x:
            return
        x = nxt
        chain.append([x.numerator,x.denominator])


def threshold(profile, fuel, spacing=1):
    lo,hi = 0,1
    hit = _contract(profile,hi*spacing,fuel)
    while not hit:
        lo,hi = hi,2*hi
        hit = _contract(profile,hi*spacing,fuel)
    while lo+1 < hi:
        mid = (lo+hi)//2
        proof = _contract(profile,mid*spacing,fuel)
        if proof:
            hi,hit = mid,proof
        else:
            lo = mid
    return hit


class Deficit:
    """Relaxation for four-cycle counts. See docs/ERDOS60-ENVELOPE.md."""
    def __init__(self,c):
        self.c = c
        self.start = 2/(1-c)

    def step(self,x,q):
        if q <= self.c*x:
            return
        k = 3+self.c*x
        norm = (1+x)**2 + (1+self.c/2)*k*x
        return q*norm/(q-self.c*x)**2

    def excludes(self,x,q):
        k = 3+self.c*x
        return self.step(x,q)*k*(q*q+q+1) < q*(k+1)


class Affine:
    """Instead of decreasing the slope, allow an additive loss in 4C >= q-r.

    Split x at 1/j. The high interval is empty by convexity when both
    endpoints contradict the profile. Test the low interval separately.
    """
    def __init__(self,a,j):
        self.a,self.j = a,j

    def feasible(self,Q):
        a,y = self.a,Rat(1,self.j)
        k = 3+y
        if (Q-y)**2*(k+1) <= k*(Q*Q+Q+1)*(1+Rat(13,2)*y+Rat(5,2)*y*y):
            return False
        return Q*(1-Rat(1,a))**2 > Rat(13,2)+max(1/x+Rat(5,2)*x for x in (y,Rat(Q,a)))


def _affine(fuel):
    a = 2
    while (a-1)**2*2 <= 5*a:
        fuel.take()
        a += 1
    best = None
    j = 1
    while True:
        # Low interval must still separate in the limit Q -> infinity.
        fuel.take()
        if (3*j+1)*(13*j+5) < 2*j**3:
            profile = Affine(a,j)
            lo,hi = 0,1
            while not profile.feasible(2*hi):
                fuel.take()
                lo,hi = hi,2*hi
            while lo+1 < hi:
                fuel.take()
                mid = (lo+hi)//2
                if profile.feasible(2*mid):
                    hi = mid
                else:
                    lo = mid
            if not best or 2*hi < best['threshold']:
                best = dict(axes=a,split=j,threshold=2*hi)
        j += 1
        if best and j >= best['threshold']*(1-Rat(1,a))**2:
            return best


def frontier(budget):
    fuel = Fuel(budget)
    proofs = []
    try:
        affine = _affine(fuel)
        proofs.append(affine)
        index = 2
        while True:
            proof = threshold(Deficit(Rat(index-1,index)),fuel,2)
            if proof['threshold'] >= affine['threshold']:
                break
            if 'index' in proofs[-1] and proofs[-1]['threshold'] >= proof['threshold']:
                proofs.pop()
            proofs.append(dict(proof,index=index))
            index += 1
    except Limit:
        pass
    return proofs,fuel.used


def _affine_replay(proof):
    need(set(proof)=={'threshold','axes','split'})
    q,a,j = proof['threshold'],proof['axes'],proof['split']
    need(all(type(n) is int and n >= 2 for n in (q,a,j)))
    # Clear all denominators. For the high interval the right endpoint
    # moves with q, so also verify strict dominance of slopes.
    need(2*(a-1)**2 > 5*a)
    need(2*q*j*(a-1)**2 > a*a*(2*j*j+13*j+5))
    need(2*q*q*(a-1)**2 > 2*a**3+13*q*a*a+5*a*q*q)
    need(2*(q*j-1)**2*(4*j+1) > (3*j+1)*(q*q+q+1)*(2*j*j+13*j+5))
    return dict(even_q_at_least=q, four_times_copies_at_least=f"q-{2*a-4}")


def replay(proofs):
    need(type(proofs) is list and proofs)
    claims = []
    for proof in proofs:
        need(type(proof) is dict)
        if 'axes' in proof:
            claims.append(_affine_replay(proof))
            continue
        need(set(proof)=={'index','threshold','chain'})
        i,Q,chain = proof['index'],proof['threshold'],proof['chain']
        need(type(i) is int and i >= 2 and type(Q) is int and Q > 0 and type(chain) is list and None not in chain)
        c,x = Rat(i-1,i), Rat(2*i)
        # Lower bound for t/q^2 and upper bound from disjoint high/low sets.
        # Both are worst at q=Q and the largest admissible q/H.
        for pair in [*chain,None]:
            need(Q > c*x)
            k = 3+c*x
            lower = (1-c*x/Q)**2 / (1+(2+k+k*c/2)*x+x*x)
            if pair is None:
                need(lower > (1+Rat(1,Q)+Rat(1,Q*Q))*k/(1+k),
                     'profile bounds still intersect')
            else:
                need(type(pair) is list and len(pair)==2 and all(type(v) is int and v>0 for v in pair))
                y = Rat(*pair)
                need(y < x and Q*lower*y >= 1,'unsupported contraction')
                x = y
        claims.append(dict(even_q_at_least=Q,copies_per_q=str(c/4)))
    return dict(order='q^2+q+1',edges_at_least='q*(q+1)^2/2+1',
                lower_bounds=claims,
                condition='for ex(n,C4)+1 also establish the edge threshold at that order',
                residual='orders outside this family remain open')
