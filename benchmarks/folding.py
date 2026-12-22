"""Pattern controls for the universal homomorphism inequality."""
from frontier.forge import engine


def pattern(n, edges):
    return dict(kind="graph_density_bound",vertices=n,edges=[list(e) for e in edges])


def cube(d):
    return pattern(2**d,((i,i^(1<<j)) for i in range(2**d) for j in range(d) if not i&(1<<j)))


def cycle(n):
    return pattern(n,((i,(i+1)%n) for i in range(n)))


def complete(a,b):
    return pattern(a+b,((i,a+j) for i in range(a) for j in range(b)))


if __name__ == "__main__":
    for name,p in (("C4",cycle(4)),("C6",cycle(6)),("C10",cycle(10)),("K3,4",complete(3,4)),
                   ("Q3",cube(3)),("Q4",cube(4)),("pendant",pattern(5,[(0,1),(1,2),(2,3),(3,0),(0,4)])),("P4",pattern(4,[(0,1),(1,2),(2,3)]))):
        r = engine.research(p,budget=100000)
        print(name,r["status"],r["work"],r["replay"].get("sizes"))
