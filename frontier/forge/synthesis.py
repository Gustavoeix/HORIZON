"""Goal-directed synthesis in Q[index, parameters], without inference calls.

Find an executable F such that F(k+1,u)-F(k,u)=P(k,u), F(0,u)=0.
A primitive is a polynomial program, not just a list of successful examples.
Programs compose by shifts, scalar multiplication, addition and specialization.
The candidate is *not* an accepted result: PROOF must check the original goal.
"""
from fractions import Fraction as Q
from math import comb
import re

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,31}\Z")
_RATIONAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z")
_GOAL = "polynomial_antidifference"
_CERT = "polynomial_difference_identity"
_MAX_FORCING = 96
_MAX_PRIMITIVE = 768
_MAX_DEG = 16


class _Limit(Exception):
    pass


class _Meter:
    def __init__(self, cap):
        if type(cap) is not int or cap < 0 or cap > 10 ** 8:
            raise ValueError("budget must be an integer in [0,100000000]")
        self.cap, self.used = cap, 0

    def tick(self, count=1):
        if count > self.cap - self.used:
            raise _Limit("structural budget exhausted")
        self.used += count


def _q(x, bits):
    if type(x) is str:
        if len(x) > (2 * bits + 4) or not _RATIONAL.fullmatch(x):
            raise ValueError("invalid rational encoding")
    elif type(x) is not int:
        raise ValueError("expected an exact integer or rational string")
    v = Q(x)
    if max(v.numerator.bit_length(), v.denominator.bit_length()) > bits:
        raise ValueError("coefficient outside fragment")
    return v


def _vars(names, index):
    if type(names) is not list or not 1 <= len(names) <= 4:
        raise ValueError("expected 1..4 variable names")
    if any(type(n) is not str or not _IDENTIFIER.fullmatch(n) for n in names):
        raise ValueError("invalid variable")
    if len(set(names)) != len(names) or type(index) is not str or index not in names:
        raise ValueError("duplicate or missing variable")
    return names.index(index)


def _terms(raw, n, j, primitive=False):
    if type(raw) is not list or len(raw) > (_MAX_PRIMITIVE if primitive else _MAX_FORCING):
        raise ValueError("monomial capacity")
    terms = {}
    for t in raw:
        if type(t) not in (list, tuple) or len(t) != 2:
            raise ValueError("invalid monomial")
        c, exp = t
        if type(exp) not in (list, tuple) or len(exp) != n or any(
            type(e) is not int or not 0 <= e <= _MAX_DEG + (primitive and i == j)
            for i, e in enumerate(exp)
        ):
            raise ValueError("invalid exponent vector")
        key = tuple(exp)
        terms[key] = terms.get(key, Q(0)) + _q(c, 2048 if primitive else 256)
        if max(terms[key].numerator.bit_length(), terms[key].denominator.bit_length()) > 2048:
            raise ValueError("aggregate coefficient outside fragment")
    return {k:v for k,v in terms.items() if v}


def _rows(p):
    return [[str(c), list(e)] for e,c in sorted(p.items()) if c]


def _value(cs, k, m):
    v = Q(0)
    for c in reversed(cs):
        m.tick()
        v = v*k+c
    return v


def _power_template(d, a):
    # (k+a)^d-a^d, normalized to vanish at zero.
    return [Q(0)] + [Q(comb(d,i) * a**(d-i)) for i in range(1,d+1)]


def _difference(F, m):
    out = [Q(0)]*(len(F)-1)
    for j,c in enumerate(F):
        if c:
            for i in range(j):
                m.tick()
                out[i] += c*comb(j,i)
    return out


def _newton_basis(i, memo, m):
    # Program factory: from B_i(k)=binomial(k,i) build B_(i+1).
    # Incrementally shared for all coefficient slices.
    while len(memo) <= i:
        j = len(memo)
        base = memo[-1]
        nxt = [Q(0)] * (j+1)
        for k,c in enumerate(base):
            m.tick()
            nxt[k] -= c*Q(j-1,j)
            nxt[k+1] += c/Q(j)
        memo.append(nxt)
    return memo[i]


