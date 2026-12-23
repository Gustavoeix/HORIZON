"""Infer automorphisms by propagating a seed pair through unary contexts."""
from itertools import product
from .logic import Limit, Reader, holds, lookup, need


def vocabulary(sentence):
    reader = Reader()
    reader.read(sentence)
    return reader.signature


def validate(model, names, perm, fuel):
    n = model["order"]
    need(type(perm) is list and len(perm)==n and all(type(i) is int for i in perm))
    need(set(perm)==set(range(n)))
    for name in names:
        item = model["symbols"][name]
        fuel.take(len(item["table"]))
        for args, value in zip(product(range(n), repeat=item["arity"]), item["table"]):
            expected = perm[value] if item["kind"]=="function" else value
            need(lookup(model,name,[perm[i] for i in args])==expected)


def invent(model, names, fuel):
    n = model["order"]
    moves = [model["symbols"][s]["table"] for s in names if names[s]==("function",1)]
    if not moves:
        return None
    # A generating point determines an entire automorphism by its image.
    images = dict.fromkeys([move[0] for move in moves] + list(range(1,n)))
    for image in images:
        if image == 0:
            continue
        perm = [None]*n
        perm[0] = image
        used = {image}
        queue = [0]
        consistent = True
        for x in queue:
            for move in moves:
                fuel.take()
                a,b = move[x],move[perm[x]]
                if perm[a] is None and b not in used:
                    perm[a] = b
                    used.add(b)
                    queue.append(a)
                elif perm[a]!=b:
                    consistent = False
                    break
            if not consistent:
                break
        if consistent and len(queue)<n:
            return None
        if consistent:
            try:
                validate(model,names,perm,fuel)
            except Limit:
                raise
            except ValueError:
                continue
            return perm


def evaluate(model, form, perm, fuel):
    op, variable, body = form
    need(op in ("exists","forall"))
    seen = set()
    for x in range(model["order"]):
        if x in seen:
            continue
        y = x
        while y not in seen:
            fuel.take()
            seen.add(y)
            y = perm[y]
        if holds(body,model,fuel,{variable:x}) == (op=="exists"):
            return op=="exists"
    return op=="forall"
