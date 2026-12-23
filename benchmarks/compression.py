"""Compare direct semantics with end-to-end discovery and replay."""
from statistics import median
from time import perf_counter
from .orbits import case
from frontier.forge.logic import Fuel, Reader, holds
from horizon.prism.discover import discover


def cases(n):
    yield "shifts", case(n)
    def packet(edge, sentence):
        table = [int(edge(i,j)) for i in range(n) for j in range(n)]
        model = dict(order=n,symbols={"R":dict(kind="predicate",arity=2,table=table)})
        return dict(kind="structure_sentence",structure=model,sentence=sentence)
    yield "order", packet(lambda i,j:i<=j,"forall x,y,z. R(x,y) & R(y,z) -> R(x,z)")
    yield "graph", packet(lambda i,j:i%2!=j%2 and (i+j)%5!=0,
                          "forall x,y,z. R(x,y) & R(y,z) -> !R(z,x)")
    yield "partition", packet(lambda i,j:i%4==j%4,
                              "forall x,y,z. R(x,y) -> (R(z,x) -> R(z,y))")
    yield "early exit", packet(lambda i,j:i<j,"forall x,y,z. R(x,y) | R(y,z)")


def measure(p):
    fuel = Fuel(2000000)
    start = perf_counter()
    truth = holds(Reader().read(p["sentence"]),p["structure"],fuel)
    middle = perf_counter()
    out = discover(p)
    end = perf_counter()
    assert out["replay"]["accepted"] and out["certificate"]["receipt"]["truth"] is truth
    return fuel.used,out["work"]+out["replay"]["work"],middle-start,end-middle


if __name__=="__main__":
    baseline = checked = 0
    for n in (32,48,64):
        for family,p in cases(n):
            direct,total,a,b = map(median,zip(*(measure(p) for _ in range(3))))
            baseline += direct
            checked += total
            if family != "early exit" and 5*total > direct:
                raise AssertionError((n, family, direct, total))
            print(n,family,direct,total,round(100*(1-total/direct),2),round(a*1000,3),round(b*1000,3),flush=True)
    print("all cases",baseline,checked,round(100*(1-checked/baseline),2))
