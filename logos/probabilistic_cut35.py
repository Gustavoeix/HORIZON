"""Constructive weighted max-cut lower bound via conditional expectation."""
from fractions import Fraction


def parse(s):
    if type(s) is not dict or set(s) != {"vertices","edges"}:
        raise ValueError("weighted graph fields")
    n, es = s["vertices"],s["edges"]
    if type(n) is not int or not 1 <= n <= 512 or type(es) is not list or len(es) > 8192:
        raise ValueError("weighted graph capacity")
    edges = {}
    for row in es:
        if type(row) is not list or len(row) != 4 or any(type(v) is not int for v in row):
            raise ValueError("edge is [u,v,numerator,denominator]")
        u,v,p,q = row
        e = tuple(sorted((u,v)))
        if not (0 <= u < n and 0 <= v < n and u != v and 0 <= p <= 10**6 and 1 <= q <= 10**6) or e in edges:
            raise ValueError("simple nonnegative weighted graph")
        edges[e] = Fraction(p,q)
    return n, edges


def solve(spec, budget=100000):
    n, edges = parse(spec)
    if type(budget) is not int or not 1 <= budget <= 100000:
        raise ValueError("weighted cut work budget")
    work = n + 3 * len(edges)
    if work > budget:
        return dict(status="open", work=0, requirement=work)
    score = [[Fraction(0),Fraction(0)] for _ in range(n)]
    out = [[] for _ in range(n)]
    labels = []
    for (u,v), w in edges.items():
        out[u].append((v,w))
    for u in range(n):
        # Outgoing edges to unassigned vertices contribute the same W/2
        # regardless of this bit. Only its edges to assigned vertices matter.
        bit = int(score[u][1] > score[u][0])
        labels.append(bit)
        for v,w in out[u]:
            score[v][1-bit] += w
    witness = dict(side=labels)
    if verify(spec, witness) != "proved":
        raise AssertionError("independent expected cut lower bound replay")
    return dict(status="proved",scope="submitted finite simple nonnegative weighted graph; lower bound, not maximum",
                certificate=witness,work=work)


def verify(spec, cert):
    n,edges=parse(spec)
    if type(cert) is not dict or set(cert)!={"side"}:
        return "rejected"
    bits=cert["side"]
    if type(bits) is not list or len(bits)!=n or any(type(x) is not int or not 0<=x<=1 for x in bits):
        return "rejected"
    cut=sum(w for (u,v),w in edges.items() if bits[u]!=bits[v])
    return "proved" if 2*cut>=sum(edges.values()) else "rejected"
