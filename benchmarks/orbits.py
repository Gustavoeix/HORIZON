"""Deterministic finite controls with relabeled unary operations."""
from random import Random
from time import perf_counter
from frontier.forge.logic import Fuel, Reader, holds
from horizon.prism.discover import discover


def case(n):
    labels = list(range(n))
    Random(n).shuffle(labels)
    def move(step):
        table = [0]*n
        for i,x in enumerate(labels):
            table[x] = labels[(i+step)%n]
        return dict(kind="function",arity=1,table=table)
    model = dict(order=n,symbols=dict(f=move(1),g=move(3)))
    return dict(kind="structure_sentence",structure=model,
                sentence="forall x,y,z. (f(x)=y & g(y)=z) -> f(g(x))=z")


if __name__=="__main__":
    for n in (13,23,37,53):
        p = case(n)
        fuel = Fuel(1000000)
        start = perf_counter()
        truth = holds(Reader().read(p["sentence"]),p["structure"],fuel)
        middle = perf_counter()
        result = discover(p)
        end = perf_counter()
        assert result["replay"]["accepted"] and result["certificate"]["receipt"]["truth"] is truth
        work = result["work"] + result["replay"]["work"]
        print(n,fuel.used,work,round(100*(1-work/fuel.used),2),
              round(1000*(middle-start),2),round(1000*(end-middle),2))
