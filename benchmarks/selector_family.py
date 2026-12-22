"""Exhaustive small circuit check, including shared internal gates."""
from itertools import product


def bound(t,k):
    return t**(k-3)*(t**3-t*t+t)


def check(u,v,k):
    m,n = bound(u,k)-1,bound(v,k)
    # Direct coordinate interpretation, independent of polynomial certificates.
    def mix(a,b):
        return ((u*a[0]+(1-u)*b[0])%m,(v*a[1]+(1-v)*b[1])%n)
    x,y = (1,1),(0,0)
    z = mix(x,y)
    out = mix(z,mix(y,z))
    for _ in range(k-3):
        out = mix(out,y)
    if out!=(1,0):
        raise AssertionError("bad selector")
    def enumerate_programs(nodes,remaining):
        if not remaining:
            return 1
        count = 0
        for a,b in product(nodes,repeat=2):
            new = mix(a,b)
            if new in ((0,1),(1,0)):
                raise AssertionError("shorter selector")
            count += enumerate_programs(nodes+[new],remaining-1)
        return count
    return enumerate_programs([x,y],k-1)


if __name__=="__main__":
    for k in range(3,6):
        print("k",k,"programs",sum(check(u,v,k) for u,v in product(range(2,6),repeat=2)))
