"""Exact polynomial summation and compact-box positivity.

The Bernstein certificate proves a universal inequality on a real box by
nonnegative basis coefficients on a binary rational subdivision. The summation
certificate proves a polynomial antidifference and its initial value.
"""
from fractions import Fraction as Q
from math import comb,prod
import itertools
import logos as L
import proofsearch as S
import abstraction49 as A

CAP=600000
MAX_BOX_DIM=4
MAX_BOX_NODES=2047
MAX_GRID=2048

def need(v,msg):
    if not v:raise ValueError(msg)

def sum_parse(task,b):
    S.keys(task,('poly',),('start',))
    S.bounded(task,200000,'task too large');r=L.Ring(1,b);p=r.parse(task['poly']);a=L.q(task.get('start',0))
    need(a.denominator==1,'summation starts at an integer');return r,p,a

def shift(r,p):return A.pullback(r,p,[r.add(r.var(0),r.const(1))])

def sum_verify(task,cert):
    try:
        S.keys(cert,('task','antidifference'));need(cert['task']==S.digest(task),'wrong summation task');b=L.Budget(CAP);r,p,a=sum_parse(task,b);q=r.parse(cert['antidifference'],certificate=True)
        need(r.add(shift(r,q),q,-1)==p and r.eval(q,[a])==0,'difference identity or initial value false')
        return dict(valid=True,scope='F(n+1)-F(n)=p(n), F(start)=0, hence exact finite sums by induction')
    except (ValueError,KeyError,TypeError,L.Exhausted,ZeroDivisionError) as e:return dict(valid=False,reason=str(e))

def summation(task,work=100000):
    S.integer(work,100,CAP,'summation work');b=L.Budget(work)
    try:
        r,p,a=sum_parse(task,b);q={};rem=p
        # Triangular inversion of the finite-difference operator on Q[x].
        while rem:
            e,c=r.leading(rem);k=e[0]+1;u={(k,):c/k};q=r.add(q,u);rem=r.add(rem,r.add(shift(r,u),u,-1),-1)
        q=r.add(q,r.const(-r.eval(q,[a])));cert=dict(task=S.digest(task),antidifference=r.expand(q));v=sum_verify(task,cert);need(v['valid'],'internal summation replay failed')
        return dict(status='proved',certificate=cert,verification=v,work=b.report())
    except L.Exhausted as e:return dict(status='unknown',certificate=None,reason=str(e),work=b.report())

def box_parse(task,b):
    S.keys(task,('variables','poly','box'));S.bounded(task,200000,'box task too large');names=task['variables'];need(isinstance(names,list) and 1<=len(names)<=MAX_BOX_DIM and len(set(names))==len(names),'invalid box variables')
    for x in names:S.name(x)
    n=len(names);r=L.Ring(n,b);p=r.parse(task['poly']);box=task['box'];need(isinstance(box,list) and len(box)==n,'wrong box dimension');need(all(isinstance(z,list) and len(z)==2 for z in box),'invalid interval')
    box=[tuple(L.q(t) for t in z) for z in box];need(all(x<=y for x,y in box),'reversed interval')
    deg=[max((e[i] for e in p),default=0) for i in range(n)];need(prod(d+1 for d in deg)<=MAX_GRID,'Bernstein grid cap');return r,p,box,deg

def bernstein(r,p,box,deg):
    # Substitute x_i=l_i+(u_i-l_i)t_i, then use
    # t^k=sum_{j>=k} binom(j,k)/binom(d,k) B_{j,d}(t).
    maps=[r.add(r.const(a),r.var(i),b-a) for i,(a,b) in enumerate(box)];q=A.pullback(r,p,maps)
    coeff=[]
    for j in itertools.product(*(range(d+1) for d in deg)):
        z=Q(0)
        for e,c in q.items():
            r.budget.charge(1+len(e))
            if any(k>l for k,l in zip(e,j)):continue
            t=c
            for l,k,d in zip(j,e,deg):t=r.budget.coefficient(t*Q(comb(l,k),comb(d,k)))
            z=r.budget.coefficient(z+t)
        coeff.append(z)
    return min(coeff)

def split(box,j):
    a,b=box[j];need(a<b,'cannot split a singleton');m=(a+b)/2
    l=list(box);h=list(box);l[j]=(a,m);h[j]=(m,b);return l,h

def box_verify(task,cert):
    try:
        S.bounded(cert,1000000,'box certificate too large');S.keys(cert,('task','claim','evidence'));need(cert['task']==S.digest(task),'wrong box task');b=L.Budget(CAP);r,p,box,deg=box_parse(task,b)
        if cert['claim']=='refuted':
            x=[L.q(t) for t in cert['evidence']];need(len(x)==len(box) and all(a<=t<=z for t,(a,z) in zip(x,box)) and r.eval(p,x)<0,'invalid negative witness');return dict(valid=True,claim='refuted')
        need(cert['claim']=='proved','invalid claim');todo=[(box,cert['evidence'],0)];count=0
        while todo:
            z,node,d=todo.pop();count+=1;need(count<=MAX_BOX_NODES and d<=24,'subdivision cap')
            if node==['leaf']:need(bernstein(r,p,z,deg)>=0,'negative Bernstein coefficient')
            else:
                need(isinstance(node,list) and len(node)==4 and node[0]=='split','invalid subdivision');j=S.integer(node[1],0,len(z)-1,'split axis');l,h=split(z,j);todo.extend(((l,node[2],d+1),(h,node[3],d+1)))
        return dict(valid=True,claim='proved',nodes=count,scope='universal nonnegativity on the closed rational box')
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,L.Exhausted) as e:return dict(valid=False,reason=str(e))

def box_search(task,work=300000,depth=10):
    S.integer(work,100,CAP,'box work');S.integer(depth,0,24,'box depth');b=L.Budget(work);count=0
    try:
        r,p,box,deg=box_parse(task,b)
        def visit(z,d):
            nonlocal count
            count+=1
            if count>MAX_BOX_NODES:raise L.Exhausted('subdivision node cap')
            x=[(a+c)/2 for a,c in z]
            if r.eval(p,x)<0:return None,x
            if bernstein(r,p,z,deg)>=0:return ['leaf'],None
            if d==depth:return None,None
            axes=[j for j,(a,c) in enumerate(z) if a<c and deg[j]>0]
            if not axes:return None,None
            j=max(axes,key=lambda j:((z[j][1]-z[j][0])*deg[j],-j));l,h=split(z,j)
            u,x=visit(l,d+1)
            if x is not None:return None,x
            v,x=visit(h,d+1)
            if x is not None:return None,x
            return (['split',j,u,v],None) if u is not None and v is not None else (None,None)
        tree,x=visit(box,0);claim='refuted' if x is not None else 'proved' if tree is not None else 'unknown';cert=None;v=None
        if claim!='unknown':
            cert=dict(task=S.digest(task),claim=claim,evidence=[str(t) for t in x] if x is not None else tree);v=box_verify(task,cert);need(v['valid'],'box certificate replay failed')
        return dict(status=claim,certificate=cert,verification=v,nodes=count,work=b.report(),scope='closed rational box; no inference outside its domain')
    except L.Exhausted as e:return dict(status='unknown',certificate=None,nodes=count,work=b.report(),reason=str(e))
