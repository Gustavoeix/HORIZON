"""Nearby Ramsey thresholds, certified with the same arbitrary relational contract."""
from itertools import combinations
from time import perf_counter
from frontier.forge import engine


def ramsey(s,t,n):
    def forbidden(size,negative):
        vertices = [f"x{i}" for i in range(size)]
        pairs = list(combinations(vertices,2))
        return " & ".join(("!" if negative else "")+f"E({i},{j})" for i,j in pairs)+" -> "+" | ".join(
            f"eq({i},{j})" for i,j in pairs)
    distinct = " & ".join(f"!eq(v{i},v{j})" for i,j in combinations(range(n),2))
    return dict(kind="relational_consequence",axioms=["-> !E(x,x)", "E(x,y) -> E(y,x)",
                forbidden(s,False),forbidden(t,True)],goal=distinct+" ->")


if __name__ == "__main__":
    for s,t,n in [(3,3,5),(3,3,6),(3,4,8),(3,4,9)]:
        p = ramsey(s,t,n)
        start = perf_counter()
        r = engine.research(p,budget=1000000)
        if r["certificate"]:
            assert engine.verify(p,r["certificate"])["accepted"]
        print(s,t,n,r["status"],r["work"],r.get("replay"),round(perf_counter()-start,3))
