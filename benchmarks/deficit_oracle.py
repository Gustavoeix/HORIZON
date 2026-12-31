"""Check the graph primitives on every labelled seven-vertex graph with ten edges.

This is a finite control at q=2. It exercises the reduction before the
contraction threshold. It cannot establish the universal theorem.
"""
from collections import Counter
from itertools import combinations
import json


def audit():
    n,q = 7,2
    pairs = list(combinations(range(n),2))
    distribution = Counter()
    checks = Counter()
    for graph in combinations(pairs,10):
        rows = [0]*n
        for u,v in graph:
            rows[u] |= 1<<v
            rows[v] |= 1<<u
        degree = list(map(int.bit_count,rows))
        w = [max(q+1-d,0) for d in degree]
        H = sum(max(d-q-1,0) for d in degree)
        P = [0]*n
        twice = 0
        for u,v in pairs:
            c = (rows[u]&rows[v]).bit_count()
            twice += c*(c-1)//2
            if c > 1:
                P[u] += c-1
                P[v] += c-1
        C = twice//2
        distribution[C] += 1
        s = [0]*n
        for u,v in graph:
            s[u] += w[v]
            s[v] += w[u]
        V = sum(x*x for x in w)
        if twice != 2*C or sum(P)>4*C or sum(w)!=q-1+H:
            raise ValueError(graph)
        for i,d in enumerate(degree):
            if d==q+1 and P[i]==0:
                checks['clean_odd_neighborhoods'] += 1
                if s[i]<1:
                    raise ValueError(graph)
            if d>q+1 and s[i]<q*(d-q-1)-P[i]:
                raise ValueError(graph)
        if V>3*H+4*C-3 or sum(x*x for x in s)>sum(w)**2+(q-1+2*C)*V:
            raise ValueError(graph)
    return dict(q=q,graphs=sum(distribution.values()),minimum=min(distribution),
                count_by_cycles=dict(sorted(distribution.items())),**checks)


if __name__ == '__main__':
    print(json.dumps(audit(),indent=2))
