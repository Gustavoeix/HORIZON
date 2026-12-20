"""Exact discovery of inductive polynomial abstractions for rational polynomial maps.

Compute the largest bounded-degree subspace vanishing on the initial states
whose pullbacks stay in that subspace. Certificates contain explicit induction
identities, not sampled fits. All claims are conditional on the exact encoding.
"""
from fractions import Fraction as Q
import itertools
import math
import logos as L
import proofsearch as S

MAX_MONOMIALS=100
MAX_BRANCHES=8
MAX_POINTS=16
MAX_WORK=600000
SCOPE='Polynomial transition system over Q; original-domain encoding and lift require mathematical review.'

def need(b,m):
    if not b: raise ValueError(m)

def monomials(n,d):
    def exact(k,s):
        if k==1:
            yield (s,);return
        for j in range(s+1):
            for e in exact(k-1,s-j):yield (j,*e)
    return [e for k in range(d+1) for e in exact(n,k)]

def parse(task,b):
    S.keys(task,('variables','maps','initial','degree'),('goal',))
    S.bounded(task,200000,'abstraction task too large')
    names=task['variables'];need(isinstance(names,list) and 1<=len(names)<=6 and len(set(names))==len(names),'invalid variables')
    L.variable_names(task)
    n=len(names);d=S.integer(task['degree'],1,6,'degree')
    need(math.comb(n+d,d)<=MAX_MONOMIALS,'monomial budget exceeded')
    r=L.Ring(n,b);ms=monomials(n,d)
    maps=task['maps'];need(isinstance(maps,list) and 1<=len(maps)<=MAX_BRANCHES,'invalid transition count')
    need(all(isinstance(m,list) and len(m)==n for m in maps),'invalid map dimension')
    maps=[[r.parse(p) for p in m] for m in maps]
    pts=task['initial'];need(isinstance(pts,list) and 1<=len(pts)<=MAX_POINTS and all(isinstance(p,list) and len(p)==n for p in pts),'invalid initial points')
    pts=[[L.q(x) for x in p] for p in pts]
    goal=r.parse(task['goal']) if 'goal' in task else None
    return r,ms,maps,pts,goal

def power(r,p,k):
    a=r.const(1)
    while k:
        if k&1:a=r.mul(a,p)
        k//=2
        if k:p=r.mul(p,p)
    return a

def pullback(r,p,m,cache=None):
    cache={} if cache is None else cache
    out={}
    for e,c in p.items():
        if e not in cache:
            a=r.const(1)
            for f,k in zip(m,e):
                if k:a=r.mul(a,power(r,f,k))
            cache[e]=a
        out=r.add(out,cache[e],c)
    return out

def rref(rows,n,b):
    """Canonical exact row space; input can contain empty or duplicate constraints."""
    a=[list(x) for x in rows if any(x)];need(all(len(x)==n for x in a),'matrix dimension')
    piv=[];i=0
    for j in range(n):
        k=next((k for k in range(i,len(a)) if a[k][j]),None)
        b.charge(max(1,len(a)-i))
        if k is None:continue
        a[i],a[k]=a[k],a[i];z=a[i][j];b.charge(n);a[i]=[b.coefficient(x/z) for x in a[i]]
        for k in range(len(a)):
            if k==i or not a[k][j]:continue
            z=a[k][j];b.charge(n);a[k]=[b.coefficient(x-z*y) for x,y in zip(a[k],a[i])]
        piv.append(j);i+=1
        if i==len(a):break
    return a[:i],piv

def nullspace(rows,n,b):
    a,piv=rref(rows,n,b);out=[]
    for j in range(n):
        if j in piv:continue
        v=[Q(0)]*n;v[j]=Q(1)
        for i,k in enumerate(piv):v[k]=-a[i][j]
        out.append(v)
    return out

def lincomb(rows,coeff,n,b):
    v=[Q(0)]*n
    for a,c in zip(rows,coeff):
        if not c:continue
        b.charge(n);v=[b.coefficient(x+c*y) for x,y in zip(v,a)]
    return v