def _cegis(P, m, bases):
    # Δ B_(j+1)=B_j. Search the least failing nonnegative input for the
    # current hypothesis; its triangular valuation fixes a new coefficient
    # without changing any accepted earlier constraint. We stop only after
    # exact coefficient replay, never after merely fitting samples.
    x = []
    cs = []
    for k in range(len(P)):
        target = _value(P,k,m)
        v = Q(0)
        for j,a in cs:
            m.tick()
            v += a*comb(k,j)
        if v != target:
            cs.append((k,target-v))
            x.append(k)
    F = [Q(0)]*(len(P)+1)
    for j,a in cs:
        for i,c in enumerate(_newton_basis(j+1,bases,m)):
            m.tick()
            F[i] += a*c
    return F, {"operator":"cegis_newton","counterexamples":x,"basis_terms":len(cs)}


def _eliminate(P, m):
    # Typed degree pruning: Δ(k^j) has leading coefficient j at degree j-1.
    # The top residual fixes the only rational scale; never enumerate scales.
    r = list(P)
    F = [Q(0)]*(len(P)+1)
    for j in range(len(P),0,-1):
        c = r[j-1]/j
        F[j] = c
        if c:
            for i in range(j):
                m.tick()
                r[i] -= c*comb(j,i)
    return F,{"operator":"constraint_elimination","basis_terms":sum(map(bool,F))}


def _one(P, policy, meter, bases):
    if policy == "auto":
        # A known-degree integral places a sharp constraint on the grammar:
        # dim(F)=d+1, F(0)=0 and the top coefficient is P[d]/(d+1).
        # Enumerate at most three shifts. First reject by low-degree residual.
        d = len(P)
        lead = P[-1]/d
        for a in (0,-1,1):
            meter.tick()
            if lead*((a+1)**d-a**d) != P[0]:
                continue
            F = [c*lead for c in _power_template(d,a)]
            if _difference(F,meter) == P:
                return F,{"operator":"typed_shifted_power","degree":d,"shift":a}
    if policy == "cegis" or (policy == "auto" and len(P) <= 5):
        return _cegis(P,meter,bases)
    return _eliminate(P,meter)


