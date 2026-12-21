"""Certified separator composition for counting and constructing spanning cycles.

For a fixed graph with two nonempty interiors and a small shared separator,
a spanning cycle induces local spanning linear forests. A local interface
records boundary degrees AND which ports are joined by paths. Replay rebuilds
all interfaces by exhaustive Gray-code enumeration, independently of the
pruned discovery search, and checks every compatible composition.
"""
from collections import defaultdict
from itertools import combinations

from .morphe import key

SCHEMA = "separator_spanning_cycles_v1"
MAX_VERTICES = 18
MAX_BOUNDARY = 6
MAX_SIDE_EDGES = 18
MAX_PROFILES = 4096
MAX_BUDGET = 4000000


class _Limit(Exception):
    pass


class _Work:
    def __init__(self, budget):
        if type(budget) is not int or not 0 <= budget <= MAX_BUDGET:
            raise ValueError("cycle work budget must be 0..4000000")
        self.n, self.used = budget, 0

    def take(self, amount=1):
        if self.used+amount>self.n:
            raise _Limit
        self.used+=amount


def _integer(i, lo, hi):
    return type(i) is int and lo<=i<=hi


def _read(spec):
    if type(spec) is not dict or set(spec)!={"vertices","edges","separator","left"}:
        raise ValueError("graph requires vertices, edges, separator and left interior")
    n=spec["vertices"]
    if not _integer(n,3,MAX_VERTICES):
        raise ValueError("vertex bound")
    S,L,E=(spec[k] for k in ("separator","left","edges"))
    if (type(S) is not list or not 1<=len(S)<=MAX_BOUNDARY or
            type(L) is not list or not 1<=len(L)<n or
            any(not _integer(i,0,n-1) for i in S+L) or len(set(S+L))!=len(S+L)):
        raise ValueError("disjoint valid separator and left interior required")
    R=set(range(n))-set(S+L)
    if not R:
        raise ValueError("both interiors must be nonempty")
    if type(E) is not list or len(E)>2*MAX_SIDE_EDGES:
        raise ValueError("edge count")
    edges=set()
    for p in E:
        if (type(p) is not list or len(p)!=2 or not all(_integer(i,0,n-1) for i in p)
                or p[0]==p[1]):
            raise ValueError("finite simple undirected graph required")
        e=tuple(sorted(p))
        if e in edges:
            raise ValueError("repeated edge")
        edges.add(e)
    L=set(L);S=tuple(sorted(S))
    left=[];right=[]
    for a,b in sorted(edges):
        if (a in L and b in R) or (b in L and a in R):
            raise ValueError("edge crosses the two interiors")
        (right if a in R or b in R else left).append((a,b))
    if max(len(left),len(right))>MAX_SIDE_EDGES:
        raise ValueError("edge bound for each side")
    return n,tuple(sorted(edges)),S,tuple(sorted(L)),tuple(sorted(R)),left,right,key(spec)


def _bits(mask):
    while mask:
        q=mask & -mask
        yield q.bit_length()-1
        mask^=q


def _store(table, interface, mask):
    if interface in table:
        table[interface][0]+=1
    else:
        if len(table)>=MAX_PROFILES:
            raise _Limit
        table[interface]=[1,mask]


def _discovery_profiles(n,S,I,edges,w):
    """Pruned incremental forest search and endpoint tracing."""
    D=[0]*n
    adj=[set() for _ in range(n)]
    remaining=[[0]*n for _ in range(len(edges)+1)]
    for j in range(len(edges)-1,-1,-1):
        remaining[j]=remaining[j+1].copy()
        a,b=edges[j]
        remaining[j][a]+=1
        remaining[j][b]+=1
    loc={v:i for i,v in enumerate(S)}
    out={}

    def connect(a,b):
        prev=-1
        x=a
        # The precondition is a forest with degree <=2 and a free endpoint.
        while True:
            w.take()
            if x==b:
                return True
            choices=adj[x]-{prev}
            if not choices:
                return False
            prev,x=x,next(iter(choices))

    def visit(j,mask):
        w.take()
        if any(D[v]+remaining[j][v]<2 for v in I):
            return
        if j==len(edges):
            matching=[]
            for i,a in enumerate(S):
                if D[a]!=1:
                    continue
                prev=-1;x=a
                while True:
                    w.take()
                    choices=adj[x]-{prev}
                    if not choices:
                        break
                    prev,x=x,next(iter(choices))
                b=loc[x]
                if i<b:
                    matching.append((i,b))
            _store(out,(tuple(D[x] for x in S),tuple(matching)),mask)
            return
        a,b=edges[j]
        if D[a]<2 and D[b]<2 and not connect(a,b):
            adj[a].add(b);adj[b].add(a)
            D[a]+=1;D[b]+=1
            visit(j+1,mask|(1<<j))
            D[a]-=1;D[b]-=1
            adj[a].remove(b);adj[b].remove(a)
        visit(j+1,mask)
    visit(0,0)
    return out