def aspoly(ms,v):return {e:c for e,c in zip(ms,v) if c}
def asvec(ms,p):return [p.get(e,Q(0)) for e in ms]

def residual(r,p,ms,basis,piv):
    """Reduce a polynomial modulo a *linear space*, not a polynomial ideal."""
    q=dict(p);weights=[]
    for row,j in zip(basis,piv):
        c=q.get(ms[j],Q(0));weights.append(c)
        if c:q=r.add(q,aspoly(ms,row),-c)
    return q,weights

def space(task,b):
    r,ms,maps,pts,goal=parse(task,b);n=len(ms)
    evaluations=[[r.eval({e:Q(1)},p) for e in ms] for p in pts]
    basis,piv=rref(nullspace(evaluations,n,b),n,b)
    ranks=[len(basis)];caches=[{} for _ in maps]
    # Descending chain of subspaces: strict decreases until fixed point.
    while basis:
        rows=[]
        for m,cache in zip(maps,caches):
            residues=[]
            for a in basis:
                p=pullback(r,aspoly(ms,a),m,cache)
                q,_=residual(r,p,ms,basis,piv);residues.append(q)
            for e in sorted(set().union(*(p.keys() for p in residues))):
                b.charge(len(basis));rows.append([p.get(e,Q(0)) for p in residues])
        ker=nullspace(rows,len(basis),b)
        if len(ker)==len(basis):break
        basis,piv=rref([lincomb(basis,v,n,b) for v in ker],n,b);ranks.append(len(basis))
    polys=[aspoly(ms,a) for a in basis];identities=[]
    for m in maps:
        coeff=[]
        for p in polys:
            q,c=residual(r,pullback(r,p,m),ms,basis,piv);need(not q,'internal nonclosed space');coeff.append([str(x) for x in c])
        identities.append(coeff)
    return r,ms,polys,identities,ranks,goal

def goal_task(task,polys):
    return dict(kind='algebra',variables=task['variables'],domain='Q',equalities=polys,nonzero=[],goal=dict(relation='eq',poly=task['goal']))

def verify(task,cert):
    """Independent replay; no invariant discovery and no numerical inference."""
    try:
        S.bounded(cert,2000000,'abstraction certificate too large');S.keys(cert,('task','basis','pullbacks','goal_certificate'))
        need(cert['task']==S.digest(task),'task binding mismatch')
        b=L.Budget(MAX_WORK);r,ms,maps,pts,goal=parse(task,b)
        rows=cert['basis'];need(isinstance(rows,list) and len(rows)<=len(ms),'invalid basis')
        basis=[r.parse(p) for p in rows];need(all(p and all(sum(e)<=task['degree'] for e in p) for p in basis),'invalid invariant degree')
        need(all(not r.eval(p,x) for p in basis for x in pts),'base case fails')
        blocks=cert['pullbacks'];need(isinstance(blocks,list) and len(blocks)==len(maps),'missing transition proof')
        for m,block in zip(maps,blocks):
            need(isinstance(block,list) and len(block)==len(basis),'missing invariant proof')
            for p,row in zip(basis,block):
                need(isinstance(row,list) and len(row)==len(basis),'invalid identity dimensions')
                rhs={}
                for q,c in zip(basis,row):rhs=r.add(rhs,q,L.q(c))
                need(pullback(r,p,m)==rhs,'induction identity fails')
        g=cert['goal_certificate'];proved=False
        if g is not None:
            need(goal is not None,'no goal in task')
            S.keys(g,('type','evidence'))
            if g['type']=='linear':
                w=g['evidence'];need(isinstance(w,list) and len(w)==len(basis),'wrong lift dimension');rhs={}
                for p,c in zip(basis,w):rhs=r.add(rhs,p,L.q(c))
                need(rhs==goal,'goal linear identity fails')
            else:
                need(g['type']=='ideal' and len(rows)<=12 and g['evidence'].get('claim')=='proved' and L.verify(goal_task(task,rows),g['evidence'])['valid'],'invalid ideal lift')
            proved=True
        return dict(valid=True,goal_proved=proved,invariants=len(basis),scope=SCOPE)
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,OverflowError,L.Exhausted) as e:
        return dict(valid=False,reason=str(e),scope=SCOPE)