def synthesize(goal, *, budget=10000, macros=(), policy="auto"):
    """Return a candidate/receipt, never a claim of unsat or an accepted proof.

    'auto' selects bounded typed enumeration, counterexample-guided Newton
    construction or exact leading-coefficient elimination. 'cegis' and
    'elimination' isolate two different algorithms for ablation. Structural
    work charges parsed terms, candidate proposals, arithmetic updates, and
    replayed coefficients; not elapsed time, instructions, FLOPs or tokens.
    """
    meter = _Meter(budget)
    trace = []
    try:
        if type(goal) is dict and goal.get("kind") == "binomial_moment":
            return _binomial_moment(goal,meter)
        if type(goal) is not dict or goal.get("kind") != _GOAL:
            raise ValueError("unsupported goal")
        if policy not in ("auto","cegis","elimination"):
            raise ValueError("unknown policy")
        names, index = goal["variables"], goal["index"]
        j = _vars(names,index)
        raw = goal["terms"]
        if type(raw) is not list or len(raw) > _MAX_FORCING:
            raise ValueError("monomial capacity")
        meter.tick(1+len(raw))
        P = _terms(raw,len(names),j)
        if type(macros) not in (list,tuple) or len(macros)>16:
            raise ValueError("macro capacity")
        # A hint from LIBRARY is always rebound to the whole original goal.
        # Rejected proposals do not turn into learned mathematical facts.
        for mac in macros:
            meter.tick()
            if type(mac) is not dict or not isinstance(mac.get("terms"),list):
                continue
            rows = mac["terms"]
            if len(rows)>_MAX_PRIMITIVE:
                continue
            meter.tick(len(rows))
            try:
                F = _terms(rows,len(names),j,True)
            except (ValueError,ZeroDivisionError):
                continue
            if all(e[j] for e in F) and _multi_diff(F,j,meter) == P:
                trace.append({"operator":"checked_library_macro"})
                return _candidate(names,index,F,trace,meter)
        slices = {}
        for e,c in P.items():
            key = e[:j]+e[j+1:]
            slices.setdefault(key,{})[e[j]] = c
        basis = [[Q(1)]]
        states, F = {}, {}
        for shape,row in sorted(slices.items()):
            meter.tick()
            d = max(row)
            lead = row[d]
            # Normalize scalar multiples, reuse the same symbolic operation
            # even when it occurs on a different parameter monomial.
            normalized = tuple(row.get(i,Q(0))/lead for i in range(d+1))
            if normalized in states:
                v = states[normalized]
                step = {"operator":"shared_subexpression"}
            else:
                v,step = _one(list(normalized),policy,meter,basis)
                # Independent acceptance is outside synthesis, but reject
                # internally inconsistent candidates already at this boundary.
                if _difference(v,meter) != list(normalized):
                    raise ArithmeticError("internal residual")
                states[normalized] = v
            trace.append(dict(step, parameter_exponents=list(shape)))
            for i,x in enumerate(v):
                meter.tick()
                if x:
                    c = x*lead
                    if max(c.numerator.bit_length(),c.denominator.bit_length()) > 2048:
                        raise _Limit("primitive coefficient outside fragment")
                    F[shape[:j]+(i,)+shape[j:]] = c
                    if len(F)>_MAX_PRIMITIVE:
                        raise _Limit("primitive monomial capacity")
        return _candidate(names,index,F,trace,meter)
    except (ValueError,KeyError,TypeError,ZeroDivisionError,_Limit) as e:
        return {"status":"open","reason":str(e),"work":meter.used,"trace":trace}


def _multi_diff(F,j,meter):
    out = {}
    for e,c in F.items():
        for i in range(e[j]):
            meter.tick()
            k = e[:j]+(i,)+e[j+1:]
            out[k] = out.get(k,Q(0))+c*comb(e[j],i)
    return {e:c for e,c in out.items() if c}


def _candidate(names,index,F,trace,meter):
    return {"status":"candidate","certificate":{"kind":_CERT,"variables":list(names),
            "index":index,"primitive":_rows(F)},"work":meter.used,"trace":trace}


def specialize_sum(certificate, *, lower, upper, parameters):
    """Execute the compiled interval-sum program, after PROOF authorizes it.

    Integral endpoints L<=U, interval [L,U); arbitrary rational parameters.
    Telescoping gives exact answers, including negative or equal endpoints.
    Does not verify a certificate against a goal; this is evaluation only.
    """
    if type(certificate) is not dict or certificate.get("kind") != _CERT:
        raise ValueError("expected a polynomial primitive certificate")
    if any(type(k) is not int or k.bit_length()>256 for k in (lower,upper)) or lower>upper:
        raise ValueError("expected ordered bounded integer endpoints")
    names,index = certificate["variables"],certificate["index"]
    j = _vars(names,index)
    if type(parameters) is not dict or set(parameters)!=set(names)-{index}:
        raise ValueError("parameter names mismatch")
    vals = {i:_q(parameters[n],256) for i,n in enumerate(names) if i!=j}
    F = _terms(certificate["primitive"],len(names),j,True)
    total = Q(0)
    for e,c in F.items():
        term = c*(upper**e[j]-lower**e[j])
        for i,v in vals.items():
            term *= v**e[i]
        total += term
    return str(total)


