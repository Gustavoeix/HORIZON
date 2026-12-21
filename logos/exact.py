"""Exact constructors. Compound sorts use reserved structural identifiers."""

from fractions import Fraction
from operator import matmul
from math import gcd


def matrix(*rows):
    if len(set(map(len, rows))) != 1:
        raise ValueError("ragged matrix")
    return tuple(rows)


def mm(a, b):
    if len(a[0]) != len(b):
        raise ValueError("dimensions")
    return tuple(
        tuple(sum(x * y for x, y in zip(row, col)) for col in zip(*b)) for row in a
    )


OPS = {
    "nat": int,
    "rat": Fraction,
    "real": Fraction,
    "mod": lambda x, n: x % n,
    "set": lambda *v: frozenset(v),
    "member": lambda x, A: x in A,
    "union": frozenset.union,
    "subset": frozenset.issubset,
    "vec": lambda *x: x,
    "seq": lambda *x: x,
    "matrix": matrix,
    "mm": mm,
    "dot": lambda a, b: sum(x * y for x, y in zip(a, b, strict=True)),
}


def infer(op, args, a):
    if op == "nat" and len(a) == 1 and type(args[0]) == int and args[0] >= 0:
        return "N"
    if (
        op in ("rat", "real")
        and len(a) == 2
        and all(type(i) == int for i in args)
        and args[1]
    ):
        return "Q" if op == "rat" else "R"
    if op == "mod" and a == ["Z", "Z"] and type(args[1]) == int and args[1] > 1:
        return "@Mod" + str(args[1])
    if op in ("set", "seq", "vec") and a and len(set(a)) == 1:
        if op == "vec" and a[0] != "Z":
            raise ValueError("integer coordinates")
        return "@" + op + (":" + str(len(a)) if op == "vec" else "") + ":" + a[0]
    if op == "matrix" and a and len(set(a)) == 1 and a[0].startswith("@vec:"):
        return "@matrix:" + str(len(a)) + ":" + a[0].split(":")[1]
    if len(a) == 2:
        x, y = a
        if op == "member" and y == "@set:" + x:
            return "Bool"
        if op in ("subset", "union") and x == y and x.startswith("@set:"):
            return x if op == "union" else "Bool"
        if op == "dot" and x == y and x.startswith("@vec:"):
            return "Z"
        if (
            op == "mm"
            and all(t.startswith("@matrix:") for t in a)
            and x.split(":")[2] == y.split(":")[1]
        ):
            return "@matrix:" + x.split(":")[1] + ":" + y.split(":")[2]
    raise ValueError("invalid exact construction")
