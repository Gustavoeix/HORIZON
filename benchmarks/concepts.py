"""Paired concept discovery controls with erased coordinates."""
import random
from itertools import product
from time import perf_counter

from frontier.forge import engine
from frontier.forge.logic import Fuel, Limit, holds
from frontier.forge.concepts import parse


def hidden(u=5,v=7,seed=42):
    labels = list(product(range(u),range(v)))
    random.Random(seed).shuffle(labels)
    ids = {pair:i for i,pair in enumerate(labels)}
    table = [ids[((2*a-c)%u,(3*b-2*d)%v)] for (a,b),(c,d) in product(labels,repeat=2)]
    return dict(kind="structure_sentence",structure=dict(order=u*v,symbols={
        "mix":dict(kind="function",arity=2,table=table)}),
        sentence="forall a,b. exists x. forall y. exists z. mix(a,x)=b & mix(x,z)=y")


def compare(p,budget=1000000):
    start = perf_counter()
    r = engine.research(p,budget=budget)
    ms = round(1000*(perf_counter()-start),2)
    if r["certificate"] is None:
        return r
    verdict = engine.verify(p,r["certificate"])
    assert verdict["accepted"]
    m,f = parse(p)
    fuel = Fuel(budget)
    start = perf_counter()
    try:
        direct = holds(f,m,fuel)
        assert direct==r["certificate"]["receipt"]["truth"]
    except Limit:
        direct = "open"
    return dict(n=m["order"],orders=verdict.get("factor_orders"),status=r["status"],
                search_work=r["work"],replay_work=verdict["work"],search_with_replay_ms=ms,
                direct=direct,direct_atoms=fuel.used,direct_ms=round(1000*(perf_counter()-start),2))


if __name__=="__main__":
    for dims in [(3,5),(5,7),(5,9),(7,9)]:
        print(compare(hidden(*dims)))
