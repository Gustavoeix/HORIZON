"""Tiling constructions and replayable, local obstruction invention."""
from collections import defaultdict, deque

from .morphe import key

SCHEMA = "finite_polyomino_tiling_v1"
MAX_CELLS = 48
MAX_TILES = 4
MAX_TILE_AREA = 8
MAX_NODES = 2048
MAX_WORK = 400000


class _Limit(Exception):
    pass


class _Work:
    def __init__(self, n):
        if type(n) is not int or not 0 <= n <= MAX_WORK:
            raise ValueError("tiling work must be 0..400000")
        self.n, self.used = n, 0

    def take(self, n=1):
        if self.used+n > self.n:
            raise _Limit
        self.used+=n


def _cells(raw, lo, hi):
    if type(raw) is not list or not lo <= len(raw) <= hi:
        raise ValueError("cell count")
    if any(type(v) is not list or len(v)!=2 or
           any(type(i) is not int or abs(i)>64 for i in v) for v in raw):
        raise ValueError("integer lattice cells required")
    points=set(map(tuple,raw))
    if len(points)!=len(raw):
        raise ValueError("repeated cell")
    return tuple(sorted(points))


def _connected(shape):
    todo=[shape[0]]; seen=set(todo); points=set(shape)
    for x,y in todo:
        for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if q in points and q not in seen:
                seen.add(q);todo.append(q)
    return len(seen)==len(shape)


def _read(spec):
    if type(spec) is not dict or set(spec)!={"board","tiles","motion"}:
        raise ValueError("board, tiles and motion required")
    board=_cells(spec["board"],1,MAX_CELLS)
    tiles=spec["tiles"]; mode=spec["motion"]
    if type(mode) is not str or mode not in {"translations","rotations","dihedral"}:
        raise ValueError("motion")
    if type(tiles) is not list or not 1<=len(tiles)<=MAX_TILES:
        raise ValueError("tile type count")
    tiles=tuple(_cells(t,2,MAX_TILE_AREA) for t in tiles)
    if not all(map(_connected,tiles)):
        raise ValueError("every tile must be a four-connected polyomino")
    return board,tiles,mode,key(spec)


def _geometric_search(board,tiles,mode,w):
    idx={q:i for i,q in enumerate(board)}
    out=set()
    for tile in tiles:
        shapes=set()
        for reflect in ((False,True) if mode=="dihedral" else (False,)):
            shape=tuple(((-x if reflect else x),y) for x,y in tile)
            for _ in range(1 if mode=="translations" else 4):
                x0,y0=min(shape)
                shapes.add(tuple(sorted((x-x0,y-y0) for x,y in shape)))
                shape=tuple((-y,x) for x,y in shape)
        for shape in sorted(shapes):
            for u,v in board:
                w.take(len(shape))
                p=[idx.get((u+x,v+y)) for x,y in shape]
                if None not in p:
                    out.add(sum(1<<i for i in p))
    return tuple(sorted(out))


def _geometric_replay(board,tiles,mode,w):
    # Independently enumerate using signed permutation matrices and the
    # image of a designated tile cell rather than normalized orientations.
    matrices=[(1,0,0,1)]
    if mode!="translations":
        matrices.extend([(0,-1,1,0),(-1,0,0,-1),(0,1,-1,0)])
    if mode=="dihedral":
        matrices.extend([(-1,0,0,1),(1,0,0,-1),(0,1,1,0),(0,-1,-1,0)])
    index={p:1<<i for i,p in enumerate(board)}
    result=set()
    for shape in tiles:
        a,b=shape[-1]
        for m,n,o,p in matrices:
            offsets=[(m*(x-a)+n*(y-b),o*(x-a)+p*(y-b)) for x,y in shape]
            for x,y in board:
                w.take(len(offsets))
                bits=[index.get((x+u,y+v),0) for u,v in offsets]
                if all(bits):
                    result.add(sum(bits))
    return result


def _indices(mask):
    while mask:
        low=mask & -mask
        yield low.bit_length()-1
        mask^=low


def _local(region, placements, w):
    w.take(len(placements))
    return [p for p in placements if p & region == p]


def _least(region, allowed):
    cells=list(_indices(region))
    cover={i:[] for i in cells}
    for p in allowed:
        for i in _indices(p):
            cover[i].append(p)
    return min(cells,key=lambda i:(len(cover[i]),i)),cover


