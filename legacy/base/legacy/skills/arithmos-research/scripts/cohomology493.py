"""Cohomology rings, harmonic representatives and projective Hodge numbers.

Finite simplicial cochains are calculated over Q with the ordered
Alexander-Whitney cup product. Projective hypersurface Hodge numbers use
Griffiths residues and weak Lefschetz AFTER replaying all smoothness charts.
No inference of algebraic cycles from Hodge numbers is made.
"""
from fractions import Fraction as Q
from itertools import combinations
from math import comb
import logos as L
import proofsearch as S
import geometry492 as G
import abstraction49 as A
import infinite492 as I


def need(ok,msg):
    if not ok:raise ValueError(msg)


def dot(x,y,b):
    need(len(x)==len(y),'dot product dimension');b.charge(len(x))
    return b.coefficient(sum((a*c for a,c in zip(x,y)),Q(0)))


def enc(v):return [str(x) for x in v]


def simplex_data(t,b):
    S.keys(t,('kind','facets','products'))
    need(type(t['products']) is bool,'products must be boolean')
    rows=t['facets'];need(isinstance(rows,list) and 1<=len(rows)<=128,'facet cap')
    simplices=set()
    for row in rows:
        need(isinstance(row,list) and 1<=len(row)<=7,'facet dimension cap')
        f=tuple(sorted(I.integer(x,0,63) for x in row));need(len(f)==len(set(f)),'repeated vertex')
        for k in range(1,len(f)+1):
            for s in combinations(f,k):
                b.charge();simplices.add(s)
                need(len(simplices)<=192,'total simplex cap')
    d=max(map(len,simplices))-1
    levels=[sorted(s for s in simplices if len(s)==k+1) for k in range(d+1)]
    indices=[{s:i for i,s in enumerate(xs)} for xs in levels]
    # delta[k]: C^k -> C^(k+1). Include the empty terminal map.
    delta=[]
    for k in range(d+1):
        rows=[]
        if k<d:
            for simplex in levels[k+1]:
                b.charge(len(levels[k]));v=[Q(0)]*len(levels[k])
                for j in range(k+2):v[indices[k][simplex[:j]+simplex[j+1:]]]=Q((-1)**j)
                rows.append(v)
        delta.append(rows)
    for k in range(1,d+1):
        for row in delta[k]:
            for col in zip(*delta[k-1]):need(dot(row,col,b)==0,'coboundary square nonzero')
    return d,levels,indices,delta


def solve_square(M,rhs,b):
    n=len(M);need(len(rhs)==n and all(len(row)==n for row in M),'square system required')
    if not n:return []
    rr,piv=A.rref([list(row)+[v] for row,v in zip(M,rhs)],n+1,b)
    need(piv==list(range(n)),'singular coordinate matrix')
    return [row[-1] for row in rr]


def simplicial_value(t,b):
    d,levels,indices,delta=simplex_data(t,b)
    harmonics=[];ranks=[]
    for k,xs in enumerate(levels):
        # ker(delta_k) intersect orthogonal complement of im(delta_(k-1)).
        prev=list(zip(*delta[k-1])) if k else []
        h=A.nullspace(delta[k]+[list(v) for v in prev],len(xs),b)
        rk=len(A.rref(delta[k],len(xs),b)[0]);ranks.append(rk)
        need(len(h)==len(xs)-rk-(ranks[k-1] if k else 0),'Hodge rank identity failed')
        harmonics.append(h)
    grams=[[[dot(v,w,b) for w in hs] for v in hs] for hs in harmonics] if t['products'] else []
    products=[]
    if t['products']:
        for p,hs in enumerate(harmonics):
            for q,ks in enumerate(harmonics):
                if p+q>d:continue
                k=p+q
                for i,u in enumerate(hs):
                    for j,v in enumerate(ks):
                        b.charge(len(levels[k]))
                        cup=[b.coefficient(u[indices[p][s[:p+1]]]*v[indices[q][s[p:]]]) for s in levels[k]]
                        need(all(dot(row,cup,b)==0 for row in delta[k]),'cup product is not a cocycle')
                        coords=solve_square(grams[k],[dot(w,cup,b) for w in harmonics[k]],b)
                        products.append([p,i,q,j,enc(coords)])
                        need(len(products)<=4096,'cup table cap')
    return dict(simplices=[[list(s) for s in xs] for xs in levels],coboundary_ranks=ranks,
                betti=[len(h) for h in harmonics],harmonic_basis=[[enc(v) for v in hs] for hs in harmonics],
                cup_products=products,euler=sum((-1)**i*len(h) for i,h in enumerate(harmonics)))


def homogeneous(t,b,extra=()):
    r,gs=G.parse_ideal(t,b,extra);need(r.n>=3 and len(gs)==1 and gs[0],'nonzero hypersurface in projective dimension >=2 required')
    degree=sum(next(iter(gs[0])));need(1<=degree<=16,'hypersurface degree cap')
    return r,gs,degree


