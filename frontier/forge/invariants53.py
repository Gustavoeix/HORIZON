"""Discover common polynomial first integrals of rational polynomial state maps.

All maps are total on Q^n. An optional separation query proves *nonreachability*
under every finite composition. Search never infers reachability. The checked
claim is existence, not completeness of a computed basis.
"""
from fractions import Fraction
from itertools import product
from math import prod
import re

from .ir import digest, wire

KIND = "polynomial_first_integrals"
MAX_FUEL = 2_000_000
MAX_BITS = 2048


def _need(b, m):
    if not b:
        raise ValueError(m)


class _Limit(Exception):
    pass


class _Fuel:
    def __init__(self, n):
        _need(type(n) is int and 0 <= n <= MAX_FUEL, "invalid invariant budget")
        self.limit, self.used = n, 0

    def spend(self, n=1):
        if self.used + n > self.limit:
            self.used = self.limit
            raise _Limit("work budget exhausted")
        self.used += n


def _small(q):
    if type(q) is int:
        if q.bit_length() > MAX_BITS:
            raise _Limit("exact coefficient size limit")
        return q
    if max(q.numerator.bit_length(), q.denominator.bit_length()) > MAX_BITS:
        raise _Limit("exact coefficient size limit")
    return q


def _rational(v, bits):
    _need(type(v) is int or (type(v) is str and len(v) <= 1300 and
          re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", v)), "expected exact rational")
    if type(v) is int:
        _need(v.bit_length() <= bits, "coefficient too large")
        return v
    q = Fraction(v)
    _need(max(q.numerator.bit_length(), q.denominator.bit_length()) <= bits,
          "coefficient too large")
    return q.numerator if q.denominator == 1 else q


def _exact_quotient(a, b):
    """Divide in Q without promoting integral pivots to floats or denominator-one Fractions."""
    if b == 1:
        return a
    if b == -1:
        return -a
    if type(a) is int and type(b) is int:
        k, r = divmod(a, b)
        return Fraction(a, b) if r else k
    v = a / b  # at least one operand is Fraction
    return v.numerator if v.denominator == 1 else v


def _poly(raw, n, d, count, bits):
    _need(type(raw) is list and len(raw) <= count, "invalid term list")
    p = {}
    for t in raw:
        _need(type(t) is list and len(t) == 2, "expected [coefficient,powers]")
        a, e = t
        _need(type(e) is list and len(e) == n and all(type(i) is int and
              0 <= i <= d for i in e) and sum(e) <= d, "invalid powers")
        e, a = tuple(e), _rational(a, bits)
        _need(e not in p and a != 0, "duplicate or zero term")
        p[e] = a
    return p


def _packet(raw):
    wire(raw)
    _need(type(raw) is dict and set(raw) in (
          {"kind", "variables", "maps", "degree"},
          {"kind", "variables", "maps", "degree", "separate"}) and
          raw["kind"] == KIND, "invalid first-integral contract")
    vs, maps, d = raw["variables"], raw["maps"], raw["degree"]
    _need(type(vs) is list and 1 <= len(vs) <= 4 and
          all(type(x) is str and x.isidentifier() and len(x) <= 64 for x in vs)
          and len(set(vs)) == len(vs), "invalid variables")
    n = len(vs)
    _need(type(d) is int and 1 <= d <= 4, "degree must be 1..4")
    _need(type(maps) is dict and 1 <= len(maps) <= 6, "expected 1..6 maps")
    actions = []
    for k, coords in sorted(maps.items()):
        _need(0 < len(k) <= 64 and type(coords) is list and len(coords) == n,
              "invalid action")
        actions.append(tuple(_poly(c, n, 4, 32, 128) for c in coords))
    sep = None
    if "separate" in raw:
        v = raw["separate"]
        _need(type(v) is dict and set(v) == {"initial", "target"}, "invalid separation")
        sep = []
        for k in ("initial", "target"):
            _need(type(v[k]) is list and len(v[k]) == n, "invalid point dimension")
            sep.append(tuple(_rational(x, 128) for x in v[k]))
    return n, d, actions, sep


def _basis(n, degree):
    return sorted((e for e in product(range(degree + 1), repeat=n)
                   if 1 <= sum(e) <= degree), key=lambda e: (sum(e), e))


def _mul(p, q, fuel):
    fuel.spend(len(p) * len(q))
    ans = {}
    for a, i in p.items():
        for b, j in q.items():
            k = tuple(x + y for x, y in zip(a, b))
            ans[k] = _small(ans.get(k, 0) + i*j)
    return {e:a for e,a in ans.items() if a}


def _rows(n, basis, actions, fuel):
    # Search: dynamic programming for pullbacks sharing monomial prefixes.
    for action in actions:
        block = {}
        z = (0,) * n
        cache = {z: {z: 1}}
        for col, e in enumerate(basis):
            fuel.spend()
            j = next(j for j, count in enumerate(e) if count)
            prev = tuple(k - (idx == j) for idx, k in enumerate(e))
            image = _mul(cache[prev], action[j], fuel)
            cache[e] = image
            for k in set(image) | {e}:
                a = image.get(k, 0) - (k == e)
                if a:
                    block.setdefault(k, {})[col] = a
        yield from (block[k] for k in sorted(block))


def _lincomb_add(p, q, scale, fuel):
    fuel.spend(len(q))
    for j, v in q.items():
        x = _small(p.get(j, 0) + scale*v)
        if x:
            p[j] = x
        else:
            p.pop(j, None)


def _kernel(columns, rows, fuel):
    # Sparse triangular echelon form; free columns generate the exact kernel.
    pivots = {}
    for row in rows:
        while row:
            fuel.spend()
            j = min(row)
            if j in pivots:
                _lincomb_add(row, pivots[j], -row[j], fuel)
                continue
            scale = row[j]
            fuel.spend(len(row))
            pivots[j] = {k:_small(_exact_quotient(a, scale)) for k,a in row.items()}
            break
    for j in range(columns):
        if j in pivots:
            continue
        v = {j:1}
        for k in sorted(pivots, reverse=True):
            row = pivots[k]
            fuel.spend(len(row))
            val = -sum((a*v[i] for i,a in row.items() if i in v), 0)
            if val:
                v[k] = _small(val)
        yield v


def _value(p, x, fuel):
    fuel.spend(len(p)*(1+len(x)))
    return _small(sum((a*prod(z**i for z,i in zip(x,e))
                       for e,a in p.items()), 0))


def _encode(p):
    return [[a.numerator if a.denominator == 1 else str(a), list(e)]
            for e,a in sorted(p.items(), key=lambda pair:(sum(pair[0]), pair[0]))]


def _independent_check(p, actions, n, fuel):
    # Replay does not invoke the search, pullback cache, multiplication or RREF.
    # Expand the distributive law directly: every choice of one term per
    # factor contributes to exactly one output coefficient.
    for action in actions:
        delta = {e:-a for e,a in p.items()}
        for e, a in p.items():
            factors = [tuple(action[j].items()) for j,m in enumerate(e) for _ in range(m)]
            fuel.spend(1 + prod(map(len, factors)) * (1 + n + len(factors)))
            for choice in product(*factors):
                powers = tuple(sum(t[0][j] for t in choice) for j in range(n))
                coeff = a*prod(t[1] for t in choice)
                delta[powers] = _small(delta.get(powers, 0) + coeff)
        if any(delta.values()):
            return False
    return True


def _replay(raw, packet, cert, fuel):
    n, d, actions, sep = packet
    if (type(cert) is not dict or set(cert) != {"kind","source","claim","invariants"}
        or cert["kind"] != KIND or cert["source"] != digest(raw) or
        cert["claim"] != ("unreachable" if sep is not None else "common_first_integral") or
        type(cert["invariants"]) is not list or not 1 <= len(cert["invariants"]) <= 70):
        return False
    seen = set()
    for raw_polynomial in cert["invariants"]:
        p = _poly(raw_polynomial, n, d, 70, MAX_BITS)
        # A certificate is a set of nonconstant witnesses with zero constant term.
        key = tuple(sorted(p.items()))
        if not p or (0,)*n in p or key in seen or not _independent_check(p, actions, n, fuel):
            return False
        seen.add(key)
        if sep is not None and _value(p, sep[0], fuel) == _value(p, sep[1], fuel):
            return False
    return True


def verify_bounded(problem, certificate, budget=100000):
    """Replay with an explicit finite budget charged to this operation."""
    fuel = _Fuel(budget)
    try:
        wire(certificate)
        accepted = _replay(problem, _packet(problem), certificate, fuel)
    except (ValueError, TypeError, KeyError, IndexError, _Limit, ArithmeticError):
        accepted = False
    return {"accepted": accepted, "work":fuel.used}


def verify(problem, certificate):
    """Independently replay the universal polynomial identities over Q."""
    return verify_bounded(problem, certificate, MAX_FUEL)["accepted"]


def discover(problem, budget=100000):
    """Resolve only when an independently checked, nonconstant witness exists."""
    fuel = _Fuel(budget)
    try:
        packet = _packet(problem)
        n, d, actions, sep = packet
        basis = _basis(n,d)
        for v in _kernel(len(basis), _rows(n,basis,actions,fuel), fuel):
            p = {basis[i]:a for i,a in v.items()}
            if sep is not None and _value(p,sep[0],fuel) == _value(p,sep[1],fuel):
                continue
            cert = {"kind":KIND,"source":digest(problem),
                    "claim":"unreachable" if sep is not None else "common_first_integral",
                    "invariants":[_encode(p)]}
            if not _replay(problem, packet, cert, fuel):
                raise AssertionError("discovery/replay disagreement")
            return {"status":"verified","work":fuel.used, "certificate":cert}
        reason = "no nonconstant witness in the requested span" if sep is None else (
            "no separating invariant in the requested span; reachability unknown")
    except (_Limit, ValueError) as exc:
        reason = str(exc)
    return {"status":"open","work":fuel.used,"reason":reason,"certificate":None}
