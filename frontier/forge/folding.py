"""Certificates for Sidorenko inequalities via percolating graph folds.

The certificate is a sequence of involutions and chosen sides. No finite
sampling is used as evidence. See docs/RELATIONAL-RESEARCH.md for the lemma.
"""
from .ir import digest

KIND = "graph_density_bound"


def require(test):
    if not test:
        raise ValueError("invalid graph pattern or fold")


def parse(p):
    require(type(p) is dict and set(p)=={"kind","vertices","edges"} and p["kind"]==KIND)
    n,edges = p["vertices"],p["edges"]
    require(type(n) is int and 2<=n<=24 and type(edges) is list and 1<=len(edges)<=96)
    adj = [set() for _ in range(n)]
    for e in edges:
        require(type(e) is list and len(e)==2 and all(type(v) is int and 0<=v<n for v in e))
        i,j = e
        require(i!=j and j not in adj[i])
        adj[i].add(j)
        adj[j].add(i)
    colors = {}
    for i in range(n):
        if i in colors:
            continue
        colors[i] = 0
        todo = [i]
        while todo:
            j = todo.pop()
            for k in adj[j]:
                if k not in colors:
                    colors[k] = 1-colors[j]
                    todo.append(k)
                require(colors[k]!=colors[j])
    return adj


class Exhausted(Exception):
    pass


def involutions(adj,tick):
    """Generate adjacency-preserving involutions, assigning both directions at once."""
    n = len(adj)
    image = {}
    def extend():
        tick()
        if len(image)==n:
            yield tuple(image[i] for i in range(n))
            return
        i = max((j for j in range(n) if j not in image),
                key=lambda j:len(adj[j].intersection(image)))
        for k in range(n):
            if k in image or len(adj[i])!=len(adj[k]) or k in adj[i]:
                continue
            if not adj[i] and i!=k:
                continue
            if any((a in adj[i])!=(b in adj[k]) for a,b in image.items()):
                continue
            image[i],image[k] = k,i
            yield from extend()
            del image[i]
            if i!=k:
                del image[k]
    yield from extend()


def sides(adj,sigma,tick):
    remaining = {i for i,v in enumerate(sigma) if v!=i}
    pairs = []
    while remaining:
        start = min(remaining)
        part,queue = {start},[start]
        while queue:
            for j in adj[queue.pop()] & remaining - part:
                part.add(j)
                queue.append(j)
        other = {sigma[i] for i in part}
        if part & other:
            return
        pairs.append((part,other))
        remaining -= part | other
    if pairs:
        for mask in range(1<<len(pairs)):
            tick()
            yield set().union(*(pair[(mask>>i)&1] for i,pair in enumerate(pairs)))