def _component_profile(n,S,I,edges,mask,D=None):
    """Classification by connected components, independent of endpoint search."""
    adj=[[] for _ in range(n)]
    for j in _bits(mask):
        a,b=edges[j];adj[a].append(b);adj[b].append(a)
    degrees=[len(a) for a in adj] if D is None else D
    if any(len(t)>2 for t in adj) or any(degrees[v]!=2 for v in I):
        return None
    loc={v:i for i,v in enumerate(S)}
    seen=set();pairs=[]
    for a,row in enumerate(adj):
        if a in seen or not row:
            continue
        todo=[a];seen.add(a);leaves=[]
        for x in todo:
            if degrees[x]==1:
                leaves.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y);todo.append(y)
        # A connected degree-at-most-two component lacking two endpoints
        # is a cycle, not an open path that can be composed.
        if len(leaves)!=2 or any(x not in loc for x in leaves):
            return None
        pairs.append(tuple(sorted(loc[x] for x in leaves)))
    return tuple(degrees[i] for i in S),tuple(sorted(pairs))


def _gray_profiles(n,S,I,edges,w):
    """Full bounded local edge-subset enumeration (no search pruning)."""
    cur=0;D=[0]*n;out={}
    for j in range(1<<len(edges)):
        w.take()
        mask=j^(j>>1)
        if j:
            bit=cur^mask
            a,b=edges[bit.bit_length()-1]
            change=1 if mask&bit else -1
            D[a]+=change;D[b]+=change
        cur=mask
        if any(D[v]!=2 for v in I) or any(D[v]>2 for v in S):
            continue
        w.take(mask.bit_count())
        p=_component_profile(n,S,I,edges,mask,D)
        if p is not None:
            _store(out,p,mask)
    return out


def _as_rows(table):
    return [dict(degrees=list(d), pairs=[list(q) for q in pairs], count=c, mask=m)
            for (d,pairs),(c,m) in sorted(table.items())]


def _rows(rows,n,S,I,edges,w):
    if type(rows) is not list or len(rows)>MAX_PROFILES:
        raise ValueError("profile table bound")
    out={}
    for v in rows:
        w.take()
        if type(v) is not dict or set(v)!={"degrees","pairs","count","mask"}:
            raise ValueError("profile format")
        d,p,c,m=(v[k] for k in ("degrees","pairs","count","mask"))
        if (type(d) is not list or len(d)!=len(S) or not all(_integer(i,0,2) for i in d)
                or type(p) is not list or len(p)>len(S)//2
                or not _integer(c,1,1<<len(edges)) or not _integer(m,0,(1<<len(edges))-1)):
            raise ValueError("invalid local interface")
        pairs=[]
        for q in p:
            if (type(q) is not list or len(q)!=2 or
                    not all(_integer(i,0,len(S)-1) for i in q) or q[0]>=q[1]):
                raise ValueError("invalid port pair")
            pairs.append(tuple(q))
        k=tuple(d),tuple(pairs)
        w.take(m.bit_count())
        if k in out or _component_profile(n,S,I,edges,m)!=k:
            raise ValueError("bad representative or duplicate profile")
        out[k]=[c,m]
    return out


def _complement(d):
    return tuple(2-q for q in d)


def _merge_search(S,A,B,left,right,w):
    bydegree=defaultdict(list)
    for (d,p),row in right.items():
        bydegree[d].append((p,row))
    total=0;cycle=None;obstruction=None;compatible_degrees=0;split=0
    for (d,p),(mult,a) in sorted(left.items()):
        for q,(num,b) in bydegree[_complement(d)]:
            w.take(1+len(p)+len(q))
            compatible_degrees+=1
            ports={i for i,a_ in enumerate(d) if a_==1}
            parent={i:i for i in ports}
            def root(i):
                while parent[i]!=i:
                    i=parent[i]
                return i
            for i,j in p+q:
                parent[root(i)]=root(j)
            groups={root(i) for i in ports}
            if len(groups)!=1:
                split+=1
                if obstruction is None:
                    obstruction=dict(boundary_degrees=list(d),
                        left_pairs=[list(x) for x in p],right_pairs=[list(x) for x in q],
                        premature_components=sorted(sorted(S[i] for i in ports if root(i)==r)
                                                    for r in groups))
                continue
            total+=mult*num
            if cycle is None:
                cycle=[list(A[j]) for j in _bits(a)]+[list(B[j]) for j in _bits(b)]
    return total,cycle,dict(degree_conflicts=len(left)*len(right)-compatible_degrees,
                            connectivity_conflicts=split,example=obstruction)


