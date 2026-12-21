"""Synthesize integer-valued Newton programs for two typed recurrence forms.

* {initial, forcing}: initial[i] = Delta**i F(0), 0 <= i < k, and
  Delta**k F(n) = sum(forcing[j]*n**j).
* {initial, forcing, multiplier, max_degree}: initial = [F(0)] and
  F(n+1) = multiplier(n)*F(n) + forcing(n). Both polynomials use ascending
  monomial coefficients. Search for a polynomial of degree <= max_degree.

Both specifications determine a unique sequence on N by forward recursion.
Finite observations alone do not specify either task. Replay verifies exact
polynomial coefficient identities, not samples or trust in synthesis.
"""

from fractions import Fraction
from math import comb

MAX_COEFFICIENTS = 13
MAX_ORDER = 4
MAX_DEGREE = MAX_COEFFICIENTS + MAX_ORDER - 1
MAX_NEWTON_BITS = 1536
PROGRAM = "integer_newton_v1"


def _vec(xs, cap, bits):
    return (
        type(xs) is list
        and 1 <= len(xs) <= cap
        and all(type(t) is int and t.bit_length() <= bits for t in xs)
    )


def _spec(s):
    if type(s) is not dict:
        raise ValueError("expected a typed recurrence specification")
    keys = set(s)
    if keys == {"initial", "forcing"}:
        a, c = s["initial"], s["forcing"]
        if not _vec(a, MAX_ORDER, 64) or not _vec(c, MAX_COEFFICIENTS, 64):
            raise ValueError("order, degree or coefficient bound")
        return a, c, None, None
    if keys == {"initial", "forcing", "multiplier", "max_degree"}:
        a, c, b, cap = (s[k] for k in ("initial", "forcing", "multiplier", "max_degree"))
        if (
            not _vec(a, 1, 64)
            or not _vec(c, MAX_COEFFICIENTS, 64)
            or not _vec(b, MAX_COEFFICIENTS, 64)
            or type(cap) is not int
            or not 0 <= cap <= MAX_DEGREE
        ):
            raise ValueError("linear order, degree or coefficient bound")
        return a, _trim(c), _trim(b), cap
    raise ValueError("unsupported recurrence specification")


def _trim(xs):
    size = len(xs)
    while size > 1 and not xs[size - 1]:
        size -= 1
    return xs[:size]


def _cost(a, c, b, cap):
    # Deterministic structural charge; not a wall-clock or memory measurement.
    if b is None:
        k, m = len(a), len(c)
        return m*m + (k + 2) * (m+k)*(m+k) + 1
    return (cap + 2)**3 + (len(c) + len(b) + cap + 2)**2


def _budget(n):
    if type(n) is not int or n < 0:
        raise ValueError("nonnegative integer budget required")
    return n


def _newton(c):
    values = []
    for n in range(len(c)):
        y = 0
        for coefficient in reversed(c):
            y = n*y + coefficient
        values.append(y)
    result = []
    while values:
        result.append(values[0])
        values = [b-v for v, b in zip(values, values[1:])]
    return result


def _eliminate(initial, forcing, multiplier, cap):
    """Find the polynomial by eliminating highest-degree residual terms."""
    if forcing == [0]:
        if multiplier == [1]:
            return [initial]
        return [0] if initial == 0 else None
    delta = multiplier == [1]
    shift = -1 if delta else len(multiplier) - 1
    degree = len(forcing) - 1 - shift
    if degree < 0 or degree > cap:
        return None
    p = [Fraction(0)] * (degree + 1)
    residual = list(map(Fraction, forcing))
    if delta:
        p[0] = Fraction(initial)
    for j in range(degree, 0 if delta else -1, -1):
        leading = j if delta else ((1 if shift == 0 else 0) - multiplier[-1])
        scale = residual[j + shift] / leading
        p[j] = scale
        # Apply the operator to the single monomial, not the full candidate.
        for i in range(j if delta else j + 1):
            residual[i] -= scale * comb(j, i)
        if not delta:
            for i, weight in enumerate(multiplier):
                residual[j+i] += scale*weight
    return p if not any(residual) and p[0] == initial else None


def synthesize(spec, budget=10000):
    a, c, b, cap = _spec(spec)
    required = _cost(a, c, b, cap)
    if _budget(budget) < required:
        return {
            "reason": "insufficient structural budget",
            "required": required,
            "spent": 1 if budget else 0,
        }
    if b is None:
        coeff = a + _newton(c)
    else:
        p = _eliminate(a[0], c, b, cap)
        if p is None:
            return {"reason": "no polynomial witness within the requested degree", "spent": required}
        coeff = _newton(p)
        if any(v.denominator != 1 for v in map(Fraction, coeff)):
            return {"reason": "candidate is not integer-valued in the Newton basis", "spent": required}
        coeff = list(map(int, coeff))
    if not _vec(coeff, MAX_DEGREE + 1, MAX_NEWTON_BITS):
        return {"reason": "Newton coefficient representation bound", "spent": required}
    return {"procedure": {"instruction": PROGRAM, "coefficients": coeff}, "spent": required}


def _coefficients(procedure):
    if (
        type(procedure) is not dict
        or set(procedure) != {"instruction", "coefficients"}
        or procedure["instruction"] != PROGRAM
        or not _vec(procedure["coefficients"], MAX_DEGREE + 1, MAX_NEWTON_BITS)
    ):
        raise ValueError("invalid Newton program")
    return procedure["coefficients"]


def run_program(procedure, n):
    cs = _coefficients(procedure)
    if type(n) is not int or n < 0 or n.bit_length() > 512:
        raise ValueError("runner accepts a natural number of at most 512 bits")
    return sum(c * comb(n, i) for i, c in enumerate(cs) if i <= n)


def _power_coefficients(cs):
    # Convert C(x,i) to Q[x] in ascending monomial order, never calling
    # the generator. B_0=1, B_(i+1)=B_i*(x-i)/(i+1).
    p = [Fraction(0)] * len(cs)
    basis = [Fraction(1)]
    for i, c in enumerate(cs):
        for j, q in enumerate(basis):
            p[j] += c*q
        basis = [
            (u-i*v)/(i+1)
            for u, v in zip([Fraction(0)] + basis, basis + [Fraction(0)])
        ]
    return p


def _verify_linear(p, initial, forcing, multiplier):
    if p[0] != initial:
        return False
    # Verify the polynomial identity using a full shift and convolution
    # independent of the descending elimination order used for generation.
    residual = [
        sum(comb(j, i)*p[j] for j in range(i, len(p)))
        for i in range(len(p))
    ] + [Fraction(0)] * (len(multiplier) - 1)
    for i, a in enumerate(multiplier):
        for j, b in enumerate(p):
            residual[i+j] -= a*b
    return _trim(residual) == forcing


def verify(spec, evidence, budget=10000):
    """Replay polynomial identities for all N, not sample agreement."""
    try:
        a, c, b, cap = _spec(spec)
        if _budget(budget) < _cost(a, c, b, cap) or type(evidence) is not dict:
            return False
        cs = _coefficients(evidence.get("procedure"))
        if b is not None:
            return len(cs) <= cap + 1 and _verify_linear(
                _power_coefficients(cs), a[0], c, b
            )
        if len(cs) != len(a) + len(c):
            return False
        p = _power_coefficients(cs)
        for value in a:
            if p[0] != value:
                return False
            # p(x+1)-p(x): diagonal coefficient cancels exactly.
            p = [
                sum(comb(j, i)*p[j] for j in range(i+1, len(p)))
                for i in range(len(p)-1)
            ]
        return p == c
    except (KeyError, ValueError, TypeError):
        return False
