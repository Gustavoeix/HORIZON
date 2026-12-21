"""Exact rational primal-dual SDP certificates and a constructive MaxCut scope."""
from collections import deque
from fractions import Fraction as F
from hashlib import sha256
import json

MAX_DIMENSION = 20
MAX_CONSTRAINTS = 64
MAX_WORK = 100000
SCOPE = "submitted rational SDP: maximize <C,X> with specified equality constraints and X positive semidefinite"


def _number(value, bits):
    if type(value) is int and value.bit_length() <= bits:
        return F(value)
    if (type(value) is list and len(value) == 2
            and all(type(x) is int and x.bit_length() <= bits for x in value)
            and value[1] > 0):
        return F(*value)
    raise ValueError("bounded rational must be integer or [numerator,positive denominator]")


def _wire(q):
    return [q.numerator, q.denominator]


def _vector(value, n, bits):
    if type(value) is not list or len(value) != n:
        raise ValueError("incorrect vector dimension")
    return tuple(_number(q, bits) for q in value)


def _matrix(value, n, bits, *, symmetric=False):
    if type(value) is not list or len(value) != n:
        raise ValueError("incorrect matrix dimension")
    mat = tuple(_vector(row, n, bits) for row in value)
    if symmetric and any(mat[i][j] != mat[j][i] for i in range(n) for j in range(i)):
        raise ValueError("matrix must be exactly symmetric")
    return mat


def contract_digest(spec):
    """Bind the original, exact wire request, including its interpretation."""
    return sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _read(spec):
    if type(spec) is not dict:
        raise ValueError("expected SDP specification")
    kind = spec.get("kind")
    if kind == "equality_sdp":
        if set(spec) != {"kind", "objective", "constraints"}:
            raise ValueError("expected objective and equality constraints")
        c = spec["objective"]
        rows = spec["constraints"]
        if type(c) is not list or not 1 <= len(c) <= MAX_DIMENSION:
            raise ValueError("SDP dimension")
        n = len(c)
        if type(rows) is not list or len(rows) > MAX_CONSTRAINTS:
            raise ValueError("SDP equality constraint bound")
        a, b = [], []
        for row in rows:
            if type(row) is not dict or set(row) != {"matrix", "rhs"}:
                raise ValueError("matrix and rhs are required")
            a.append(_matrix(row["matrix"], n, 64, symmetric=True))
            b.append(_number(row["rhs"], 64))
        return _matrix(c, n, 64, symmetric=True), a, b, None
    if kind != "maxcut" or set(spec) != {"kind", "vertices", "edges"}:
        raise ValueError("expected exact equality_sdp or weighted simple maxcut spec")
    n, raw_edges = spec["vertices"], spec["edges"]
    if type(n) is not int or not 1 <= n <= MAX_DIMENSION:
        raise ValueError("graph vertex bound")
    if type(raw_edges) is not list or len(raw_edges) > n * (n - 1) // 2:
        raise ValueError("graph edge bound")
    edges = {}
    c = [[F(0) for _ in range(n)] for _ in range(n)]
    for edge in raw_edges:
        if type(edge) is not list or len(edge) not in {2, 3}:
            raise ValueError("edge requires [u,v] or [u,v,w]")
        u, v = edge[:2]
        if any(type(i) is not int or not 0 <= i < n for i in (u, v)) or u == v:
            raise ValueError("edge endpoints must be distinct graph vertices")
        u, v = sorted((u, v))
        w = _number(edge[2], 64) if len(edge) == 3 else F(1)
        if w <= 0 or (u, v) in edges:
            raise ValueError("simple graph and strictly positive weights required")
        edges[u, v] = w
        for i, j, sign in ((u, u, 1), (v, v, 1), (u, v, -1), (v, u, -1)):
            c[i][j] += sign * w / 4
    # Each equality extracts one exact diagonal entry of X.
    a = [tuple(tuple(F(i == j == k) for j in range(n)) for i in range(n)) for k in range(n)]
    return tuple(map(tuple, c)), a, [F(1)] * n, edges