def _merge_replay(left,right,w):
    bydegree=defaultdict(list)
    for (d,p),(c,_) in right.items():
        bydegree[d].append((p,c))
    count=0
    for (a,p),(c,_) in left.items():
        for q,d in bydegree[_complement(a)]:
            w.take(1+len(p)+len(q))
            graph=defaultdict(list)
            for u,v in p+q:
                graph[u].append(v);graph[v].append(u)
            if not graph:
                continue
            todo=[min(graph)]; seen=set(todo)
            for x in todo:
                for y in graph[x]:
                    if y not in seen:
                        seen.add(y);todo.append(y)
            if len(seen)==len(graph):
                count+=c*d
    return count


def _valid_cycle(n,edges,cycle):
    if type(cycle) is not list or len(cycle)!=n:
        return False
    G=[set() for _ in range(n)];allowed=set(edges)
    used=set()
    for e in cycle:
        if type(e) is not list or len(e)!=2 or not all(_integer(i,0,n-1) for i in e):
            return False
        a,b=sorted(e)
        if (a,b) not in allowed or (a,b) in used:
            return False
        used.add((a,b)); G[a].add(b);G[b].add(a)
    if any(len(v)!=2 for v in G):
        return False
    todo=[0];seen={0}
    for a in todo:
        for b in G[a]:
            if b not in seen:
                seen.add(b);todo.append(b)
    return len(seen)==n


def discover_separator_cycles(spec,budget=1000000):
    """Propose exact count, construct a cycle if one exists, and replay."""
    n,E,S,L,R,A,B,digest=_read(spec); work=_Work(budget)
    try:
        left=_discovery_profiles(n,S,L,A,work)
        right=_discovery_profiles(n,S,R,B,work)
        count,cycle,obstruction=_merge_search(S,A,B,left,right,work)
        cert=dict(schema=SCHEMA,specification=digest,
                  left_profiles=_as_rows(left),right_profiles=_as_rows(right),
                  count=count,cycle=cycle)
        audit=verify_separator_cycles(spec,cert,budget-work.used)
        if audit["valid"]:
            return dict(status="proved",count=count,construction=cycle,
                        certificate=cert,audit=audit,obstructions=obstruction,
                        search_work=work.used,work=work.used+audit["work"])
        return dict(status="open",reason=audit["reason"],search_work=work.used,
                    work=work.used+audit["work"])
    except _Limit:
        return dict(status="open",reason="search or profile bound",search_work=work.used,work=work.used)


def verify_separator_cycles(spec,cert,budget=1000000):
    """Replay the exact combinatorial composition, not search statistics."""
    n,E,S,L,R,A,B,digest=_read(spec);w=_Work(budget)
    try:
        if (type(cert) is not dict or set(cert)!={"schema","specification","left_profiles",
                "right_profiles","count","cycle"} or cert["schema"]!=SCHEMA
                or cert["specification"]!=digest or not _integer(cert["count"],0,1<<len(E))):
            raise ValueError("certificate scope")
        lt=_rows(cert["left_profiles"],n,S,L,A,w)
        rt=_rows(cert["right_profiles"],n,S,R,B,w)
        for submitted,I,edges in ((lt,L,A),(rt,R,B)):
            actual=_gray_profiles(n,S,I,edges,w)
            if {t:r[0] for t,r in submitted.items()}!={t:r[0] for t,r in actual.items()}:
                raise ValueError("incomplete or inaccurate local counts")
        count=_merge_replay(lt,rt,w)
        if count!=cert["count"]:
            raise ValueError("composition count")
        cy=cert["cycle"]
        if (count and not _valid_cycle(n,E,cy)) or (not count and cy is not None):
            raise ValueError("global witness")
        return dict(valid=True,status="proved",count=count,left_profiles=len(lt),
                    right_profiles=len(rt),work=w.used)
    except _Limit:
        return dict(valid=False,status="open",reason="replay or profile bound",work=w.used)
    except (TypeError,ValueError,KeyError):
        return dict(valid=False,status="open",reason="invalid scoped certificate",work=w.used)


