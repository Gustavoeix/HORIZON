"""Certified arithmetic and algebraic structure algorithms.
Modular form identities use the valence bound for holomorphic level-one
forms. Finite field and Chow-ring computations have explicit limited domains.
"""
from fractions import Fraction as Q
from math import comb, gcd, isqrt, prod
from itertools import product
import proofsearch as S
import logos as L
import abstraction49 as A
import domains500 as D


def need(x,m):
    if not x:raise ValueError(m)
def trim(x):
    x=list(x)
    while x and not x[-1]:x.pop()
    return x

def poly(raw,p):
    need(isinstance(raw,list) and 1<=len(raw)<=65 and all(type(v) is int and abs(v)<=10**9 for v in raw),'integer polynomial');return trim([v%p for v in raw])
def sub(a,c,p):return trim([((a[i] if i<len(a) else 0)-(c[i] if i<len(c) else 0))%p for i in range(max(len(a),len(c)))])
def mul(a,c,p,b):
    if not a or not c:return []
    b.charge(len(a)*len(c));out=[0]*(len(a)+len(c)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(c):out[i+j]=(out[i+j]+x*y)%p
    return trim(out)
def divmodp(a,c,p,b):
    need(c,'zero divisor');a=list(a);r=[0]*max(0,len(a)-len(c)+1);v=pow(c[-1],-1,p)
    while a and len(a)>=len(c):
        j=len(a)-len(c);x=a[-1]*v%p;r[j]=x;b.charge(len(c))
        for i,y in enumerate(c):a[i+j]=(a[i+j]-x*y)%p
        a=trim(a)
    return trim(r),a
def gcdp(a,c,p,b):
    while c:a,c=c,divmodp(a,c,p,b)[1]
    return [(x*pow(a[-1],-1,p))%p for x in a] if a else []
def power(a,k,f,p,b):
    out=[1];a=divmodp(a,f,p,b)[1]
    while k:
        if k&1:out=divmodp(mul(out,a,p,b),f,p,b)[1]
        k//=2
        if k:a=divmodp(mul(a,a,p,b),f,p,b)[1]
    return out

def irreducibility_data(f,p,b):
    n=len(f)-1;need(n>=1 and f[-1]==1,'monic nonconstant polynomial required');x=divmodp([0,1],f,p,b)[1];q=x;checks=[]
    # Rabin criterion: gcd with X^(p^i)-X for every i<=n/2; then
    # final Frobenius congruence. Every proper factor has degree <=n/2.
    for i in range(1,n+1):
        q=power(q,p,f,p,b)
        if i<=n//2:
            g=gcdp(sub(q,x,p),f,p,b);checks.append([i,g])
            if g!=[1]:return None
    if q!=x:return None
    return dict(degree=n,frobenius=q,gcd_checks=checks)
def finite_field(t,b):
    S.keys(t,('kind','prime','polynomial'));p=D.prime(t['prime']);f=poly(t['polynomial'],p);e=irreducibility_data(f,p,b)
    if e is not None:e.update(prime=p,field_order=str(p**e['degree']),scope='irreducible over the declared prime field')
    return e

def determinant(M,b):
    a=[list(r) for r in M];n=len(a);d=Q(1)
    for j in range(n):
        k=next((k for k in range(j,n) if a[k][j]),None)
        if k is None:return Q(0)
        if j!=k:a[j],a[k]=a[k],a[j];d=-d
        z=a[j][j];d=b.coefficient(d*z)
        for k in range(j+1,n):
            x=a[k][j]/z;b.charge(n-j);a[k]=a[k][:j]+[b.coefficient(u-x*v) for u,v in zip(a[k][j:],a[j][j:])]
    return d

def number_field(t,b):
    S.keys(t,('kind','polynomial','prime','element'));raw=t['polynomial'];need(isinstance(raw,list) and 2<=len(raw)<=17 and raw[-1]==1 and all(type(x) is int and abs(x)<=10**9 for x in raw),'monic integer polynomial');n=len(raw)-1;p=D.prime(t['prime']);cert=irreducibility_data(poly(raw,p),p,b)
    if cert is None:return None
    e=t['element'];need(isinstance(e,list) and len(e)<=n,'element degree');e=list(map(L.q,e));M=[]
    for i in range(n):
        a=[Q(0)]*i+e[:];a+= [Q(0)]*max(0,n-len(a))
        for j in range(len(a)-1,n-1,-1):
            z=a[j];b.charge(n)
            for k in range(n):a[j-n+k]=b.coefficient(a[j-n+k]-z*raw[k])
        M.append(a[:n])
    M=list(map(list,zip(*M)));return dict(irreducibility=cert,multiplication_matrix=D.encode(M),trace=str(sum(M[i][i] for i in range(n))),norm=str(determinant(M,b)),scope='number field certified by monic irreducible reduction; exact trace and norm')

# Level-one modular forms, q-coefficient algebra over Q.
def conv(a,c,N,b):
    out=[Q(0)]*(N+1)
    for i,x in enumerate(a):
        if not x:continue
        for j,y in enumerate(c[:N+1-i]):
            b.charge();out[i+j]=b.coefficient(out[i+j]+x*y)
    return out

def series_basis(N,b):
    def eisenstein(k,c):
        v=[Q(1)]+[Q(0)]*N
        for d in range(1,N+1):
            for j in range(d,N+1,d):b.charge();v[j]+=c*d**(k-1)
        return v
    e4=eisenstein(4,240);e6=eisenstein(6,-504);delta=[b.coefficient((x-y)/1728) for x,y in zip(conv(conv(e4,e4,N,b),e4,N,b),conv(e6,e6,N,b))];return e4,e6,delta

def modular_rows(t,b):
    rows=t['monomials'];need(isinstance(rows,list) and 1<=len(rows)<=32,'monomial cap');rows=[tuple(S.integer(v,0,36,'modular exponent') for v in r) for r in rows];need(all(len(r)==3 for r in rows) and len(set(rows))==len(rows),'distinct triples required');weights={4*a+6*c+12*d for a,c,d in rows};need(len(weights)==1,'same modular weight required');k=weights.pop();need(k<=144,'weight cap');N=k//12;base=series_basis(N,b);one=[Q(1)]+[Q(0)]*N;cache={}
    def pw(j,n):
        if (j,n) not in cache:cache[j,n]=one if n==0 else conv(pw(j,n-1),base[j],N,b)
        return cache[j,n]
    vectors=[conv(conv(pw(0,a),pw(1,c),N,b),pw(2,d),N,b) for a,c,d in rows];return k,N,vectors

def modular_relations(t,b):
    S.keys(t,('kind','monomials'));k,N,v=modular_rows(t,b);basis=A.nullspace(list(map(list,zip(*v))),len(v),b);return dict(weight=k,checked_through=N,coefficients=D.encode(v),relations=D.encode(basis),scope='all relations among these monomials E4^a E6^b Delta^c as holomorphic level-one forms; valence bound')
def modular_identity(t,b):
    S.keys(t,('kind','monomials','coefficients'));k,N,v=modular_rows(t,b);c=t['coefficients'];need(len(c)==len(v),'coefficient length');c=list(map(L.q,c));r=A.lincomb(v,c,N+1,b)
    if any(r):return None
    return dict(weight=k,checked_through=N,coefficients=D.encode(v),zero_series=[str(x) for x in r],scope='identity of holomorphic modular forms on SL2(Z) by valence formula')

# Chow rings of products of projective spaces, Chern classes of split bundles.
def ring_dims(raw):
    need(isinstance(raw,list) and 1<=len(raw)<=6,'projective factor cap');ds=tuple(S.integer(x,0,12,'dimension') for x in raw);need(sum(ds)<=24,'total dimension');return ds

def chow_poly(raw,ds,b):
    need(isinstance(raw,list) and len(raw)<=256,'Chow term cap');out={}
    for coeff,exps in raw:
        need(isinstance(exps,list) and len(exps)==len(ds),'exponent dimension');e=tuple(S.integer(v,0,64,'degree') for v in exps);q=L.q(coeff)
        if all(x<=y for x,y in zip(e,ds)):out[e]=b.coefficient(out.get(e,Q(0))+q)
    return {e:q for e,q in out.items() if q}
def chow_mul(a,c,ds,b):
    out={}
    for e,x in a.items():
        for f,y in c.items():
            b.charge();g=tuple(i+j for i,j in zip(e,f))
            if all(i<=j for i,j in zip(g,ds)):out[g]=b.coefficient(out.get(g,Q(0))+x*y)
    return {e:q for e,q in out.items() if q}
def chow_encode(a):return [[str(q),list(e)] for e,q in sorted(a.items())]
def chow(t,b):
    S.keys(t,('kind','dimensions','classes'));ds=ring_dims(t['dimensions']);classes=t['classes'];need(isinstance(classes,list) and 1<=len(classes)<=32,'class count');p={(0,)*len(ds):Q(1)}
    for a in classes:p=chow_mul(p,chow_poly(a,ds,b),ds,b)
    return dict(product=chow_encode(p),top_degree_integral=str(p.get(ds,Q(0))),rank=prod(d+1 for d in ds),scope='Chow ring of product of projective spaces over C; hyperplane generators and their standard cycle classes')
def chern(t,b):
    S.keys(t,('kind','dimensions','line_bundles'));ds=ring_dims(t['dimensions']);ls=t['line_bundles'];need(isinstance(ls,list) and 1<=len(ls)<=24,'split bundle rank');zero=(0,)*len(ds);p={zero:Q(1)}
    for line in ls:
        need(isinstance(line,list) and len(line)==len(ds),'line bundle multidegree');a={zero:Q(1)}
        for j,q in enumerate(line):
            q=L.q(q);need(q.denominator==1,'integral line bundle multidegree required')
            if q and ds[j]>0:a[tuple(int(i==j) for i in range(len(ds)))]=q
        p=chow_mul(p,a,ds,b)
    return dict(total_chern=chow_encode(p),chern_numbers_top=str(p.get(ds,Q(0))),scope='split direct sum of specified O(a1,...,ar) on product of projective spaces')

# Finite categorical algebra and chain homotopy.
def category(raw,b):
    S.keys(raw,('objects','arrows','identities','composition'));n=S.integer(raw['objects'],1,12,'objects');ar=raw['arrows'];need(isinstance(ar,list) and 1<=len(ar)<=64,'arrow cap');m=len(ar);ar=[tuple(S.integer(x,0,n-1,'object') for x in a) for a in ar];need(all(len(a)==2 for a in ar),'arrow type');ids=raw['identities'];need(len(ids)==n,'identities');ids=[S.integer(x,0,m-1,'identity') for x in ids];need(all(ar[x]==(i,i) for i,x in enumerate(ids)),'identity types');c={}
    for f,g,h in raw['composition']:
        f,g,h=[S.integer(x,0,m-1,'arrow') for x in (f,g,h)];need(ar[g][1]==ar[f][0] and ar[h]==(ar[g][0],ar[f][1]) and (f,g) not in c,'composition type');c[f,g]=h
    for f,g in product(range(m),repeat=2):b.charge();need(((f,g) in c)==(ar[g][1]==ar[f][0]),'incomplete composition')
    for f in range(m):need(c[ids[ar[f][1]],f]==f==c[f,ids[ar[f][0]]],'identity law')
    for (f,g),h in c.items():
        for k in range(m):
            b.charge()
            if (g,k) in c:need(c[h,k]==c[f,c[g,k]],'associativity')
    return n,ar,ids,c

def functor(t,b):
    S.keys(t,('kind','source','target','objects','arrows'));n,a,ids,c=category(t['source'],b);N,A,I,C=category(t['target'],b);o=t['objects'];f=t['arrows'];need(len(o)==n and len(f)==len(a),'functor maps');o=[S.integer(x,0,N-1,'target object') for x in o];f=[S.integer(x,0,len(A)-1,'target arrow') for x in f];need(all(A[f[j]]==(o[x],o[y]) for j,(x,y) in enumerate(a)),'functor type');need(all(f[ids[i]]==I[o[i]] for i in range(n)),'functor identity');b.charge(len(c));need(all(f[h]==C[f[x],f[y]] for (x,y),h in c.items()),'functor composition');return dict(objects=n,arrows=len(a),checked_compositions=len(c),scope='finite category functor law')

ENGINES={k:D.pair(v) for k,v in dict(finite_field_irreducible=finite_field,number_field_trace_norm=number_field,modular_relations=modular_relations,modular_identity=modular_identity,chow_projective_product=chow,split_chern_classes=chern,finite_functor=functor).items()}