def folding_search(problem, *, budget):
    work = 0
    def tick():
        nonlocal work
        if work>=budget:
            raise Exhausted()
        work += 1
    try:
        adj = parse(problem)
        edges = [tuple(sorted(e)) for e in problem["edges"]]
        ids = {e:i for i,e in enumerate(edges)}
        start = frozenset(range(len(edges)))
        moves = {}
        if len(start)>1:
            for sigma in involutions(adj,tick):
                for side in sides(adj,sigma,tick):
                    f = [i if i in side else j for i,j in enumerate(sigma)]
                    move = tuple(ids[tuple(sorted((f[u],f[v])))] for u,v in edges)
                    if len(set(move))<len(edges):
                        moves.setdefault(move,[list(sigma),sorted(side)])
                    if len(moves)>=256:
                        break
                if len(moves)>=256 or (moves and work>=budget//3):
                    break
        # Beam search retains small images, including equal-size rearrangements.
        frontier = {start:[]}
        seen = {start}
        for depth in range(49):
            upcoming = {}
            for state,path in frontier.items():
                if len(state)==1:
                    return dict(certificate=dict(contract=digest(problem),folds=path),work=work)
                if depth==48:
                    continue
                for move,step in moves.items():
                    tick()
                    new = frozenset(move[i] for i in state)
                    if new in seen:
                        continue
                    if len(new)==1:
                        return dict(certificate=dict(contract=digest(problem),folds=path+[step]),work=work)
                    seen.add(new)
                    upcoming[new] = path+[step]
                    if len(seen)>=16000:
                        raise Exhausted()
            if not upcoming:
                break
            frontier = dict(sorted(upcoming.items(),key=lambda kv:len(kv[0]))[:32])
    except (ValueError,TypeError,KeyError,Exhausted):
        pass
    return dict(work=work,certificate=None,reason="no certified collapse within limits")


def check_folds(p,c):
    """Check the edge partition, the involution and each image independently."""
    try:
        adj = parse(p)
        n = len(adj)
        require(type(c) is dict and set(c)=={"contract","folds"} and c["contract"]==digest(p))
        require(type(c["folds"]) is list and len(c["folds"])<=48)
        edges = {frozenset(e) for e in p["edges"]}
        image = edges
        sizes = [len(image)]
        for step in c["folds"]:
            require(type(step) is list and len(step)==2)
            s,side = step
            require(type(s) is list and len(s)==n and type(side) is list)
            require(all(type(v) is int and 0<=v<n for v in s+side))
            require(all(s[s[i]]==i for i in range(n)))
            fixed = {i for i in range(n) if s[i]==i}
            left,right = set(side),{s[i] for i in side}
            require(len(left)==len(side) and left and not left & right)
            require(len(left)+len(right)+len(fixed)==n)
            require(not any(adj[i] & right for i in left))
            require({frozenset(s[i] for i in e) for e in edges}==edges)
            image = {frozenset(s[i] if i in right else i for i in e) for e in image}
            require(image<=edges)
            sizes.append(len(image))
        require(len(image)==1)
        return dict(accepted=True,polarity="proof",work=len(sizes),sizes=sizes,
                    scope="t(H,G) >= t(K2,G)^|E(H)| for every finite nonempty simple graph G, homomorphisms may identify vertices")
    except (ValueError,TypeError,KeyError,IndexError):
        return dict(accepted=False)


def components(adj):
    remaining = set(range(len(adj)))
    groups = []
    while remaining:
        i = min(remaining)
        remaining.remove(i)
        path = [i]
        edges = []
        for x in path:
            for y in sorted(adj[x] & remaining):
                path.append(y)
                edges.append([x,y])
                remaining.remove(y)
        if edges:
            groups.append((path,edges))
    return groups


def induced(adj,vertices):
    order = sorted(vertices)
    return dict(kind=KIND,vertices=len(order),edges=[
        [i,j] for i,x in enumerate(order) for j,y in enumerate(order) if i<j and y in adj[x]])


def discover(problem, *, budget):
    try:
        adj = parse(problem)
    except (ValueError,TypeError,KeyError):
        return dict(work=0,certificate=None,reason="expected a simple bipartite pattern")
    groups = components(adj)
    if len(groups)==1 and len(groups[0][1])!=len(problem["edges"]):
        from .tree_gluing import search
        # Protect an alternative language when the automorphism search stalls.
        reserve = budget // 2 if sum(map(bool, adj)) <= 12 else 0
        first = folding_search(problem, budget=budget-reserve)
        if first["certificate"] or not reserve:
            return first
        bags, spent = search(adj, budget-first["work"])
        work = first["work"] + spent
        if bags:
            return dict(work=work, certificate=dict(contract=digest(problem), bags=bags))
        return dict(first, work=work, reason="fold and compatible tree searches remain open")
    spent,parts = 0,[]
    for vertices,tree in groups:
        sub = induced(adj,vertices)
        if len(tree)==len(sub["edges"]):
            if spent+len(tree)>budget:
                return dict(work=spent,certificate=None,reason="tree budget")
            parts.append(dict(vertices=vertices,tree=tree))
            spent += len(tree)
        else:
            out = folding_search(sub,budget=budget-spent)
            spent += out["work"]
            if not out["certificate"]:
                return dict(work=spent,certificate=None,reason="unresolved component")
            parts.append(dict(vertices=vertices,proof=out["certificate"]))
    return dict(work=spent,certificate=dict(contract=digest(problem),parts=parts))


def verify(p,c):
    if type(c) is dict and "bags" in c:
        from .tree_gluing import replay
        require(set(c) == {"contract", "bags"} and c["contract"] == digest(p))
        return replay(parse(p), c["bags"])
    if type(c) is not dict or "parts" not in c:
        return check_folds(p,c)
    try:
        adj = parse(p)
        require(set(c)=={"contract","parts"} and c["contract"]==digest(p))
        require(type(c["parts"]) is list and 1<=len(c["parts"])<=len(adj))
        used = set()
        work = 0
        for part in c["parts"]:
            require(type(part) is dict)
            vertices = part["vertices"]
            require(type(vertices) is list and 2<=len(vertices)<=len(adj))
            require(all(type(x) is int and 0<=x<len(adj) for x in vertices))
            group = set(vertices)
            require(len(group)==len(vertices) and not group & used)
            require(all(adj[x] <= group for x in group))
            used.update(group)
            if "tree" in part:
                require(set(part)=={"vertices","tree"} and type(part["tree"]) is list)
                reached = {vertices[0]}
                require(len(part["tree"])==len(vertices)-1)
                for edge in part["tree"]:
                    require(type(edge) is list and len(edge)==2 and all(type(i) is int for i in edge))
                    x,y = edge
                    require(x in reached and y not in reached and y in adj[x])
                    reached.add(y)
                require(group==reached and sum(len(adj[x]) for x in group)==2*len(part["tree"]))
                work += len(part["tree"])
            else:
                require(set(part)=={"vertices","proof"})
                result = check_folds(induced(adj,group),part["proof"])
                require(result["accepted"])
                work += result["work"]
        require(all(not row or x in used for x,row in enumerate(adj)))
        return dict(accepted=True,polarity="proof",work=work,
                    scope="homomorphism density lower bound by tree entropy and disjoint multiplication")
    except (ValueError,TypeError,KeyError,IndexError):
        return dict(accepted=False)