def repair_separator_cycles(spec,budget=1000000,max_trials=12):
    """Abduce a one-edge repair, only after exact proof of original failure.

    The logical budget is per discovery/replay. An unsuccessful bounded
    repair search is not a universal impossibility claim.
    """
    n,E,S,L,R,_,_,_=_read(spec)
    if not _integer(max_trials,1,32):
        raise ValueError("trial count must be 1..32")
    original=discover_separator_cycles(spec,budget)
    if original["status"]!="proved":
        return dict(status="open",reason="base count not established")
    if original["count"]:
        return dict(status="open",reason="already has a spanning cycle")
    deg=[0]*n;edges=set(E)
    for a,b in E:
        deg[a]+=1;deg[b]+=1
    options=[(a,b) for a,b in combinations(range(n),2) if (a,b) not in edges
             and not ((a in L and b in R) or (a in R and b in L))]
    options.sort(key=lambda e:(deg[e[0]]+deg[e[1]],e))
    for trial,e in enumerate(options[:max_trials],1):
        modified=spec|{"edges":[list(x) for x in E]+[list(e)]}
        try:
            new=discover_separator_cycles(modified,budget)
        except ValueError:
            continue
        if new["status"]=="proved" and new["count"]:
            evidence=dict(added=list(e),base=original["certificate"],repair=new["certificate"])
            if verify_separator_repair(spec,evidence,budget)["valid"]:
                return dict(status="proved",minimum_added_edges=1,evidence=evidence,
                            trials=trial,obstruction=original["obstructions"])
    return dict(status="open",reason="no validated repair in tested bounded options",
                trials=min(max_trials,len(options)))


def verify_separator_repair(spec,evidence,budget=1000000):
    n,E,*_=_read(spec)
    if type(evidence) is not dict or set(evidence)!={"added","base","repair"}:
        return dict(valid=False,status="open")
    edge=evidence["added"]
    if (type(edge) is not list or len(edge)!=2 or not all(_integer(i,0,n-1) for i in edge)
            or edge[0]>=edge[1] or tuple(edge) in E):
        return dict(valid=False,status="open")
    base=verify_separator_cycles(spec,evidence["base"],budget)
    if not base["valid"] or base["count"]:
        return dict(valid=False,status="open")
    try:
        modified=spec|{"edges":[list(x) for x in E]+[edge]}
        repair=verify_separator_cycles(modified,evidence["repair"],budget)
        if not repair["valid"] or not repair["count"]:
            return dict(valid=False,status="open")
        if tuple(edge) not in {tuple(sorted(p)) for p in evidence["repair"]["cycle"]}:
            return dict(valid=False,status="open")
    except (ValueError,TypeError,KeyError):
        return dict(valid=False,status="open")
    return dict(valid=True,status="proved",minimum_added_edges=1,
                added=edge,repaired_count=repair["count"])


def solve(spec,budget=1000000):
    """Research registry entry point with one combined search/replay work cap."""
    return discover_separator_cycles(spec,budget)


def verify(spec,cert):
    """Research registry replay: proved exact count, or open."""
    audit = verify_separator_cycles(spec,cert)
    return "proved" if audit["valid"] else "open"


INFERRED_SCHEMA = "inferred_cycle_separator_v1"


def _plain_graph(graph):
    if type(graph) is not dict or set(graph)!={"vertices","edges"}:
        raise ValueError("graph-only discovery requires vertices and edges")
    n,E=graph["vertices"],graph["edges"]
    if not _integer(n,3,MAX_VERTICES) or type(E) is not list or len(E)>n*(n-1)//2:
        raise ValueError("finite graph bound")
    out=set()
    for e in E:
        if (type(e) is not list or len(e)!=2 or
                not all(_integer(i,0,n-1) for i in e) or e[0]==e[1]):
            raise ValueError("invalid simple graph edge")
        p=tuple(sorted(e))
        if p in out:
            raise ValueError("repeated graph edge")
        out.add(p)
    return n,tuple(sorted(out))