def search(task,work=300000):
    S.integer(work,100,MAX_WORK,'abstraction work');b=L.Budget(work)
    try:
        r,ms,polys,identities,ranks,goal=space(task,b)
        cert=dict(task=S.digest(task),basis=[r.expand(p) for p in polys],pullbacks=identities,goal_certificate=None)
        attempt=None
        if goal is not None:
            # Prefer a linear identity using the entire invariant space. LOGOS
            # can additionally derive consequences in its supported ideal cap.
            rhs={};rem=dict(goal);weights=[]
            for p in polys:
                # Each basis row is normalized and in echelon form in ms order.
                e=next(e for e in ms if e in p);c=rem.get(e,Q(0))/p[e]
                weights.append(str(c));rem=r.add(rem,p,-c)
            if not rem:cert['goal_certificate']=dict(type='linear',evidence=weights)
            elif len(polys)<=12 and work-b.used>=100:
                attempt=L.search(goal_task(task,cert['basis']),min(work-b.used,180000))
                b.charge(attempt['work']['search_used'])
                if attempt['status']=='proved':cert['goal_certificate']=dict(type='ideal',evidence=attempt['certificate'])
        checked=verify(task,cert);need(checked['valid'],'abstraction replay failed: '+str(checked))
        return dict(status='proved' if checked['goal_proved'] else 'invariants' if polys else 'unknown',certificate=cert,verification=checked,dimensions=ranks,monomials=len(ms),work=b.report(),goal_search=None if attempt is None else attempt['status'],scope=SCOPE)
    except L.Exhausted as e:
        return dict(status='unknown',certificate=None,reason=str(e),work=b.report(),scope=SCOPE)


def verify_witness(task,cert):
    try:
        S.keys(cert,('task','initial_index','branches','final'))
        need(cert['task']==S.digest(task),'task mismatch');b=L.Budget(MAX_WORK);r,ms,maps,pts,goal=parse(task,b)
        need(goal is not None,'no goal')
        i=S.integer(cert['initial_index'],0,len(pts)-1,'initial index');x=pts[i]
        need(isinstance(cert['branches'],list) and len(cert['branches'])<=128,'witness path limit')
        for j in cert['branches']:
            x=[r.eval(p,x) for p in maps[S.integer(j,0,len(maps)-1,'branch')]]
        need([str(t) for t in x]==cert['final'] and r.eval(goal,x)!=0,'not a reachable violation')
        return dict(valid=True,scope=SCOPE)
    except (ValueError,TypeError,KeyError,IndexError,L.Exhausted) as e:return dict(valid=False,reason=str(e),scope=SCOPE)

def witness(task,depth=10,work=100000):
    from collections import deque
    S.integer(depth,0,128,'witness depth');S.integer(work,100,MAX_WORK,'witness work');b=L.Budget(work)
    try:
        r,ms,maps,pts,goal=parse(task,b);need(goal is not None,'no goal')
        q=deque((i,[],x) for i,x in enumerate(pts));seen=set();count=0
        while q:
            i,path,x=q.popleft();b.charge();k=tuple(x)
            if k in seen:continue
            seen.add(k);count+=1
            if r.eval(goal,x):
                cert=dict(task=S.digest(task),initial_index=i,branches=path,final=[str(t) for t in x]);v=verify_witness(task,cert);need(v['valid'],'witness replay failed')
                return dict(status='refuted',certificate=cert,verification=v,visited=count,work=b.report(),scope=SCOPE)
            if len(path)<depth:
                for j,m in enumerate(maps):q.append((i,path+[j],[r.eval(p,x) for p in m]))
        return dict(status='unknown',certificate=None,visited=count,work=b.report(),scope=SCOPE)
    except L.Exhausted as e:return dict(status='unknown',certificate=None,reason=str(e),work=b.report(),scope=SCOPE)