def hodge_counts(n,d,b):
    # Smooth hypersurface X^n in P^(n+1); partials form a regular sequence
    # of degree d-1 for d>=2. For d=1, Jacobian ring is zero.
    r=n+2
    poly=[1] if d>1 else []
    if d>1:
        for _ in range(r):
            out=[0]*(len(poly)+d-2)
            for j,x in enumerate(poly):
                for k in range(d-1):b.charge();out[j+k]+=x
            poly=out
    h=[[int(p==q) for q in range(n+1)] for p in range(n+1)]
    prim=[]
    for q in range(n+1):
        k=(q+1)*d-r;v=poly[k] if 0<=k<len(poly) else 0
        h[n-q][q]+=v;prim.append(v)
    need(all(h[p][q]==h[q][p]==h[n-p][n-q] for p in range(n+1) for q in range(n+1)),'Hodge symmetry failed')
    betti=[sum(h[p][k-p] for p in range(n+1) if 0<=k-p<=n) for k in range(2*n+1)]
    return dict(dimension=n,degree=d,jacobian_hilbert=poly,primitive_middle=prim,hodge=h,betti=betti,euler=sum((-1)**i*v for i,v in enumerate(betti)))


def hodge_search(t,b):
    r,gs,d=homogeneous(t,b);chart=dict(t,kind='projective_smooth_ci')
    claim,e=G.smooth_search(chart,b)
    if claim!='proved':return 'unknown',None
    return 'proved',dict(smoothness=e,counts=hodge_counts(r.n-2,d,b))


def hodge_verify(t,e,claim,b):
    need(claim=='proved','wrong Hodge claim');S.keys(e,('smoothness','counts'));r,gs,d=homogeneous(t,b)
    G.smooth_verify(dict(t,kind='projective_smooth_ci'),e['smoothness'],claim,b)
    need(e['counts']==hodge_counts(r.n-2,d,b),'Hodge counts mismatch')


def line_h0(r,k):return comb(k+r,r) if k>=0 else 0


def sheaf_value(t,b):
    r,gs,d=homogeneous(t,b,('twists',));r=r.n-1
    ks=t['twists'];need(isinstance(ks,list) and 1<=len(ks)<=128,'twist count cap')
    out=[]
    for k in ks:
        k=I.integer(k,-4096,4096);b.charge(r+1)
        # 0 -> O_P(k-d) -> O_P(k) -> O_X(k) -> 0.
        # Top cohomology multiplication is surjective by Serre duality
        # and injectivity on polynomials. Works for nonzero F even singular.
        h=[0]*r;h[0]=line_h0(r,k)-line_h0(r,k-d)
        h[-1]=line_h0(r,d-k-r-1)-line_h0(r,-k-r-1)
        need(all(v>=0 for v in h),'negative cohomology dimension')
        out.append(dict(twist=k,dimensions=h,euler=sum((-1)**i*v for i,v in enumerate(h))))
    return dict(projective_dimension=r-1,degree=d,cohomology=out)


def scheme_data(t,b):
    r,gs=G.parse_ideal(t,b,('targets',));need(r.n>=2,'projective coordinates required')
    raw=t['targets'];need(isinstance(raw,list) and 1<=len(raw)<=8,'target count cap')
    fs=[r.parse(f) for f in raw];need(all(len({sum(e) for e in f})<=1 for f in fs),'homogeneous targets required')
    return r,gs,fs


def scheme_search(t,b):
    r,gs,fs=scheme_data(t,b);out=[]
    for i in range(r.n):
        chart=gs+[r.add(r.var(i),r.const(-1))];row=[]
        for f in fs:
            rep=L.IdealSearch(r,chart).solve(f) if f else {}
            if rep is None:return 'unknown',None
            row.append(L.encode_combination(r,rep))
        out.append(row)
    return 'proved',dict(chart_membership=out)


def scheme_verify(t,e,claim,b):
    need(claim=='proved','invalid scheme claim');S.keys(e,('chart_membership',));r,gs,fs=scheme_data(t,b)
    rows=e['chart_membership'];need(isinstance(rows,list) and len(rows)==r.n,'incomplete chart cover')
    for i,row in enumerate(rows):
        chart=gs+[r.add(r.var(i),r.const(-1))];need(isinstance(row,list) and len(row)==len(fs),'target count mismatch')
        for f,cert in zip(fs,row):need(G.combination(r,chart,cert)==f,'invalid ideal membership (radical not sufficient)')


def search(t,b):
    e=simplicial_value(t,b) if t['kind']=='simplicial_cohomology' else sheaf_value(t,b)
    return 'proved',e


def verify(t,e,claim,b):
    need(claim=='proved','invalid cohomology claim');actual=simplicial_value(t,b) if t['kind']=='simplicial_cohomology' else sheaf_value(t,b)
    need(e==actual,'cohomology certificate mismatch')


ENGINES={'simplicial_cohomology':(search,verify),'hypersurface_sheaf':(search,verify),
         'hypersurface_hodge':(hodge_search,hodge_verify),'projective_scheme_containment':(scheme_search,scheme_verify)}