def _split_components(n,E,adj,S,work):
    """Choose a two-side packing of the connected components outside S."""
    hidden=set(S); unseen=set(range(n))-hidden; comps=[]; owner={}
    while unseen:
        q=min(unseen);todo=[q];unseen.remove(q)
        for u in todo:
            work.take(1+len(adj[u]))
            for v in adj[u]:
                if v in unseen:
                    unseen.remove(v);todo.append(v)
        idx=len(comps)
        comps.append(todo)
        owner.update((u,idx) for u in todo)
    if len(comps)<2:
        return None
    separator_edges=0;weights=[0]*len(comps)
    work.take(len(E))
    for a,b in E:
        if a in hidden and b in hidden:
            separator_edges+=1
        else:
            region=owner[b] if a in hidden else owner[a]
            weights[region]+=1
    if separator_edges>MAX_SIDE_EDGES:
        return None
    # For a side's capacity and balance, only its edge weight and number
    # of interior vertices matter. Keep one exact component witness per state.
    dp={(0,0):0}
    for j,comp in enumerate(comps):
        for (size,edge_count),mask in list(dp.items()):
            work.take()
            w=edge_count+weights[j]
            if w+separator_edges<=MAX_SIDE_EDGES:
                dp.setdefault((size+len(comp),w),mask|(1<<j))
    usable=[((size,w),m) for (size,w),m in dp.items()
            if 0<size<n-len(S) and len(E)-separator_edges-w<=MAX_SIDE_EDGES]
    if not usable:
        return None
    (_,weight),left_mask=min(usable,key=lambda pair:(
        (1<<(pair[0][1]+separator_edges))+(1<<(len(E)-separator_edges-pair[0][1])),
        abs(2*pair[0][0]-(n-len(S))),pair[1]))
    return sorted(u for j in _bits(left_mask) for u in comps[j])


def infer_separator_cycles(graph,budget=1000000,max_probes=512,max_separator=6):
    """Propose and check a bounded interface starting from a graph alone.

    The probe cap counts proposed separator subsets. A work cap separately
    covers component-packing DP and the existing exact cycle solver. Probe
    exhaustion proves nothing about graph connectivity or spanning cycles.
    """
    n,E=_plain_graph(graph); work=_Work(budget)
    if not _integer(max_probes,1,4096) or not _integer(max_separator,1,MAX_BOUNDARY):
        raise ValueError("separator proposal bounds")
    if len(E)>2*MAX_SIDE_EDGES:
        return dict(status="open",reason="no admissible edge packing within side capacities",
                    probes=0,work=0)
    adjacency=[set() for _ in range(n)]
    for a,b in E:
        adjacency[a].add(b);adjacency[b].add(a)
    order=sorted(range(n),key=lambda v:(-len(adjacency[v]),v))
    probes=0
    try:
        for width in range(1,min(max_separator,n-2)+1):
            for raw in combinations(order,width):
                if probes>=max_probes:
                    return dict(status="open",reason="separator probe cap",probes=probes,work=work.used)
                probes+=1;work.take()
                S=sorted(raw)
                left=_split_components(n,E,adjacency,S,work)
                if left is None:
                    continue
                proposal={"vertices":n,"edges":[list(e) for e in E],"separator":S,"left":left}
                result=discover_separator_cycles(proposal,budget-work.used)
                total=work.used+result["work"]
                if result["status"]!="proved":
                    return dict(status="open",reason=result["reason"],probes=probes,work=total)
                cert=dict(schema=INFERRED_SCHEMA, graph=key(graph), specification=proposal,
                          cycle_proof=result["certificate"])
                return dict(status="proved",count=result["count"],
                            construction=result["construction"],certificate=cert,
                            proposed_separator=S,left_interior=left,probes=probes,
                            separator_work=work.used,work=total)
    except _Limit:
        return dict(status="open",reason="separator work cap",probes=probes,work=work.used)
    return dict(status="open",reason="no admissible separator in the allowed proposals",
                probes=probes,work=work.used)


def verify_inferred_separator(graph,certificate,budget=1000000):
    """Check graph preservation before replaying the full composition."""
    n,E=_plain_graph(graph)
    try:
        if (type(certificate) is not dict or set(certificate)!={"schema","graph","specification","cycle_proof"}
                or certificate["schema"]!=INFERRED_SCHEMA or certificate["graph"]!=key(graph)):
            raise ValueError("inferred separator certificate scope")
        proposal=certificate["specification"]
        if type(proposal) is not dict or _plain_graph({k:proposal[k] for k in ("vertices","edges")})!=(n,E):
            raise ValueError("separator proposal changes the graph")
        return verify_separator_cycles(proposal,certificate["cycle_proof"],budget)
    except (TypeError,ValueError,KeyError):
        return dict(valid=False,status="open",reason="invalid inferred separator evidence",work=0)