def _inner(a, x):
    return sum((u * v for ap, xp in zip(a, x) for u, v in zip(ap, xp)), F(0))


def _slack(c, a, y):
    n = len(c)
    return tuple(tuple(-c[i][j] + sum((q * M[i][j] for q, M in zip(y, a) if q), F(0))
                       for j in range(n)) for i in range(n))


def _factor(value, n):
    if type(value) is not dict or set(value) != {"L", "D"}:
        raise ValueError("expected unit-lower LDL transpose witness")
    L = _matrix(value["L"], n, 2048)
    D = _vector(value["D"], n, 2048)
    if any(x < 0 for x in D) or any(L[i][i] != 1 or any(L[i][i+1:]) for i in range(n)):
        raise ValueError("LDL transpose witness requires nonnegative D and unit lower L")
    return L, D


def _matches(a, factor):
    # Independent verifier: multiply the supplied factors rather than running
    # the constructor's elimination. Input matrix is known symmetric.
    L, D = factor
    return all(a[i][j] == sum((L[i][k] * D[k] * L[j][k] for k in range(j + 1)), F(0))
               for i in range(len(D)) for j in range(i + 1))


def verify(spec, cert):
    """Recompute everything relevant to weak duality and any claimed cut bound."""
    try:
        c, a, b, edges = _read(spec)
        required = {"kind", "contract_sha256", "primal", "dual", "primal_ldl", "slack_ldl"}
        optional = {"cut"} if edges is not None else set()
        if (type(cert) is not dict or not required <= set(cert) <= required | optional
                or cert["kind"] != "rational_sdp_ldl_v1" or cert["contract_sha256"] != contract_digest(spec)):
            return dict(status="rejected", valid=False, reason="certificate must bind the exact submitted SDP")
        n = len(c)
        X, y = _matrix(cert["primal"], n, 2048, symmetric=True), _vector(cert["dual"], len(b), 2048)
        X_fac = _factor(cert["primal_ldl"], n)
        S_fac = _factor(cert["slack_ldl"], n)
        S = _slack(c, a, y)
        if (any(_inner(M, X) != r for M, r in zip(a, b))
                or not _matches(X, X_fac) or not _matches(S, S_fac)):
            return dict(status="rejected", valid=False, reason="primal constraint or exact PSD reconstruction failed")
        primal_value, dual_value = _inner(c, X), sum((z * yi for z, yi in zip(b, y)), F(0))
        gap = dual_value - primal_value
        if gap < 0:
            return dict(status="rejected", valid=False, reason="negative duality gap")
        out = dict(status="optimal_sdp" if gap == 0 else "certified_bounds", valid=True, conclusion="verified",
                   scope=SCOPE, primal_value=_wire(primal_value), dual_value=_wire(dual_value), gap=_wire(gap),
                   primal_rank=sum(d > 0 for d in X_fac[1]), slack_rank=sum(d > 0 for d in S_fac[1]))
        if edges is not None:
            all_integral = all(w.denominator == 1 for w in edges.values())
            cut_ceiling = min(dual_value, sum(edges.values(), F(0)))
            if all_integral:
                cut_ceiling = F(cut_ceiling.__floor__())
            out.update(graph_scope="maximum cut weight of the submitted graph", maxcut_upper_bound=_wire(cut_ceiling))
            if "cut" in cert:
                signs = cert["cut"]
                if (type(signs) is not list or len(signs) != n
                        or any(type(x) is not int or x not in (-1, 1) for x in signs)):
                    return dict(status="rejected", valid=False, reason="explicit cut must be a vector of signs")
                weight = sum((w for (u, v), w in edges.items() if signs[u] != signs[v]), F(0))
                if weight > cut_ceiling:
                    return dict(status="rejected", valid=False, reason="cut violates certified dual bound")
                out.update(cut_weight=_wire(weight), cut_optimal=weight == cut_ceiling)
        return out
    except (ValueError, TypeError, OverflowError):
        return dict(status="rejected", valid=False, reason="unrecognized or oversized SDP data")