def _binomial_moment(goal, meter):
    """Synthesize a discrete integration-by-parts proof, not a fitted moment.

    Over Q[param,n][k], T(Q)=(n-k)Q(k+1)-kQ(k) raises k-degree by one
    with leading coefficient -2*lc(Q). This triangular action determines
    Q and remainder R in the coefficient ring. If D=T(Q)+R then, on
    multiplying by binomial(n,k) and summing over integer 0<=k<=n,
    consecutive k*binomial(n,k)*Q(k) terms cancel and the boundary vanishes.
    Thus the exact moment of D is 2^n R(n,params) for every natural n.
    """
    names,index,size = goal["variables"],goal["index"],goal["size"]
    j = _vars(names,index)
    if type(size) is not str or size == index or size not in names:
        raise ValueError("distinct natural size variable required")
    z = names.index(size)
    raw = goal["terms"]
    if type(raw) is not list or len(raw)>_MAX_FORCING:
        raise ValueError("monomial capacity")
    meter.tick(1+len(raw))
    residual = _terms(raw,len(names),j)
    if any(sum(e)>_MAX_DEG for e in residual):
        raise ValueError("total degree exceeds binomial fragment")
    quotient = {}
    once = len(residual)
    for degree in range(max((e[j] for e in residual),default=0),0,-1):
        # Canonical order per degree; a column of T has no other monomial
        # with this same k-degree. Its lower terms create new obligations.
        meter.tick(len(residual))
        leading = sorted(e for e in residual if e[j]==degree)
        for e in leading:
            c = -residual.pop(e)/2
            q = list(e)
            q[j] -= 1
            quotient[tuple(q)] = c
            d = degree-1
            for h in range(d+1):
                meter.tick()
                scale = c*comb(d,h)
                # Lower coefficients of -k*(k+1)^d. Top term already removed.
                if h < d:
                    key = list(q)
                    key[j] = h+1
                    t = tuple(key)
                    residual[t] = residual.get(t,Q(0))+scale
                    if not residual[t]:
                        del residual[t]
                # n*(k+1)^d, which always has lower k-degree.
                key = list(q)
                key[j] = h
                key[z] += 1
                t = tuple(key)
                residual[t] = residual.get(t,Q(0))-scale
                if not residual[t]:
                    del residual[t]
            if len(quotient)+len(residual)>_MAX_PRIMITIVE:
                raise _Limit("binomial coefficient support limit")
    if any(max(c.numerator.bit_length(),c.denominator.bit_length()) > 2048
           for row in (quotient,residual) for c in row.values()):
        raise _Limit("binomial coefficient size limit")
    return {"status":"candidate","work":meter.used,
            "trace":[{"operator":"binomial_weighted_telescoping",
                      "input_monomials":once,"eliminated_columns":len(quotient)}],
            "certificate":{"kind":"binomial_stein_identity","variables":list(names),
                           "index":index,"size":size,"quotient":_rows(quotient),
                           "remainder":_rows(residual)}}


def specialize_binomial_moment(certificate, *, size, parameters):
    """Evaluate a previously PROOF-verified formula on a bounded input."""
    if type(certificate) is not dict or certificate.get("kind") != "binomial_stein_identity":
        raise ValueError("binomial moment certificate required")
    names,index,n = certificate["variables"],certificate["index"],certificate["size"]
    j = _vars(names,index)
    if n == index or n not in names or type(size) is not int or not 0 <= size <= 4096:
        raise ValueError("expected natural size in [0,4096]")
    if type(parameters) is not dict or set(parameters) != set(names)-{index,n}:
        raise ValueError("parameter names mismatch")
    vals = [Q(0) if v==index else (Q(size) if v==n else _q(parameters[v],256)) for v in names]
    r = _terms(certificate["remainder"],len(names),j)
    total = Q(0)
    for e,c in r.items():
        if e[j] or sum(e)>_MAX_DEG:
            raise ValueError("invalid remainder")
        for value,power in zip(vals,e):
            c *= value**power
        total += c
    total *= 2**size
    if max(total.numerator.bit_length(),total.denominator.bit_length()) > 12000:
        raise ValueError("rational evaluation result exceeds output bound")
    return str(total)