def _hall(region, allowed, board, work):
    if not allowed or any(p.bit_count()!=2 for p in allowed):
        return None,None
    left=[i for i in _indices(region) if sum(board[i])%2==0]
    right=[i for i in _indices(region) if sum(board[i])%2==1]
    if len(left)<len(right):
        left,right=right,left
    left=set(left); neighbors=defaultdict(set)
    for p in allowed:
        work.take()
        x,y=tuple(_indices(p))
        if y in left:
            x,y=y,x
        if x not in left or y in left:
            return None,None
        neighbors[x].add(y)
    matched={}
    def augment(x, seen):
        for y in sorted(neighbors[x]):
            work.take()
            if y in seen:
                continue
            seen.add(y)
            if y not in matched or augment(matched[y],seen):
                matched[y]=x
                return True
        return False
    unmatched=[]
    for x in sorted(left):
        if not augment(x,set()):
            unmatched.append(x)
    if not unmatched:
        return [(1<<x)|(1<<y) for y,x in sorted(matched.items())],None
    # Alternating reachability produces an actual Hall-deficient set.
    X=set(unmatched);Y=set();queue=deque(unmatched)
    while queue:
        x=queue.popleft()
        for y in sorted(neighbors[x]):
            work.take()
            if y not in Y:
                Y.add(y)
                if y not in matched:
                    raise RuntimeError("matching must be maximum")
                z=matched[y]
                if z not in X:
                    X.add(z);queue.append(z)
    if len(Y)>=len(X):
        raise RuntimeError("expected a deficient set")
    return None,[[i,-1] for i in sorted(X)]+[[i,1] for i in sorted(Y)]


