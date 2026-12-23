"""Finite observations and existential second-order witnesses."""
from itertools import product
from .logic import Reader, holds, lookup, need, structure, Limit


def quotient(model, sentence, fuel, labels=None):
    """Refine by every one-hole context of every observable symbol."""
    need("=" not in sentence)
    reader = Reader()
    reader.read(sentence)
    symbols = {s: model["symbols"][s] for s in sorted(reader.signature)}
    n = model["order"]
    if labels is None:
        labels = [0] * n
        while True:
            profiles = [[v] for v in labels]
            for name, item in symbols.items():
                arity = item["arity"]
                fuel.take(arity * len(item["table"]))
                for slot in range(arity):
                    for args in product(range(n), repeat=arity-1):
                        for i in range(n):
                            value = lookup(model, name, args[:slot]+(i,)+args[slot:])
                            profiles[i].append(labels[value] if item["kind"] == "function" else value)
            ids = {}
            refined = [ids.setdefault(tuple(row), len(ids)) for row in profiles]
            if refined == labels:
                break
            labels = refined
            # Relational profiles do not depend on the previous partition.
            if all(item["kind"] == "predicate" for item in symbols.values()):
                break
    need(type(labels) is list and len(labels) == n and all(type(i) is int for i in labels))
    size = len(set(labels))
    need(set(labels) == set(range(size)) and size < n)
    # Independently check every original tuple for well-definedness.
    reduced = dict(order=size, symbols={})
    for name, item in symbols.items():
        arity = item["arity"]
        table = [None] * (size ** arity)
        fuel.take(len(item["table"]))
        for args, value in zip(product(range(n), repeat=arity), item["table"]):
            index = 0
            for x in args:
                index = size * index + labels[x]
            if item["kind"] == "function":
                value = labels[value]
            need(table[index] in (None, value))
            table[index] = value
        reduced["symbols"][name] = dict(item, table=table)
    return labels, reduced


class Missing(Exception):
    pass


class Partial(list):
    def __getitem__(self, index):
        value = super().__getitem__(index)
        if value is None:
            raise Missing(self, index)
        return value


def signature(p):
    names = p["synthesize"]
    need(type(names) is list and 1 <= len(names) <= 12 and all(type(s) is str for s in names))
    reader = Reader()
    form = reader.read(p["sentence"])
    model = p["structure"]
    structure(model, {}, extra=True)
    need(len(set(names)) == len(names) and set(names) <= reader.signature.keys() - model["symbols"].keys())
    structure(model, {s:v for s,v in reader.signature.items() if s not in names}, extra=True)
    need(len(model["symbols"]) + len(names) <= 24)
    return form, reader.signature


def synthesize(p, fuel):
    form, sig = signature(p)
    base = p["structure"]
    symbols = base["symbols"].copy()
    model = dict(base, symbols=symbols)
    for name in p["synthesize"]:
        kind, arity = sig[name]
        width = base["order"] ** arity
        need(width <= 16000)
        fuel.take(width)
        table = Partial([None] * width)
        table.domain = range(2 if kind == "predicate" else base["order"])
        symbols[name] = dict(kind=kind, arity=arity, table=table)

    def search(depth):
        if depth > 256:
            raise Limit("witness decision depth")
        try:
            return holds(form, model, fuel)
        except Missing as exc:
            table, index = exc.args
        for value in table.domain:
            fuel.take()
            table[index] = value
            if search(depth + 1):
                return True
        table[index] = None
        return False

    if not search(0):
        raise Limit("no finite expansion found")
    return {s:dict(symbols[s], table=[v or 0 for v in symbols[s]["table"]]) for s in p["synthesize"]}


def check_witness(p, witness, fuel):
    form, sig = signature(p)
    need(type(witness) is dict and set(witness) == set(p["synthesize"]))
    base = p["structure"]
    model = dict(base, symbols=base["symbols"] | witness)
    structure(model, sig, extra=True)
    need(holds(form, model, fuel))


def second_order(p, fuel):
    """Finite alternating quantification over total functions and relations."""
    need(set(p)=={"kind","structure","sentence","prefix"} and p["kind"]=="structure_sentence")
    prefix = p["prefix"]
    need(type(prefix) is list and 1<=len(prefix)<=12)
    need(all(type(row) is list and len(row)==2 and row[0] in ("forall","exists") for row in prefix))
    form, sig = signature(dict(p,synthesize=[row[1] for row in prefix]))
    base = p["structure"]
    n = base["order"]
    symbols = base["symbols"].copy()
    model = dict(base,symbols=symbols)

    def visit(i):
        if i==len(prefix):
            return holds(form,model,fuel)
        op,name = prefix[i]
        kind,arity = sig[name]
        width = n**arity
        need(width<=16000)
        domain = range(n if kind=="function" else 2)
        for values in product(domain,repeat=width):
            fuel.take(width)
            symbols[name] = dict(kind=kind,arity=arity,table=values)
            if visit(i+1)==(op=="exists"):
                return op=="exists"
        return op=="forall"

    return visit(0)
