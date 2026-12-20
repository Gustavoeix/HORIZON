"""POLEMOS pilot: exact certificates for integer polynomials on the unit interval."""

from fractions import Fraction as Q
from math import comb


def statement(task):
    c = task["coefficients"]
    if not (
        set(task) == {"kind", "coefficients", "depth"}
        and task["kind"] == "positivity"
        and type(c) is list
        and 1 <= len(c) <= 25
        and all(type(a) is int and abs(a) < 10**30 for a in c)
        and type(task["depth"]) is int
        and 0 <= task["depth"] <= 9
    ):
        raise ValueError("invalid polynomial budget")
    return (
        "For every real x in [0,1], sum(c[i]*x^i for i=0.."
        + str(len(c) - 1)
        + ") >= 0 with c = "
        + str(c)
    )


def attack(task):
    statement(task)
    c = task["coefficients"]
    n = len(c) - 1
    attempts = []

    def witness(x, y):
        return dict(
            kind="counterexample",
            witness=dict(x=str(x), value=str(y)),
            attempts=attempts,
        )

    for x in (0, 1):
        y = c[0] if not x else sum(c)
        if y < 0:
            return witness(x, y)
    if min(c) >= 0:
        return dict(
            kind="proof",
            route="monomials",
            argument="Every term is nonnegative on [0,1].",
        )
    attempts.append(dict(route="monomials", negative=c.index(min(c))))
    # Even powers at a stationary point can close a zero that bisection cannot isolate.
    if n == 2 and c[2] > 0:
        a, b, d = c
        x = Q(-b, 2 * d)
        if 0 < x < 1:
            minimum = a - d * x * x
            if minimum < 0:
                return witness(x, minimum)
            return dict(
                kind="proof",
                route="square",
                center=str(x),
                minimum=str(minimum),
                argument="d*(x-center)^2 + minimum",
                attempts=attempts,
            )
    # x^i = sum_{k>=i} C(k,i)/C(n,i) B_{n,k}(x).
    controls = [
        sum(Q(c[i] * comb(k, i), comb(n, i)) for i in range(k + 1))
        for k in range(n + 1)
    ]
    stack = [(Q(0), Q(1), controls, 0)]
    leaves = []
    unresolved = []
    while stack:
        lo, hi, b, level = stack.pop()
        if min(b) >= 0:
            leaves.append([str(lo), str(hi), list(map(str, b))])
            continue
        left, right = [b[0]], [b[-1]]
        while len(b) > 1:
            b = [(x + y) / 2 for x, y in zip(b, b[1:])]
            left.append(b[0])
            right.append(b[-1])
        mid = (lo + hi) / 2
        if b[0] < 0:
            return witness(mid, b[0])
        if level == task["depth"]:
            unresolved.append((str(lo), str(hi)))
            continue
        stack.extend([(mid, hi, right[::-1], level + 1), (lo, mid, left, level + 1)])
    if unresolved or len(str(leaves)) > 60000:
        return dict(
            kind="failed",
            argument="No compact nonnegative Bernstein cover. Try root isolation or a square factor. Residual intervals: "
            + str(unresolved[:4]),
        )
    return dict(
        kind="proof",
        route="bernstein",
        cover=leaves,
        attempts=attempts,
        argument="On each interval substitute x=lo+(hi-lo)t. Listed coefficients multiply C(n,k)t^k(1-t)^(n-k), nonnegative on [0,1].",
    )


def check(task, result):
    """Independent expansion in the power basis. No sample-based acceptance."""
    statement(task)
    c = task["coefficients"]
    n = len(c) - 1
    if result["kind"] == "counterexample":
        x = Q(result["witness"]["x"])
        return (
            0 <= x <= 1
            and sum(a * x**i for i, a in enumerate(c))
            == Q(result["witness"]["value"])
            < 0
        )
    if result["kind"] != "proof":
        return False
    if result["route"] == "monomials":
        return min(c) >= 0
    if result["route"] == "square":
        x, y = Q(result["center"]), Q(result["minimum"])
        return (
            n == 2
            and c[2] > 0
            and y >= 0
            and c[:2] == [c[2] * x * x + y, -2 * c[2] * x]
        )
    if result["route"] != "bernstein":
        return False
    end = 0
    for l, r, values in result["cover"]:
        lo, hi = Q(l), Q(r)
        b = list(map(Q, values))
        if lo != end or not lo < hi <= 1 or len(b) != n + 1 or min(b) < 0:
            return False
        for j in range(n + 1):
            lhs = (
                sum(c[i] * comb(i, j) * lo ** (i - j) for i in range(j, n + 1))
                * (hi - lo) ** j
            )
            rhs = sum(
                b[k] * comb(n, k) * comb(n - k, j - k) * (-1) ** (j - k)
                for k in range(j + 1)
            )
            if lhs != rhs:
                return False
        end = hi
    return end == 1