def _modular_obstruction(region, allowed, p, work):
    # Seek w with incidence(P)·w=0 and incidence(region)·w=1 mod p.
    # A local cap saves most of the budget for exact branching.
    local=min(6000,(work.n-work.used)//5)
    def charge(n):
        nonlocal local
        if local<n:
            raise _Limit
        local-=n;work.take(n)
    n=region.bit_length()
    if p==2:
        basis={}; top=1<<n
        try:
            for row in (*allowed,region|top):
                while row & (top-1):
                    charge(1)
                    x=((row & (top-1)) & -(row & (top-1))).bit_length()-1
                    if x not in basis:
                        basis[x]=row
                        break
                    row^=basis[x]
                else:
                    if row:
                        return None
            solution=0
            for x,row in sorted(basis.items(),reverse=True):
                charge(1)
                if ((row & solution).bit_count() + bool(row & top))%2:
                    solution|=1<<x
            return [[i,1] for i in _indices(solution)]
        except _Limit:
            return None
    try:
        basis={}
        for j,mask in enumerate((*allowed,region)):
            charge(1+n)
            row=[(mask>>i)&1 for i in range(n)]+[int(j==len(allowed))]
            while True:
                charge(n)
                x=next((i for i in range(n) if row[i]),None)
                if x is None:
                    if row[-1]:
                        return None
                    break
                if x not in basis:
                    inv=row[x]
                    basis[x]=[v*inv%3 for v in row]
                    break
                v=row[x]
                row=[(a-v*b)%3 for a,b in zip(row,basis[x])]
        z=[0]*n
        for x,row in sorted(basis.items(),reverse=True):
            charge(n)
            z[x]=(row[-1]-sum(a*b for a,b in zip(row,z)))%3
        return [[i,z[i]] for i in range(n) if z[i]]
    except _Limit:
        return None


def _weight(mask, weights):
    return sum(weights.get(i,0) for i in _indices(mask))


def invent_tiling(spec,budget=120000):
    """Search for tiling or whole impossibility certificate, then replay."""
    board,tiles,mode,digest=_read(spec);w=_Work(budget)
    region=(1<<len(board))-1
    proven={}
    try:
        placements=_geometric_search(board,tiles,mode,w)
        def visit(rem):
            if not rem:
                return []
            if rem in proven:
                return None
            if len(proven)>=MAX_NODES:
                raise _Limit
            w.take()
            allowed=_local(rem,placements,w)
            w.take(sum(p.bit_count() for p in allowed))
            pivot,cover=_least(rem,allowed)
            if cover[pivot]:
                tiling,cut=_hall(rem,allowed,board,w)
                if tiling is not None:
                    return tiling
                if cut is not None:
                    proven[rem]={"region":rem,"lemma":"signed_cut","weights":cut}
                    return None
                for p in (2,3):
                    weights=_modular_obstruction(rem,allowed,p,w)
                    if weights is not None:
                        proven[rem]={"region":rem,"lemma":"coloring",
                                     "modulus":p,"weights":weights}
                        return None
            options=sorted(cover[pivot],key=lambda p:(-p.bit_count(),p))
            for piece in options:
                w.take()
                remaining=visit(rem^piece)
                if remaining is not None:
                    return [piece,*remaining]
            proven[rem]={"region":rem,"lemma":"pivot",
                         "cell":pivot,"children":[[p,rem^p] for p in options]}
            return None
        path=visit(region)
        cert=dict(schema=SCHEMA,specification=digest)
        if path is not None:
            cert.update(kind="tiling",pieces=path)
        else:
            # Only include certified subregions reachable from this proof root.
            seen={region};next_regions=[region]
            for r in next_regions:
                for _,child in proven[r].get("children",[]):
                    if child not in seen:
                        seen.add(child);next_regions.append(child)
            cert.update(kind="obstruction",nodes=[proven[r] for r in sorted(seen)])
        audit=verify_tiling(spec,cert,budget)
        if audit["valid"]:
            result=dict(status=audit["conclusion"],certificate=cert,audit=audit,
                        search_work=w.used,placement_count=len(placements))
            if path is not None:
                result["construction"]=[[list(board[i]) for i in _indices(p)] for p in path]
            else:
                result["lemmas"]={k:sum(x["lemma"]==k for x in cert["nodes"])
                                  for k in ("pivot","coloring","signed_cut")}
            return result
        return dict(status="open",reason=audit["reason"],search_work=w.used)
    except _Limit:
        return dict(status="open",reason="bounded search or proof size",search_work=w.used)


def _weights(raw,n,rem,bound):
    if type(raw) is not list or not 1<=len(raw)<=n:
        raise ValueError("weight count")
    out={}
    for entry in raw:
        if type(entry) is not list or len(entry)!=2:
            raise ValueError("weight pair")
        i,v=entry
        if (type(i) is not int or not 0<=i<n or not (rem & (1<<i)) or i in out
                or type(v) is not int or not 0<abs(v)<=bound):
            raise ValueError("invalid scoped weight")
        out[i]=v
    return out


def verify_tiling(spec,cert,budget=120000):
    """Independently reconstruct the allowed placements and replay evidence."""
    board,tiles,mode,digest=_read(spec);w=_Work(budget)
    n=len(board);full=(1<<n)-1
    try:
        if (type(cert) is not dict or cert.get("schema")!=SCHEMA
                or cert.get("specification")!=digest):
            raise ValueError("certificate binding")
        k=cert.get("kind")
        placements=_geometric_replay(board,tiles,mode,w)
        if k=="tiling":
            if set(cert)!={"schema","specification","kind","pieces"}:
                raise ValueError("tiling certificate shape")
            pieces=cert["pieces"]
            if type(pieces) is not list or not 1<=len(pieces)<=n:
                raise ValueError("tiling piece count")
            used=0
            for p in pieces:
                w.take()
                if type(p) is not int or p not in placements or p&used:
                    raise ValueError("invalid or overlapping placement")
                used|=p
            if used!=full:
                raise ValueError("tiling misses cells")
            return dict(valid=True,conclusion="tileable",work=w.used)
        if k!="obstruction" or set(cert)!={"schema","specification","kind","nodes"}:
            raise ValueError("obstruction certificate shape")
        nodes={}
        raw=cert["nodes"]
        if type(raw) is not list or not 1<=len(raw)<=MAX_NODES:
            raise ValueError("obstruction DAG bound")
        for v in raw:
            w.take()
            if type(v) is not dict:
                raise ValueError("DAG node")
            r=v.get("region")
            if type(r) is not int or not 0<r<=full or r in nodes:
                raise ValueError("unexpected region")
            nodes[r]=v
        seen=set()
        def check(r):
            if r in seen:
                return
            if r not in nodes:
                raise ValueError("missing child proof")
            node=nodes[r]; rule=node.get("lemma")
            allowed=_local(r,placements,w)
            if rule in ("signed_cut","coloring"):
                expected={"region","lemma","weights"}
                if rule=="coloring":
                    expected.add("modulus")
                if set(node)!=expected:
                    raise ValueError("lemma shape")
                weights=_weights(node["weights"],n,r,1024)
                w.take(n+sum(p.bit_count() for p in allowed))
                if rule=="signed_cut":
                    if _weight(r,weights)>=0 or any(_weight(p,weights)<0 for p in allowed):
                        raise ValueError("signed obstruction invalid")
                else:
                    p=node["modulus"]
                    if (type(p) is not int or p not in (2,3) or not _weight(r,weights)%p
                            or any(_weight(q,weights)%p for q in allowed)):
                        raise ValueError("coloring obstruction invalid")
            elif rule=="sealed":
                if set(node)!={"region","lemma","subregion"}:
                    raise ValueError("sealed lemma shape")
                child=node["subregion"]
                if (type(child) is not int or not 0<child<r or child&r!=child):
                    raise ValueError("sealed region must be a proper subregion")
                w.take(len(allowed))
                if any(q&child not in (0,q) for q in allowed):
                    raise ValueError("placement crosses sealed boundary")
                check(child)
            elif rule=="pivot":
                if set(node)!={"region","lemma","cell","children"}:
                    raise ValueError("pivot shape")
                i=node["cell"]; raw_children=node["children"]
                if (type(i) is not int or not 0<=i<n or not (r>>i)&1
                        or type(raw_children) is not list or len(raw_children)>len(allowed)):
                    raise ValueError("scoped pivot")
                need={p for p in allowed if (p>>i)&1};seen_pieces=set()
                for edge in raw_children:
                    w.take()
                    if type(edge) is not list or len(edge)!=2:
                        raise ValueError("branch shape")
                    p,child=edge
                    if (type(p) is not int or p not in need or p in seen_pieces
                            or type(child) is not int or child!=r^p or not child):
                        raise ValueError("invalid residual region")
                    seen_pieces.add(p)
                    check(child)
                if need!=seen_pieces:
                    raise ValueError("branch coverage missing")
            else:
                raise ValueError("unknown local lemma")
            seen.add(r)
        check(full)
        if len(seen)!=len(nodes):
            raise ValueError("unscoped extra lemma")
        return dict(valid=True,conclusion="untileable",work=w.used)
    except _Limit:
        return dict(valid=False,conclusion="open",reason="replay budget",work=w.used)
    except (KeyError,TypeError,ValueError):
        return dict(valid=False,conclusion="open",reason="invalid scoped evidence",work=w.used)

def reuse_tiling_obstruction(spec, source_spec, source_certificate, offset, budget=120000):
    """Transport an audited obstruction through a sealed geometric embedding."""
    target,tiles,mode,digest=_read(spec)
    source,old_tiles,old_mode,_=_read(source_spec)
    w=_Work(budget)
    if type(offset) is not list or len(offset)!=2 or any(type(v) is not int for v in offset):
        raise ValueError("integer translation required")
    if mode!=old_mode or tiles!=old_tiles:
        return dict(status="open",reason="movement or tile grammar changed")
    old=verify_tiling(source_spec,source_certificate,budget)
    if not old["valid"] or old["conclusion"]!="untileable":
        return dict(status="open",reason="verified source obstruction required")
    dx,dy=offset; target_i={p:i for i,p in enumerate(target)}
    index=[target_i.get((x+dx,y+dy)) for x,y in source]
    if any(i is None for i in index):
        return dict(status="open",reason="source board does not embed")

    def mask(value):
        w.take(len(source))
        return sum(1<<index[i] for i in _indices(value))

    try:
        img=mask((1<<len(source))-1)
        root=(1<<len(target))-1
        nodes=[]
        for v in source_certificate["nodes"]:
            node=dict(v,region=mask(v["region"]))
            if v["lemma"]=="pivot":
                node["cell"]=index[v["cell"]]
                node["children"]=[[mask(p),mask(r)] for p,r in v["children"]]
            elif v["lemma"]=="sealed":
                node["subregion"]=mask(v["subregion"])
            else:
                node["weights"]=[[index[i],q] for i,q in v["weights"]]
            nodes.append(node)
        if img!=root:
            nodes.append(dict(region=root,lemma="sealed",subregion=img))
        cert=dict(schema=SCHEMA,specification=digest,kind="obstruction",nodes=nodes)
        audit=verify_tiling(spec,cert,budget)
        if not audit["valid"]:
            return dict(status="open",reason="sealed embedding or replay not established",
                        audit=audit,transport_work=w.used)
        return dict(status="untileable",certificate=cert,audit=audit,
                    transported_lemmas=len(source_certificate["nodes"]),transport_work=w.used)
    except _Limit:
        return dict(status="open",reason="transport budget",transport_work=w.used)
