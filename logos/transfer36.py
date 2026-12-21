"""Certified graph-cycle coordinates for two-dimensional simplicial F2 homology."""
from itertools import combinations

from .morphe import key, wire

KIND = "simplicial_homology_f2"
SCHEME = "forest_chord_homology_f2_v1"
SCOPE = "F2 homology and queried F2 chains of the submitted finite simplicial complex of dimension at most two"


def _int(x,lo,hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("integer outside the certified fragment")
    return x


def _mask_indices(row,n):
    if type(row) is not list or len(row)>n:
        raise ValueError("index list")
    mask=0
    for j in row:
        bit=1<<_int(j,0,n-1)
        if mask&bit:
            raise ValueError("duplicate index")
        mask|=bit
    return mask


def _bits(a):
    while a:
        b=a&-a
        yield b.bit_length()-1
        a^=b


def _parse(d):
    if type(d) is not dict or set(d)!={"kind","vertices","edges","faces","queries"} or d["kind"]!=KIND:
        raise ValueError("finite two-dimensional simplicial scope")
    n=_int(d["vertices"],1,24)
    edges,faces,Q=d["edges"],d["faces"],d["queries"]
    if type(edges) is not list or len(edges)>64 or type(faces) is not list or len(faces)>128:
        raise ValueError("edge/face dimension bound")
    if type(Q) is not list or len(Q)>16:
        raise ValueError("query bound")
    def simplex(obj,k):
        if type(obj) is not list or len(obj)!=k:
            raise ValueError("simplex width")
        t=tuple(sorted(_int(x,0,n-1) for x in obj))
        if len(set(t))!=k:
            raise ValueError("repeated vertex in simplex")
        return t
    E=[simplex(e,2) for e in edges]
    T=[simplex(t,3) for t in faces]
    if len(set(E))!=len(E) or len(set(T))!=len(T):
        raise ValueError("duplicate simplex")
    index={e:i for i,e in enumerate(E)}
    try:
        B=[sum(1<<index[e] for e in combinations(t,2)) for t in T]
    except KeyError:
        raise ValueError("face edge omitted") from None
    return n,E,B,[_mask_indices(q,len(E)) for q in Q]


def _boundary(mask,E):
    out=0
    for j in _bits(mask):
        u,v=E[j]
        out^=(1<<u)|(1<<v)
    return out


def _sum(vectors,coordinates):
    out=0
    for i in _bits(coordinates):
        out^=vectors[i]
    return out


def _project(x,chords):
    return sum(1<<j for j,e in enumerate(chords) if x>>e&1)


def _embed(x,chords):
    return sum(1<<chords[j] for j in _bits(x))


class _Forest:
    def __init__(self,n):
        self.p=list(range(n))
        self.components=n

    def root(self,u):
        while self.p[u]!=u:
            u=self.p[u]
        return u

    def merge(self,u,v):
        a,b=self.root(u),self.root(v)
        if a==b:
            return False
        self.p[b]=a
        self.components-=1
        return True


class _Basis:
    """Build coordinates by incremental triangular elimination over F2."""
    def __init__(self):
        self.pivots={}
        self.length=0

    def reduce(self,x):
        c=0
        while x:
            j=x.bit_length()-1
            if j not in self.pivots:
                break
            y,d=self.pivots[j]
            x^=y
            c^=d
        return x,c

    def add(self,x):
        y,c=self.reduce(x)
        if not y:
            return False
        self.pivots[y.bit_length()-1]=y,c^(1<<self.length)
        self.length+=1
        return True

    def coordinates(self,x):
        y,c=self.reduce(x)
        if y:
            raise AssertionError("coordinate basis did not span")
        return c


def _forest_cycles(n,E):
    U=_Forest(n)
    F=[]
    chords=[]
    adj=[[] for _ in range(n)]
    for j,(u,v) in enumerate(E):
        if U.merge(u,v):
            F.append(j)
            adj[u].append((v,j))
            adj[v].append((u,j))
        else:
            chords.append(j)
    Z=[]
    for j in chords:
        u,v=E[j]
        masks={u:0}
        queue=[u]
        for x in queue:
            if x==v:
                break
            for y,e in adj[x]:
                if y not in masks:
                    masks[y]=masks[x]^(1<<e)
                    queue.append(y)
        Z.append(masks[v]^(1<<j))
    return U.components,F,chords,Z


def verify(d,cert):
    """Replay via the forest theorem and binary dual equations, not elimination."""
    try:
        n,E,B,Q=_parse(d)
        fields={"scheme","scope_key","forest","cycles","image_faces","homology_chords","dual",
                "face_coordinates","betti","euler","query_results"}
        if (type(cert) is not dict or set(cert)!=fields or cert["scheme"]!=SCHEME or cert["scope_key"]!=key(d)):
            return "rejected"
        F=_mask_indices(cert["forest"],len(E))
        U=_Forest(n)
        if any(not U.merge(*E[j]) for j in _bits(F)) or any(U.root(u)!=U.root(v) for u,v in E):
            return "rejected"
        C=[j for j in range(len(E)) if not F>>j&1]
        c=len(C)
        Z=cert["cycles"]
        if type(Z) is not list or len(Z)!=c:
            return "rejected"
        for j,z in enumerate(Z):
            if _boundary(_int(z,0,(1<<len(E))-1),E) or _project(z,C)!=(1<<j):
                return "rejected"
        H=cert["image_faces"]
        J=cert["homology_chords"]
        _mask_indices(H,len(B))
        _mask_indices(J,c)
        if len(H)+len(J)!=c:
            return "rejected"
        D=[_project(b,C) for b in B]
        columns=[D[i] for i in H]+[1<<j for j in J]
        dual=cert["dual"]
        if type(dual) is not list or len(dual)!=c:
            return "rejected"
        for i,y in enumerate(dual):
            _int(y,0,(1<<c)-1)
            if any(((y&v).bit_count()&1)!=(i==j) for j,v in enumerate(columns)):
                return "rejected"
        X=cert["face_coordinates"]
        if type(X) is not list or len(X)!=len(B):
            return "rejected"
        for x,b in zip(X,D,strict=True):
            if _sum(columns[:len(H)],_int(x,0,(1<<len(H))-1))!=b:
                return "rejected"
        betti=[U.components,c-len(H),len(B)-len(H)]
        if wire(cert["betti"])!=wire(betti) or type(cert["euler"]) is not int:
            return "rejected"
        if cert["euler"]!=n-len(E)+len(B) or cert["euler"]!=betti[0]-betti[1]+betti[2]:
            return "rejected"
        answers=cert["query_results"]
        if type(answers) is not list or len(answers)!=len(Q):
            return "rejected"
        for x,a in zip(Q,answers,strict=True):
            boundary=_boundary(x,E)
            if type(a) is not dict:
                return "rejected"
            if boundary:
                if wire(a)!=wire(dict(status="not_cycle",odd_vertices=list(_bits(boundary)))):
                    return "rejected"
            elif set(a)=={"status","faces"} and a["status"]=="bounds":
                if _sum(B,_mask_indices(a["faces"],len(B)))!=x:
                    return "rejected"
            elif set(a)=={"status","cocycle"} and a["status"]=="nontrivial":
                y=_int(a["cocycle"],0,(1<<len(E))-1)
                if not (x&y).bit_count()&1 or any((b&y).bit_count()&1 for b in B):
                    return "rejected"
            else:
                return "rejected"
        return "proved"
    except (ValueError,TypeError,KeyError,IndexError,RecursionError):
        return "rejected"


def solve(d,budget=100_000):
    n,E,B,Q=_parse(d)
    _int(budget,1,300_000)
    # Deterministic logical-size estimate for the bounded exact compilation.
    work=(len(E)+1)*(len(E)+len(B)+len(Q)+1)
    if budget<work:
        return dict(status="open",scope=SCOPE,work=0,required_work=work,
                    obligations=["build and replay the exact forest and quotient bases"])
    components,F,C,Z=_forest_cycles(n,E)
    c=len(C)
    D=[_project(b,C) for b in B]
    L=_Basis()
    H=[j for j,x in enumerate(D) if L.add(x)]
    reduced=[L.coordinates(x) for x in D]
    J=[j for j in range(c) if L.add(1<<j)]
    coordinate_columns=[L.coordinates(1<<j) for j in range(c)]
    dual=[sum(1<<j for j,x in enumerate(coordinate_columns) if x>>i&1) for i in range(c)]
    answers=[]
    for x in Q:
        odd=_boundary(x,E)
        if odd:
            answers.append(dict(status="not_cycle",odd_vertices=list(_bits(odd))))
            continue
        a=L.coordinates(_project(x,C))
        tail=a>>len(H)
        if not tail:
            answers.append(dict(status="bounds",faces=[H[j] for j in _bits(a)]))
            continue
        j=next(_bits(tail))+len(H)
        answers.append(dict(status="nontrivial",cocycle=_embed(dual[j],C)))
    betti=[components,c-len(H),len(B)-len(H)]
    cert=dict(scheme=SCHEME,scope_key=key(d),forest=F,cycles=Z,image_faces=H,
              homology_chords=J,dual=dual,face_coordinates=reduced,betti=betti,
              euler=n-len(E)+len(B),query_results=answers)
    if verify(d,cert)!="proved":
        raise AssertionError("forest homology certificate failed independent replay")
    return dict(status="proved",scope=SCOPE,certificate=cert,work=work,betti=betti,euler=cert["euler"])
