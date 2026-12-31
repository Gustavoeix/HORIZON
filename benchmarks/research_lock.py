"""Precommitted problem generator. No solver imports or answer keys."""
from itertools import combinations
from random import Random

BASE = 'decb0fa5f8445d12c74ba0227fcef8f565c665c0'
PRIMARY = 10_000
LOW = 1_000


def graph(n, edges):
    return dict(kind='graph_density_bound', vertices=n, edges=[list(e) for e in edges])


def systems():
    """Development questions spanning amenable, inaccessible and invalid conjectures."""
    for i, a in enumerate((
        [[1, 1, -1, -1]], [[2, -2, 3, -3]], [[1, 1, -2, 0]],
        [[1, 1, 1, 1]], [[1, 2, -4, 1]], [[1, 1, 1, -1, -1, -1]],
        [[2, -2, -2, 2]], [[2, 0, -2, 0, 1, -1], [0, 1, -1, 2, 0, -2]],
        [[1, -1, 2, -2, 3, -3], [2, -2, 0, 0, 1, -1]],
        [[1, 2, -1, -2, 0, 0], [1, 2, 0, 0, -1, -2]])):
        yield 'add'+str(i),dict(kind='additive_density', equations=a)
    for n in (4,8,14):
        yield 'cycle'+str(n),graph(n,((i,(i+1)%n) for i in range(n)))
    for a,b in [(2,3),(4,5),(8,9)]:
        yield f'grid{a}.{b}',graph(a+b,((i,a+j) for i in range(a) for j in range(b)))
    for k in [3,4,5]:
        yield 'crown'+str(k), graph(k*2,((i,k+j) for i in range(k) for j in range(k) if i!=j))
    for k in (3,4):
        yield 'sub'+str(k),graph(2*k+k*k,((v,2*k+k*i+j) for i in range(k) for j in range(k)
                                                          for v in (i,k+j)))
    for i, shapes in enumerate([[[0,1]],[[0,1,2],[0,2,4]],[[0,37]],[[0,37],[0,52],[0,89]],
                                [[0,13],[0,22]],[[0,53,106]],[[0,17,39],[0,22,39]],
                                [[0,3],[0,7],[0,10],[0,17]],[[0,41,82],[0,9,18]],
                                [[0,1,2],[0,2,4],[0,3,6],[0,4,8],[0,5,10]]]):
        yield 'packing'+str(i),dict(kind='avoidance_density',shapes=shapes)
        yield 'color'+str(i),color(2,shapes)
    for i, moves in enumerate((
        [(1,0,-1,0),(0,1,0,-1)],[(1,0,-1,1),(0,1,1,-1)],
        [(2,0,-2,0),(0,1,0,-1)],[(1,0,0,1),(1,1,-1,-1),(0,1,2,-1)],
        [(1,0,1,0),(1001,0,-1001,0),(0,1,0,-1)],
        [(1,0,-1,1),(0,1,1,-1),(2,0,-2,0)],
        [(1,0,0,2),(0,1,2,0),(1,1,-1,-1)],
        [(1,0,-1,2),(0,1,3,-1),(1,1,-1,-1)],
        [(1,0,-1,1),(0,1,1,-1),(1,1,-1,-1),(1,0,0,1)],
        [(1,0,-1,1),(1,1,-1,-1),(0,1,0,2),(0,3,0,-3)])):
        yield 'moves'+str(i),motion(moves)


def motion(moves):
    return dict(kind='uniform_reachability',
                moves=[dict(guard=[a,b],delta=[c,d]) for a,b,c,d in moves])


def color(k,shapes):
    return dict(kind='infinite_avoidance', colors=k, patterns=[
        ''.join(str(c) if j in s else '?' for j in range(max(s)+1))
        for s in shapes for c in range(k)])


def challenge(seed):
    """Sixteen fresh packets per contract, generated only after implementation freeze."""
    rng = Random(seed)
    for i in range(16):
        n = rng.randint(2,4)
        a = [rng.randint(1,9) for _ in range(n)]
        row = a+[-x for x in a] if i%2 else a+[-sum(a)+1,-1]
        rng.shuffle(row)
        yield f'sum{i}', dict(kind='additive_density',equations=[row])
        l, r = rng.randint(4,7), rng.randint(5,8)
        edges = [(x,l+y) for x in range(l) for y in range(r) if rng.random() < .56]
        yield f'bipartite{i}', graph(l+r,edges or [(0,l)])
        a,b = sorted(rng.sample(range(8,57),2))
        ds = [a,b] + ([a+b] if i%3==1 else [])
        shapes = [[0,x] for x in ds] if i%3 else [[0,a,a+b],[0,b,a+b]]
        yield f'offset{i}', dict(kind='avoidance_density',shapes=shapes)
        yield f'word{i}', color(2 if i%4 else 3,shapes)
        x, y = rng.randint(2,9), rng.randint(2,9)
        rules = [(1,0,-1,x),(0,1,y,-1)] if i%2 else [(1,0,x,0),(0,1,0,y)]
        for _ in range(rng.randint(1,3)):
            a,b = rng.randint(0,5),rng.randint(1,5)
            rules.append((a,b,-a,-b))
        yield f'path{i}', motion(rules)