def _ldl(a):
    n = len(a)
    L = [[F(i == j) for j in range(n)] for i in range(n)]
    D = [F(0)] * n
    for i in range(n):
        d = a[i][i] - sum((L[i][k] ** 2 * D[k] for k in range(i)), F(0))
        if d < 0:
            return None
        D[i] = d
        for j in range(i + 1, n):
            r = a[j][i] - sum((L[j][k] * D[k] * L[i][k] for k in range(i)), F(0))
            if d:
                L[j][i] = r / d
            elif r:
                return None
            # A zero pivot in a PSD Schur complement has a zero column.
    return L, D


def _matrix_wire(mat):
    return [[_wire(q) for q in row] for row in mat]


def _factor_wire(fac):
    L, D = fac
    return {"L": _matrix_wire(L), "D": [_wire(q) for q in D]}


def _maxcut_start(c, a, edges):
    n = len(c)
    adj = [dict() for _ in range(n)]
    for (i, j), w in edges.items():
        adj[i][j] = adj[j][i] = w
    X = [[F(0) for _ in range(n)] for _ in range(n)]
    y = [2 * c[i][i] for i in range(n)]
    seen = {}
    cut = [0] * n
    for first in range(n):
        if first in seen:
            continue
        seen[first] = 1
        queue = deque([first])
        vertices = []
        bipartite = True
        while queue:
            v = queue.popleft()
            vertices.append(v)
            for u in sorted(adj[v]):
                if u not in seen:
                    seen[u] = -seen[v]
                    queue.append(u)
                elif seen[u] == seen[v]:
                    bipartite = False
        vs = sorted(vertices)
        local = {}
        if bipartite:
            local = {v: seen[v] for v in vs}
        else:
            # Deterministic weight-aware cut, independent of SDP optimality.
            for v in vs:
                plus = sum((w for u, w in adj[v].items() if local.get(u) == -1), F(0))
                minus = sum((w for u, w in adj[v].items() if local.get(u) == 1), F(0))
                local[v] = 1 if plus >= minus else -1
        for v in vs:
            cut[v] = local[v]
        if len(vs) == 3 and all(len(adj[v]) == 2 for v in vs):
            w = next(iter(adj[vs[0]].values()))
            if all(z == w for v in vs for z in adj[v].values()):
                for i in vs:
                    y[i] = F(3, 4) * w
                    for j in vs:
                        X[i][j] = F(1) if i == j else F(-1, 2)
                continue
        for i in vs:
            for j in vs:
                X[i][j] = F(local[i] * local[j])
    return X, y, cut, _slack(c, a, y)


def solve(spec, budget=MAX_WORK):
    c, a, b, edges = _read(spec)
    if type(budget) is not int or not 1 <= budget <= MAX_WORK:
        raise ValueError("bounded SDP work budget")
    if edges is None:
        return dict(status="open", scope=SCOPE, reason="generic SDP requires a supplied certificate; no completeness claim")
    n = len(c)
    work = 4 * n**3 + 2 * n**2 * len(a) + n + 2 * len(edges)
    if work > budget:
        return dict(status="open", scope=SCOPE, reserved_work=work, reason="conservative construction and replay budget")
    X, y, cut, S = _maxcut_start(c, a, edges)
    XF, SF = _ldl(X), _ldl(S)
    if XF is None or SF is None:
        raise AssertionError("internally generated positive semidefinite matrix failed factorization")
    cert = dict(kind="rational_sdp_ldl_v1", contract_sha256=contract_digest(spec),
                primal=_matrix_wire(X), dual=[_wire(q) for q in y],
                primal_ldl=_factor_wire(XF), slack_ldl=_factor_wire(SF), cut=cut)
    result = verify(spec, cert)
    if not result["valid"]:
        return dict(status="open", scope=SCOPE, reserved_work=work, reason="constructed witness did not pass bounded exact replay")
    return dict(result, certificate=cert, reserved_work=work)
